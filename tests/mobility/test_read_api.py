def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_hubs_returns_capacity_and_can_search(client):
    response = client.get("/api/v1/mobility/hubs", params={"search": "metro"})

    assert response.status_code == 200
    hubs = response.json()
    assert len(hubs) == 1
    assert hubs[0]["id"] == "HUB_METRO"
    assert hubs[0]["usable_capacity"] == 9
    assert hubs[0]["effective_utilization_percent"] == 88.9


def test_list_hubs_can_sort_by_effective_utilization(client):
    response = client.get(
        "/api/v1/mobility/hubs", params={"sort_by_utilization": "true"}
    )

    assert response.status_code == 200
    assert [hub["id"] for hub in response.json()] == ["HUB_METRO", "HUB_LIBRARY"]


def test_get_hub_detail_returns_404_for_unknown_hub(client):
    response = client.get("/api/v1/mobility/hubs/UNKNOWN")

    assert response.status_code == 404


def test_vehicle_list_filters_availability_type_and_status(client):
    available = client.get(
        "/api/v1/mobility/hubs/HUB_METRO/vehicles",
        params={"available_only": "true"},
    )
    low_battery = client.get(
        "/api/v1/mobility/hubs/HUB_METRO/vehicles",
        params={"vehicle_type": "MOTORBIKE"},
    )
    reserved = client.get(
        "/api/v1/mobility/hubs/HUB_METRO/vehicles",
        params={"status": "Reserved"},
    )

    assert [vehicle["id"] for vehicle in available.json()] == ["EV-001"]
    assert {vehicle["id"] for vehicle in low_battery.json()} == {"EV-002", "EV-004"}
    assert [vehicle["id"] for vehicle in reserved.json()] == ["EV-003"]
    assert next(v for v in low_battery.json() if v["id"] == "EV-002")["battery_status"] == "Low Battery"


def test_vehicle_availability_is_read_only_and_checks_status_and_battery(client):
    before = client.get("/api/v1/mobility/hubs/HUB_METRO/vehicles").json()

    available = client.get("/api/v1/mobility/vehicles/EV-001/availability")
    low_battery = client.get("/api/v1/mobility/vehicles/EV-002/availability")
    reserved = client.get("/api/v1/mobility/vehicles/EV-003/availability")
    after = client.get("/api/v1/mobility/hubs/HUB_METRO/vehicles").json()

    assert available.json() == {"vehicle_id": "EV-001", "available": True}
    assert low_battery.json()["available"] is False
    assert reserved.json()["available"] is False
    assert after == before


def test_vehicle_availability_returns_404_for_unknown_vehicle(client):
    response = client.get("/api/v1/mobility/vehicles/UNKNOWN/availability")

    assert response.status_code == 404


def test_parking_list_returns_state_counts_and_capacity(client):
    response = client.get("/api/v1/mobility/hubs/HUB_METRO/parking-spaces")

    assert response.status_code == 200
    body = response.json()
    assert body["counts"] == {
        "Available": 1,
        "Reserved": 2,
        "Occupied": 6,
        "Unavailable": 1,
    }
    assert body["capacity"]["spaces_available_for_return"] == 1


def test_capacity_metrics_exclude_unavailable_and_include_reserved(client):
    response = client.get("/api/v1/mobility/hubs/HUB_METRO/capacity")

    assert response.status_code == 200
    metrics = response.json()
    assert metrics["total_spaces"] == 10
    assert metrics["usable_capacity"] == 9
    assert metrics["physical_occupancy_percent"] == 66.7
    assert metrics["effective_utilization_percent"] == 88.9
    assert metrics["capacity_warning"] is True
    assert metrics["capacity_status"] == "Capacity Warning"


def test_capacity_handles_hub_with_zero_usable_spaces(client, monkeypatch):
    from backend.mobility import main as mobility_api

    for space in mobility_api.spaces.values():
        if space.hub_id == "HUB_LIBRARY":
            space.status = mobility_api.ParkingStatus.UNAVAILABLE

    response = client.get("/api/v1/mobility/hubs/HUB_LIBRARY/capacity")

    assert response.status_code == 200
    metrics = response.json()
    assert metrics["usable_capacity"] == 0
    assert metrics["physical_occupancy_percent"] is None
    assert metrics["effective_utilization_percent"] is None
    assert metrics["capacity_warning"] is False
    assert metrics["capacity_status"] == "N/A"
