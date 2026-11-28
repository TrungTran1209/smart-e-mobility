"""Measured local HTTP workload; separate database and ephemeral server port."""

import argparse
import hashlib
import json
import math
import os
import platform
import secrets
import socket
import sqlite3
import statistics
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from pathlib import Path
import httpx
import sqlalchemy
import uvicorn

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.app import create_app
from backend.mobility.models import Hub, Space, Vehicle
from backend.reservation.models import User, AuthSession
from backend.charging.priority import priority
from backend.shared.rules import iso


def percentile(values, fraction):
    return sorted(values)[max(0, math.ceil(len(values) * fraction) - 1)]


def main(clients, rounds):
    folder = ROOT / "artifacts/benchmark"
    folder.mkdir(parents=True, exist_ok=True)
    app = create_app(
        "sqlite:///" + (folder / (uuid.uuid4().hex + ".sqlite")).as_posix(), worker_enabled=False
    )
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    sock.listen(2048)
    base = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error", access_log=False)
    )
    thread = threading.Thread(target=lambda: server.run(sockets=[sock]), daemon=True)
    thread.start()
    deadline = time.monotonic() + 30
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.05)
    if not server.started:
        raise RuntimeError("Benchmark server did not start")
    try:
        tokens = [secrets.token_urlsafe(32) for _ in range(clients)]

        def fixture(tx):
            for n in range(6):
                hid = f"BENCH-HUB-{n}"
                tx.repo(Hub).add(
                    Hub(hid, f"Benchmark Hub {n}", "Synthetic fixture", 10.88 + n / 10000, 106.8)
                )
                for s in range(6):
                    tx.repo(Space).add(Space(f"BENCH-SPACE-{n}-{s}", hid))
                space = tx.repo(Space).get(f"BENCH-SPACE-{n}-0")
                vid = f"BENCH-EV-{n}"
                tx.repo(Vehicle).add(Vehicle(vid, "BIKE", hid, space.id, 90))
                space.vehicle_kind, space.vehicle_id, space.status = "SHARED", vid, "Occupied"
                tx.repo(Space).save(space)
            encoded = tx.repo(User).get("STU-01").password_hash
            now = datetime.now(timezone.utc)
            for n, token in enumerate(tokens):
                uid = f"BENCH-USER-{n}"
                tx.repo(User).add(
                    User(uid, f"bench{n}@campus.demo", f"990{n:05}", f"Benchmark {n}", encoded)
                )
                tx.repo(AuthSession).add(
                    AuthSession(
                        hashlib.sha256(token.encode()).hexdigest(),
                        uid,
                        iso(now + timedelta(hours=1)),
                        iso(now),
                    )
                )

        app.state.campus.command(fixture)
        with httpx.Client(
            base_url=base, trust_env=False, cookies={"campus_session": tokens[0]}
        ) as warm:
            response = warm.get("/api/v1/mobility/hubs")
            response.raise_for_status()
            assert len(response.json()["data"]) == 10
        barrier = threading.Barrier(clients)
        endpoints = [
            "/mobility/hubs",
            "/mobility/hubs/HUB_METRO/capacity",
            "/mobility/hubs/HUB_METRO/vehicles",
            "/mobility/hubs/HUB_METRO/parking-spaces",
            "/charging/hubs/HUB_METRO/points",
        ]

        def worker(token):
            measured = []
            with httpx.Client(
                base_url=base, trust_env=False, timeout=90, cookies={"campus_session": token}
            ) as client:
                for _ in range(rounds):
                    for endpoint in endpoints:
                        barrier.wait(timeout=90)
                        before = time.perf_counter()
                        response = client.get("/api/v1" + endpoint)
                        measured.append(
                            {
                                "endpoint": endpoint,
                                "latency_ms": (time.perf_counter() - before) * 1000,
                                "status": response.status_code,
                            }
                        )
            return measured

        before = time.perf_counter()
        with ThreadPoolExecutor(max_workers=clients) as pool:
            output = list(pool.map(worker, tokens))
        elapsed = time.perf_counter() - before
        measurements = [row for rows in output for row in rows]
        latency = [row["latency_ms"] for row in measurements]
        statuses = [row["status"] for row in measurements]
        by_endpoint = {}
        for endpoint in endpoints:
            samples = [row["latency_ms"] for row in measurements if row["endpoint"] == endpoint]
            non_200 = sum(
                row["status"] != 200 for row in measurements if row["endpoint"] == endpoint
            )
            by_endpoint[endpoint] = {
                "requests": len(samples),
                "mean_ms": statistics.mean(samples),
                "p95_ms": percentile(samples, 0.95),
                "max_ms": max(samples),
                "non_200": non_200,
                "target_met": statistics.mean(samples) <= 500 and non_200 == 0,
            }
        now = datetime.now(timezone.utc)
        requests = [
            (float(n % 100), iso(now - timedelta(minutes=n)), n % 17 == 0, n % 11 == 0, f"R-{n:03}")
            for n in range(100)
        ]
        scheduler = []
        for _ in range(200):
            before = time.perf_counter()
            sorted(requests, key=lambda row: priority(row[0], row[1], now, row[2], row[3], row[4]))
            scheduler.append((time.perf_counter() - before) * 1000)
        result = {
            "at": iso(datetime.now(timezone.utc)),
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "processor": platform.processor(),
                "logical_cpus": os.cpu_count(),
                "sqlite": sqlite3.sqlite_version,
                "sqlalchemy": sqlalchemy.__version__,
            },
            "profile": {
                "active_hubs": 10,
                "users": clients,
                "concurrent_clients": clients,
                "rounds_per_endpoint": rounds,
                "request_count": len(latency),
                "endpoints": endpoints,
                "transport": "HTTP localhost, one Uvicorn process, independent authenticated clients",
                "background_worker": False,
            },
            "http": {
                "mean_ms": statistics.mean(latency),
                "p50_ms": statistics.median(latency),
                "p95_ms": percentile(latency, 0.95),
                "max_ms": max(latency),
                "non_200": sum(s != 200 for s in statuses),
                "elapsed_seconds_including_client_setup": elapsed,
                "target_mean_ms": 500,
                "target_met": all(v["target_met"] for v in by_endpoint.values()),
                "by_endpoint": by_endpoint,
            },
            "scheduler": {
                "queue_size": 100,
                "samples": len(scheduler),
                "mean_ms": statistics.mean(scheduler),
                "p95_ms": percentile(scheduler, 0.95),
                "max_ms": max(scheduler),
                "target_ms": 100,
                "target_met": max(scheduler) <= 100,
                "scope": "pure priority-key sorting; excludes SQL, ETA scheduling and UI",
            },
        }
        destination = ROOT / "submissions/assets/test-results/performance.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result["http"], indent=2))
        print(json.dumps(result["scheduler"], indent=2))
    finally:
        server.should_exit = True
        thread.join(timeout=15)
        sock.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--clients", type=int, default=50)
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()
    if args.clients < 1 or args.rounds < 1:
        parser.error("clients/rounds must be positive")
    main(args.clients, args.rounds)
