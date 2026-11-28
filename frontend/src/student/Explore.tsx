/** Browse hubs/vehicles and reserve against a fresh server-side interval check. */
import { useMemo, useState } from "react";
import { api, formatTime, localInput, utcInput, query, number } from "../shared/api";
import type { Booking, Vehicle } from "../shared/api";
import type { PageProps } from "../shared/view";
import { useResource } from "../shared/hooks";
import {
  Battery,
  Button,
  Empty,
  ErrorState,
  Field,
  Icon,
  Loading,
  Modal,
  Notice,
  PageTitle,
  Panel,
  Status,
  label,
} from "../shared/ui";
import { CampusMap } from "../shared/CampusMap";
import { Alternatives } from "../shared/Alternatives";

const DURATION_PRESETS = [
  { label: "30 phút", minutes: 30 },
  { label: "1 giờ", minutes: 60 },
  { label: "2 giờ", minutes: 120 },
  { label: "4 giờ", minutes: 240 },
];

function estimateKm(vehicle: Vehicle) {
  const factor = vehicle.type === "MOTORBIKE" ? 0.7 : 0.45;
  return Math.max(1, Math.round(vehicle.battery_percent * factor));
}

export default function Explore(props: PageProps) {
  const { hubs, clock, revision, run, busy, go, user } = props;
  const [hubId, setHubId] = useState(hubs.find((h) => h.active)?.id ?? "HUB_METRO");
  const [search, setSearch] = useState("");
  const [area, setArea] = useState<"ALL" | "DHQG" | "Q10">("ALL");
  const [type, setType] = useState("");
  const [later, setLater] = useState(false);
  const [presetMinutes, setPresetMinutes] = useState<number | null>(60);
  const [onlyAvailable, setOnlyAvailable] = useState(false);
  const [sortBy, setSortBy] = useState<"battery" | "id">("battery");
  const [start, setStart] = useState(
    localInput(new Date(new Date(clock.current_time).getTime() + 5 * 60000)),
  );
  const [end, setEnd] = useState(
    localInput(new Date(new Date(clock.current_time).getTime() + 65 * 60000)),
  );
  const [receipt, setReceipt] = useState<Booking | null>(null);

  const visibleHubs = useMemo(() => {
    return hubs.filter((h) => {
      const isQ10 = h.id.startsWith("HUB_Q10_");
      if (area === "Q10" && !isQ10) return false;
      if (area === "DHQG" && isQ10) return false;
      if (search.trim()) {
        const q = search.trim().toLowerCase();
        return `${h.name} ${h.address}`.toLowerCase().includes(q);
      }
      return true;
    });
  }, [hubs, area, search]);

  const hub = hubs.find((h) => h.id === hubId) ?? hubs[0];
  const valid = Boolean(end && (!later || start));
  const state = useResource<{
    options: Array<{ vehicle: Vehicle; available: boolean; reasons: string[] }>;
  }>(
    valid && hub
      ? `/reservations/vehicle-options${query({ hub_id: hub.id, end_time: utcInput(end), start_time: later ? utcInput(start) : undefined, type })}`
      : null,
    revision,
  );

  const options = state.data?.options ?? [];

  const filteredOptions = useMemo(() => {
    const base = onlyAvailable ? options.filter((o) => o.available) : options;
    return [...base].sort((a, b) => {
      if (a.available !== b.available) return a.available ? -1 : 1;
      if (sortBy === "battery") return b.vehicle.battery_percent - a.vehicle.battery_percent;
      return a.vehicle.id.localeCompare(b.vehicle.id);
    });
  }, [options, onlyAvailable, sortBy]);

  const bestOption = useMemo(
    () =>
      [...options]
        .filter((o) => o.available)
        .sort((a, b) => b.vehicle.battery_percent - a.vehicle.battery_percent)[0] ?? null,
    [options],
  );

  const applyPreset = (minutes: number) => {
    const baseTime = later && start ? new Date(start).getTime() : new Date(clock.current_time).getTime();
    if (!later) {
      setStart(localInput(new Date(baseTime + 5 * 60000)));
    }
    setEnd(localInput(new Date(baseTime + (minutes + (later ? 0 : 5)) * 60000)));
    setPresetMinutes(minutes);
  };

  const reserve = async (vehicle: Vehicle) => {
    const result = await run(
      () =>
        api<{ reservation: Booking }>("/reservations/vehicles", "POST", {
          vehicle_id: vehicle.id,
          end_time: utcInput(end),
          start_time: later ? utcInput(start) : undefined,
          expected_vehicle_version: vehicle.version,
        }),
      `Đã giữ xe ${vehicle.id} cho bạn.`,
    );
    if (result) setReceipt(result.reservation);
  };

  if (!hub) return <Empty title="Chưa có Hub" />;

  const availableCount = options.filter((o) => o.available).length;

  return (
    <>
      <PageTitle
        title={`Chào ${user.name.split(" ").at(-1)}, chọn Hub để bắt đầu`}
        description="Chọn nhanh điểm đón, thời lượng thuê và giữ xe phù hợp nhất."
      >
        {user.role === "STUDENT" && (
          <Button variant="secondary" onClick={() => go("journeys")}>
            <Icon name="bike" size={17} />
            Chuyến đi của tôi
          </Button>
        )}
      </PageTitle>

      <Panel title="Sơ đồ mạng lưới Hub">
        <div className="mobile-hub-picker">
          <Field label="Chọn Hub">
            <select value={hub.id} onChange={(e) => setHubId(e.target.value)}>
              {hubs.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.name}
                </option>
              ))}
            </select>
          </Field>
        </div>
        <CampusMap hubs={hubs} selected={hub.id} select={setHubId} />
      </Panel>

      <Panel className="hub-switcher" title="Chọn nhanh điểm đón & trả">
        <div className="hub-switcher-top">
          <div className="inline wrap">
            {(
              [
                ["ALL", `Tất cả (${hubs.length})`],
                ["DHQG", `ĐHQG-HCM (${hubs.filter((h) => !h.id.startsWith("HUB_Q10_")).length})`],
                ["Q10", `Quận 10 (${hubs.filter((h) => h.id.startsWith("HUB_Q10_")).length})`],
              ] as const
            ).map(([key, text]) => (
              <button
                key={key}
                type="button"
                className={`pill ${area === key ? "active" : ""}`}
                onClick={() => setArea(key)}
              >
                {text}
              </button>
            ))}
          </div>
          <div className="search-input">
            <Icon name="search" size={17} />
            <input
              aria-label="Tìm Hub"
              placeholder="Tìm tên hoặc địa chỉ Hub…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>
        <div className="hub-strip" role="listbox" aria-label="Danh sách Hub">
          {visibleHubs.map((h) => (
            <button
              key={h.id}
              type="button"
              role="option"
              aria-selected={h.id === hub.id}
              className={`hub-chip ${h.id === hub.id ? "selected" : ""}`}
              onClick={() => setHubId(h.id)}
            >
              <strong>{h.name}</strong>
              <span className="hub-chip-meta">
                <span>{h.active ? `${h.capacity.spaces_available_for_return} chỗ trả` : "Tạm ngưng"}</span>
                <strong>{number(h.capacity.effective_utilization_percent, 0)}%</strong>
              </span>
            </button>
          ))}
        </div>
      </Panel>

      <div className="stack">
          <Panel
            title={hub.name}
            description={hub.address}
            action={<Status value={hub.active ? "Available" : "Unavailable"} />}
          >
            <div className="capacity-row">
              <span>
                {hub.capacity.occupied}/{hub.capacity.usable_capacity} chỗ đang có xe ·{" "}
                {hub.capacity.spaces_available_for_return} chỗ trống để trả
              </span>
              <strong>{number(hub.capacity.effective_utilization_percent, 0)}% sử dụng</strong>
            </div>
            <div className="progress-track">
              <i style={{ width: `${hub.capacity.effective_utilization_percent ?? 0}%` }} />
            </div>

            <div className="pill-row">
              <span className="small muted" style={{ fontWeight: 600 }}>
                Thời lượng nhanh:
              </span>
              {DURATION_PRESETS.map((p) => (
                <button
                  key={p.minutes}
                  type="button"
                  className={`pill ${presetMinutes === p.minutes ? "active" : ""}`}
                  onClick={() => applyPreset(p.minutes)}
                >
                  {p.label}
                </button>
              ))}
            </div>

            <div className="form-grid booking-filters">
              <Field label="Thời điểm nhận">
                <select
                  value={later ? "later" : "now"}
                  onChange={(e) => setLater(e.target.value === "later")}
                >
                  <option value="now">Ngay bây giờ</option>
                  <option value="later">Đặt trước theo giờ</option>
                </select>
              </Field>
              {later && (
                <Field label="Giờ nhận">
                  <input
                    type="datetime-local"
                    required
                    value={start}
                    onChange={(e) => {
                      setStart(e.target.value);
                      setPresetMinutes(null);
                    }}
                  />
                </Field>
              )}
              <Field label="Trả xe dự kiến">
                <input
                  type="datetime-local"
                  required
                  value={end}
                  onChange={(e) => {
                    setEnd(e.target.value);
                    setPresetMinutes(null);
                  }}
                />
              </Field>
              <Field label="Loại xe">
                <select value={type} onChange={(e) => setType(e.target.value)}>
                  <option value="">Tất cả loại xe</option>
                  <option value="BIKE">Xe đạp điện</option>
                  <option value="MOTORBIKE">Xe máy điện</option>
                </select>
              </Field>
            </div>

            {user.role === "STUDENT" && bestOption && !state.loading && (
              <div className="quick-pick-card">
                <div className="quick-pick-meta">
                  <span className="quick-pick-icon">
                    <Icon name="sparkles" size={20} />
                  </span>
                  <div>
                    <strong>
                      Gợi ý tốt nhất: {bestOption.vehicle.id} ({label(bestOption.vehicle.type)})
                    </strong>
                    <p>
                      Pin {number(bestOption.vehicle.battery_percent, 0)}% · ước tính đi được ~
                      {estimateKm(bestOption.vehicle)} km
                    </p>
                  </div>
                </div>
                <Button disabled={busy} onClick={() => reserve(bestOption.vehicle)}>
                  Đặt nhanh xe này
                  <Icon name="arrow" size={16} />
                </Button>
              </div>
            )}

            <div className="filter-toolbar" style={{ marginTop: 20 }}>
              <div className="inline">
                <h3>
                  Danh sách xe ({availableCount}/{options.length} sẵn sàng)
                </h3>
              </div>
              <div className="inline wrap">
                <button
                  type="button"
                  className={`pill ${onlyAvailable ? "active" : ""}`}
                  onClick={() => setOnlyAvailable((v) => !v)}
                >
                  Chỉ xe sẵn sàng
                </button>
                <button
                  type="button"
                  className={`pill ${sortBy === "battery" ? "active" : ""}`}
                  onClick={() => setSortBy((s) => (s === "battery" ? "id" : "battery"))}
                >
                  Sắp xếp: {sortBy === "battery" ? "Pin cao nhất" : "Mã xe"}
                </button>
              </div>
            </div>

            {state.loading ? (
              <Loading />
            ) : state.error ? (
              <ErrorState error={state.error} retry={state.reload} />
            ) : (
              <div className="vehicle-grid">
                {filteredOptions.map(({ vehicle, available, reasons }) => (
                  <article
                    className={`vehicle-card ${!available ? "unavailable" : ""}`}
                    key={vehicle.id}
                  >
                    <div className="vehicle-top">
                      <span className="small muted">{label(vehicle.type)}</span>
                      <Status value={vehicle.status} />
                    </div>
                    <div className="vehicle-title">
                      <strong>{vehicle.id}</strong>
                      <Battery value={vehicle.battery_percent} />
                    </div>
                    <div className="vehicle-specs">
                      <span>Tầm hoạt động</span>
                      <strong>~{estimateKm(vehicle)} km</strong>
                    </div>
                    {!available && <p className="small muted">{reasons.join(" ")}</p>}
                    {user.role === "STUDENT" && (
                      <Button disabled={busy || !available} onClick={() => reserve(vehicle)}>
                        {available ? "Giữ xe này" : "Chưa khả dụng"}
                        {available && <Icon name="arrow" size={16} />}
                      </Button>
                    )}
                  </article>
                ))}
              </div>
            )}
            {!state.loading && !state.error && !filteredOptions.length && (
              <Empty
                title="Không có xe phù hợp bộ lọc"
                description="Thử tắt bộ lọc hoặc chọn một Hub khác trên sơ đồ."
              />
            )}
          </Panel>
          <Alternatives hubId={hub.id} intent="pickup" revision={revision} select={setHubId} />
      </div>

      {receipt && (
        <Modal title="Xe đã được giữ cho bạn" close={() => setReceipt(null)}>
          <div className="success-mark">
            <Icon name="check" size={30} />
          </div>
          <h3 className="center">Hẹn bạn tại {hubs.find((h) => h.id === receipt.hub_id)?.name}</h3>
          <dl className="detail-list">
            <dt>Xe</dt>
            <dd className="mono">{receipt.vehicle_id}</dd>
            <dt>Giờ bắt đầu</dt>
            <dd>{formatTime(receipt.start_time)}</dd>
            <dt>Hạn nhận xe</dt>
            <dd>{formatTime(receipt.pickup_deadline)}</dd>
            <dt>Mã đặt xe</dt>
            <dd className="mono">{receipt.id}</dd>
          </dl>
          <Notice>
            Đến Hub và bấm “Nhận xe” trong Chuyến đi của tôi trước hạn 15 phút.
          </Notice>
          <div className="modal-actions">
            <Button
              onClick={() => {
                setReceipt(null);
                go("journeys");
              }}
            >
              Mở Chuyến đi của tôi
              <Icon name="arrow" />
            </Button>
          </div>
        </Modal>
      )}
    </>
  );
}
