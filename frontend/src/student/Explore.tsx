/** P1 + P2: browse resources and reserve against a fresh server-side interval check. */
import { useState } from "react";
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
  Kpi,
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

export default function Explore(props: PageProps) {
  const { hubs, clock, revision, run, busy, go, user } = props;
  const [hubId, setHubId] = useState(hubs.find((h) => h.active)?.id ?? "HUB-METRO");
  const [search, setSearch] = useState("");
  const [type, setType] = useState("");
  const [later, setLater] = useState(false);
  const [start, setStart] = useState(
    localInput(new Date(new Date(clock.current_time).getTime() + 5 * 60000)),
  );
  const [end, setEnd] = useState(
    localInput(new Date(new Date(clock.current_time).getTime() + 65 * 60000)),
  );
  const [receipt, setReceipt] = useState<Booking | null>(null);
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
  const reserve = async (vehicle: Vehicle) => {
    const result = await run(
      () =>
        api<{ reservation: Booking }>("/reservations/vehicles", "POST", {
          vehicle_id: vehicle.id,
          end_time: utcInput(end),
          start_time: later ? utcInput(start) : undefined,
          expected_vehicle_version: vehicle.version,
        }),
      "Đã giữ xe cho bạn.",
    );
    if (result) setReceipt(result.reservation);
  };
  if (!hub) return <Empty title="Chưa có Hub" />;
  return (
    <>
      <PageTitle
        eyebrow="DI CHUYỂN TRONG KHUÔN VIÊN"
        title={`Chào ${user.name.split(" ").at(-1)}, đi đâu hôm nay?`}
        description="Tìm xe gần bạn, chọn thời gian và bắt đầu một chuyến đi nhẹ nhàng."
      />
      <div className="hero-strip">
        <div>
          <span className="badge good">
            <i />
            Mạng lưới đang hoạt động
          </span>
          <h2>
            Một chuyến đi nhỏ.
            <br />
            Một khuôn viên xanh hơn.
          </h2>
          <p>Xe điện, chỗ đỗ và điểm sạc trong cùng một nơi.</p>
        </div>
        <div className="hero-bike" aria-hidden="true">
          <Icon name="bike" size={150} />
          <span className="hero-orbit">
            <Icon name="bolt" size={27} />
          </span>
        </div>
      </div>
      <div className="kpi-grid three">
        <Kpi
          title="Hub đang mở"
          value={hubs.filter((h) => h.active).length}
          icon="pin"
          detail="Trong mạng lưới khuôn viên"
        />
        <Kpi
          title="Chỗ có thể nhận xe"
          value={hubs.reduce((n, h) => n + h.capacity.spaces_available_for_return, 0)}
          icon="home"
          detail="Đã tính lịch giữ chỗ"
        />
        <Kpi
          title="Thời gian hệ thống"
          value={new Date(clock.current_time).toLocaleTimeString("vi-VN", {
            hour: "2-digit",
            minute: "2-digit",
          })}
          icon="clock"
          detail={new Date(clock.current_time).toLocaleDateString("vi-VN")}
        />
      </div>
      <Panel title="Khám phá các Hub" description="Chọn điểm trên sơ đồ hoặc trong danh sách.">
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
      <div className="explore-layout">
        <Panel className="hub-list" title="Điểm đón & trả">
          <div className="search-input">
            <Icon name="search" size={18} />
            <input
              aria-label="Tìm Hub"
              placeholder="Tìm theo tên, địa chỉ…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          {hubs
            .filter((h) => `${h.name} ${h.address}`.toLowerCase().includes(search.toLowerCase()))
            .map((h) => (
              <button
                key={h.id}
                className={`hub-option ${h.id === hub.id ? "selected" : ""}`}
                onClick={() => setHubId(h.id)}
              >
                <span className="icon-tile">
                  <Icon name="pin" />
                </span>
                <span>
                  <strong>{h.name}</strong>
                  <small>{h.address}</small>
                  <span className="small">
                    {h.active
                      ? `${h.capacity.spaces_available_for_return} chỗ nhận xe`
                      : "Tạm ngưng tiếp nhận"}
                  </span>
                </span>
                <Icon name="arrow" size={16} />
              </button>
            ))}
        </Panel>
        <div className="stack">
          <Panel
            title={hub.name}
            description={hub.address}
            action={<Status value={hub.active ? "Available" : "Unavailable"} />}
          >
            <div className="capacity-row">
              <span>
                {hub.capacity.occupied}/{hub.capacity.usable_capacity} chỗ đang có xe
              </span>
              <strong>{number(hub.capacity.effective_utilization_percent, 0)}% sử dụng</strong>
            </div>
            <div className="progress-track">
              <i style={{ width: `${hub.capacity.effective_utilization_percent ?? 0}%` }} />
            </div>
            <div className="form-grid booking-filters">
              <Field label="Bắt đầu">
                <select
                  value={later ? "later" : "now"}
                  onChange={(e) => setLater(e.target.value === "later")}
                >
                  <option value="now">Ngay bây giờ</option>
                  <option value="later">Chọn giờ nhận</option>
                </select>
              </Field>
              {later && (
                <Field label="Giờ nhận">
                  <input
                    type="datetime-local"
                    required
                    value={start}
                    onChange={(e) => setStart(e.target.value)}
                  />
                </Field>
              )}
              <Field label="Kết thúc dự kiến">
                <input
                  type="datetime-local"
                  required
                  value={end}
                  onChange={(e) => setEnd(e.target.value)}
                />
              </Field>
              <Field label="Loại xe">
                <select value={type} onChange={(e) => setType(e.target.value)}>
                  <option value="">Tất cả xe điện</option>
                  <option value="BIKE">Xe đạp điện</option>
                  <option value="MOTORBIKE">Xe máy điện</option>
                </select>
              </Field>
            </div>
            <Button
              variant="ghost"
              onClick={() => {
                const current = new Date(clock.current_time).getTime();
                setStart(localInput(new Date(current + 5 * 60000)));
                setEnd(localInput(new Date(current + 65 * 60000)));
              }}
            >
              Chọn lại giờ từ hiện tại
            </Button>
            <div className="section-heading">
              <h3>Xe cho khoảng giờ bạn chọn</h3>
              <span className="small muted">
                {options.filter((o) => o.available).length} xe có thể đặt
              </span>
            </div>
            {state.loading ? (
              <Loading />
            ) : state.error ? (
              <ErrorState error={state.error} retry={state.reload} />
            ) : (
              <div className="vehicle-grid">
                {options.map(({ vehicle, available, reasons }) => (
                  <article
                    className={`vehicle-card ${!available ? "unavailable" : ""}`}
                    key={vehicle.id}
                  >
                    <div className="vehicle-top">
                      <span className="small muted">{label(vehicle.type)}</span>
                      <Status value={vehicle.status} />
                    </div>
                    <div className="vehicle-illustration">
                      <Icon name="bike" size={70} />
                    </div>
                    <div className="vehicle-title">
                      <strong>{vehicle.id}</strong>
                      <Battery value={vehicle.battery_percent} />
                    </div>
                    <p className="small muted">
                      {available ? "Đủ pin và không trùng lịch đã giữ." : reasons.join(" ")}
                    </p>
                    {user.role === "STUDENT" && (
                      <Button disabled={busy || !available} onClick={() => reserve(vehicle)}>
                        Giữ xe này
                        <Icon name="arrow" size={17} />
                      </Button>
                    )}
                  </article>
                ))}
              </div>
            )}
            {!state.loading && !state.error && !options.length && (
              <Empty
                title="Chưa có xe tại Hub"
                description="Bạn có thể chọn một Hub khác trên sơ đồ."
              />
            )}
            <p className="small muted footnote">
              Pin cần trên 25%. Nhận xe trước hạn 15 phút kể từ giờ bắt đầu; kết quả được kiểm tra
              lại khi xác nhận.
            </p>
          </Panel>
          <Alternatives hubId={hub.id} intent="pickup" revision={revision} select={setHubId} />
        </div>
      </div>
      {receipt && (
        <Modal title="Xe đã được giữ cho bạn" close={() => setReceipt(null)}>
          <div className="success-mark">
            <Icon name="check" size={30} />
          </div>
          <h3 className="center">Hẹn bạn tại {hubs.find((h) => h.id === receipt.hub_id)?.name}</h3>
          <dl className="detail-list">
            <dt>Xe</dt>
            <dd>{receipt.vehicle_id}</dd>
            <dt>Giờ bắt đầu</dt>
            <dd>{formatTime(receipt.start_time)}</dd>
            <dt>Hạn nhận xe</dt>
            <dd>{formatTime(receipt.pickup_deadline)}</dd>
            <dt>Mã đặt xe</dt>
            <dd className="mono">{receipt.id}</dd>
          </dl>
          <Notice>
            Đến Hub và bấm “Nhận xe” trong Chuyến đi của tôi. Giữ xe chưa bắt đầu chuyến đi.
          </Notice>
          <div className="modal-actions">
            <Button
              onClick={() => {
                setReceipt(null);
                go("journeys");
              }}
            >
              Xem chuyến đi của tôi
              <Icon name="arrow" />
            </Button>
          </div>
        </Modal>
      )}
    </>
  );
}
