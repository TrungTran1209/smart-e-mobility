/** Rental persists while a student parks temporarily to charge. */
import { useState } from "react";
import { api, formatTime, number } from "../shared/api";
import type { Booking, Rental, Vehicle, ChargeRequest } from "../shared/api";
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
} from "../shared/ui";
import { Alternatives } from "../shared/Alternatives";

export default function Journeys(props: PageProps) {
  const { hubs, run, busy, revision, go, clock } = props;
  const bookings = useResource<Booking[]>("/reservations/vehicles", revision);
  const rentals = useResource<Rental[]>("/rental-sessions", revision);
  const [task, setTask] = useState<{ rental: Rental; mode: "return" | "charge" } | null>(null);
  const [cancel, setCancel] = useState<Booking | null>(null);
  const [hubId, setHubId] = useState(hubs.find((h) => h.active)?.id ?? "");
  const [battery, setBattery] = useState(50);
  const [declarePin, setDeclarePin] = useState(false);
  const [tab, setTab] = useState<"current" | "history">("current");
  const [reportOpen, setReportOpen] = useState(false);
  const [reportType, setReportType] = useState<"VEHICLE_FAILURE" | "CHARGER_FAILURE" | "OTHER">(
    "VEHICLE_FAILURE",
  );
  const [reportHubId, setReportHubId] = useState(hubs.find((h) => h.active)?.id ?? "");
  const [reportTitle, setReportTitle] = useState("");
  const [reportDesc, setReportDesc] = useState("");
  const vehicle = useResource<Vehicle>(
    task ? `/mobility/vehicles/${task.rental.vehicle_id}` : null,
    revision,
  );
  const charging = useResource<ChargeRequest[]>("/charging/requests", revision);
  const activeCharge = charging.data?.find(
    (r) => r.rental_session_id === task?.rental.id && ["ACTIVE", "QUEUED"].includes(r.status),
  );
  const act = async () => {
    if (!task) return;
    const body = {
      hub_id: hubId,
      battery_percent: declarePin && activeCharge?.status !== "ACTIVE" ? battery : undefined,
    };
    const result = await run(
      () =>
        task.mode === "return"
          ? api(`/rental-sessions/${task.rental.id}/return`, "POST", body)
          : api("/charging/requests", "POST", {
              ...body,
              vehicle_type: "SHARED",
              vehicle_id: task.rental.vehicle_id,
              rental_session_id: task.rental.id,
            }),
      task.mode === "return"
        ? "Đã trả xe và kết thúc chuyến đi."
        : "Đã gửi yêu cầu sạc; chuyến đi vẫn đang hoạt động.",
    );
    if (result) {
      setTask(null);
      if (task.mode === "charge") go("charging");
    }
  };
  if (bookings.loading || rentals.loading) return <Loading />;
  if (bookings.error || rentals.error)
    return (
      <ErrorState
        error={bookings.error || rentals.error}
        retry={() => {
          bookings.reload();
          rentals.reload();
        }}
      />
    );
  const pending = bookings.data?.filter((b) => b.status === "RESERVED") ?? [];
  const active = rentals.data?.filter((r) => r.status === "ACTIVE") ?? [];
  const history =
    rentals.data
      ?.filter((r) => r.status !== "ACTIVE")
      .sort((a, b) => b.started_at.localeCompare(a.started_at)) ?? [];
  const totalMinutes = history.reduce((sum, r) => sum + (r.duration_minutes ?? 0), 0);
  const estimatedKm = totalMinutes * 0.25;
  const co2SavedKg = estimatedKm * 0.09;

  const openReport = (defaultHub?: string, defaultTitle?: string) => {
    setReportHubId(defaultHub ?? active[0]?.start_hub_id ?? pending[0]?.hub_id ?? hubs.find((h) => h.active)?.id ?? "");
    setReportTitle(defaultTitle ?? "");
    setReportDesc("");
    setReportType("VEHICLE_FAILURE");
    setReportOpen(true);
  };

  return (
    <>
      <PageTitle
        title="Chuyến đi của tôi"
        description="Nhận xe đã giữ, sạc giữa chuyến, báo sự cố hoặc trả xe tại một Hub còn chỗ."
      >
        <Button variant="secondary" onClick={() => openReport()}>
          <Icon name="alert" size={16} />
          Báo sự cố
        </Button>
        <Button variant="secondary" onClick={() => go("explore")}>
          <Icon name="pin" size={16} />
          Tìm & đặt xe mới
        </Button>
      </PageTitle>
      <div className="kpi-grid three">
        <Kpi
          title="Chuyến đã hoàn tất"
          value={history.length}
          detail={`${number(totalMinutes, 0)} phút di chuyển`}
          icon="bike"
        />
        <Kpi
          title="Quãng đường ước tính"
          value={`${number(estimatedKm, 1)} km`}
          detail="Tích lũy bằng xe điện"
          icon="pin"
        />
        <Kpi
          title="CO₂ tiết kiệm ước tính"
          value={`${number(co2SavedKg, 2)} kg`}
          detail="So với xe máy xăng"
          icon="sparkles"
        />
      </div>
      <div className="view-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={tab === "current"}
          className={`view-tab ${tab === "current" ? "active" : ""}`}
          onClick={() => setTab("current")}
        >
          Đang diễn ra
          <span className="view-tab-count">{pending.length + active.length}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "history"}
          className={`view-tab ${tab === "history" ? "active" : ""}`}
          onClick={() => setTab("history")}
        >
          Lịch sử
          <span className="view-tab-count">{history.length}</span>
        </button>
      </div>
      {tab === "current" && (
      <>
      {pending.map((booking) => (
        <Panel
          key={booking.id}
          title={`Xe ${booking.vehicle_id} đang chờ bạn`}
          action={<Status value={booking.status} />}
        >
          <div className="booking-summary">
            <div>
              <span className="muted small">Điểm nhận</span>
              <strong>{hubs.find((h) => h.id === booking.hub_id)?.name}</strong>
            </div>
            <div>
              <span className="muted small">Bắt đầu</span>
              <strong>{formatTime(booking.start_time)}</strong>
            </div>
            <div>
              <span className="muted small">Hạn nhận</span>
              <strong>{formatTime(booking.pickup_deadline)}</strong>
            </div>
          </div>
          <div className="actions">
            <Button
              disabled={busy || new Date(clock.current_time) < new Date(booking.start_time)}
              onClick={() =>
                run(
                  () => api(`/reservations/vehicles/${booking.id}/pickup`, "POST"),
                  "Đã nhận xe. Chúc bạn một chuyến đi an toàn!",
                )
              }
            >
              <Icon name="bike" />
              Nhận xe
            </Button>
            <Button variant="secondary" disabled={busy} onClick={() => setCancel(booking)}>
              Hủy đặt xe
            </Button>
          </div>
          {new Date(clock.current_time) < new Date(booking.start_time) && (
            <p className="small muted">Chưa đến giờ nhận xe.</p>
          )}
        </Panel>
      ))}
      {active.map((rental) => (
        <Panel
          className="active-trip"
          key={rental.id}
          title={`Đang đi cùng ${rental.vehicle_id}`}
          action={<Status value="ACTIVE" />}
        >
          <div className="trip-visual">
            <span className="trip-bike">
              <Icon name="bike" size={90} />
            </span>
            <div>
              <p className="muted">
                Xuất phát từ {hubs.find((h) => h.id === rental.start_hub_id)?.name}
              </p>
              <h3>{formatTime(rental.started_at)}</h3>
              <p className="small muted">Chuyến đi được giữ cho đến khi bạn xác nhận trả xe.</p>
            </div>
          </div>
          <div className="actions">
            <Button
              disabled={busy}
              onClick={() => {
                setHubId(rental.start_hub_id);
                setTask({ rental, mode: "return" });
                setDeclarePin(false);
              }}
            >
              <Icon name="pin" />
              Trả xe & kết thúc
            </Button>
            <Button
              variant="secondary"
              disabled={busy}
              onClick={() => {
                setHubId(rental.start_hub_id);
                setTask({ rental, mode: "charge" });
                setDeclarePin(false);
              }}
            >
              <Icon name="bolt" />
              Đỗ tạm để sạc
            </Button>
            <Button
              variant="ghost"
              disabled={busy}
              onClick={() =>
                run(
                  () => api(`/rental-sessions/${rental.id}/resume`, "POST"),
                  "Đã rời chỗ đỗ tạm, tiếp tục chuyến đi.",
                )
              }
            >
              Tiếp tục sau khi sạc
            </Button>
          </div>
        </Panel>
      ))}
      {!pending.length && !active.length && (
        <Panel>
          <Empty
            title="Sẵn sàng cho chuyến tiếp theo"
            description="Chọn một chiếc xe tại Hub gần bạn để bắt đầu."
          >
            <Button onClick={() => go("explore")}>
              Tìm & giữ xe ngay
              <Icon name="arrow" />
            </Button>
          </Empty>
        </Panel>
      )}
      </>
      )}
      {tab === "history" && (
      <>
      <Panel title="Lịch sử chuyến đi">
        {history.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Xe</th>
                  <th>Bắt đầu</th>
                  <th>Trả tại</th>
                  <th>Thời lượng</th>
                  <th>Trạng thái</th>
                </tr>
              </thead>
              <tbody>
                {history.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <strong>{r.vehicle_id}</strong>
                    </td>
                    <td>{formatTime(r.started_at)}</td>
                    <td>{hubs.find((h) => h.id === r.end_hub_id)?.name ?? "—"}</td>
                    <td>{number(r.duration_minutes, 1)} phút</td>
                    <td>
                      <Status value={r.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="muted">Chưa có chuyến đã kết thúc.</p>
        )}
      </Panel>
      <Panel title="Các lượt đặt trước đây">
        <div className="record-list">
          {bookings.data
            ?.filter((b) => !["RESERVED", "PICKED_UP", "COMPLETED"].includes(b.status))
            .map((b) => (
              <div className="record-row" key={b.id}>
                <div>
                  <strong>{b.vehicle_id}</strong>
                  <p className="small muted">{formatTime(b.start_time)}</p>
                </div>
                <Status value={b.status} />
              </div>
            ))}
        </div>
      </Panel>
      </>
      )}
      {cancel && (
        <Modal title="Hủy lượt giữ xe?" close={() => setCancel(null)}>
          <p>Xe {cancel.vehicle_id} sẽ được mở lại cho các lượt đặt khác.</p>
          <div className="modal-actions">
            <Button variant="secondary" onClick={() => setCancel(null)}>
              Giữ lại đơn
            </Button>
            <Button
              variant="danger"
              disabled={busy}
              onClick={async () => {
                const result = await run(
                  () => api(`/reservations/vehicles/${cancel.id}/cancel`, "POST"),
                  "Đã hủy đặt xe.",
                );
                if (result) setCancel(null);
              }}
            >
              Xác nhận hủy
            </Button>
          </div>
        </Modal>
      )}
      {task && (
        <Modal
          title={task.mode === "return" ? "Chọn nơi trả xe" : "Đỗ tạm và yêu cầu sạc"}
          close={() => setTask(null)}
        >
          <form
            onSubmit={(e) => {
              e.preventDefault();
              act();
            }}
          >
            <div className="stack">
              <Field label="Hub">
                <select value={hubId} onChange={(e) => setHubId(e.target.value)}>
                  {hubs
                    .filter((h) => h.active)
                    .map((h) => (
                      <option key={h.id} value={h.id}>
                        {h.name} · {h.capacity.spaces_available_for_return} chỗ nhận
                      </option>
                    ))}
                </select>
              </Field>
              {vehicle.data && (
                <p className="inline">
                  Mức pin hiện tại <Battery value={vehicle.data.battery_percent} />
                </p>
              )}
              {activeCharge?.status === "ACTIVE" ? (
                <Notice>
                  Phiên sạc đang cập nhật pin. Khi trả xe tại Hub đang đỗ, lượt sạc được chuyển sang
                  xe của Hub và tiếp tục hoạt động.
                </Notice>
              ) : (
                <>
                  <label className="checkbox">
                    <input
                      type="checkbox"
                      checked={declarePin}
                      onChange={(e) => setDeclarePin(e.target.checked)}
                    />
                    Cập nhật mức pin sau chuyến đi
                  </label>
                  {declarePin && (
                    <Field label="Mức pin (%)">
                      <input
                        type="number"
                        min="0"
                        max="100"
                        value={battery}
                        onChange={(e) => setBattery(Number(e.target.value))}
                        required
                      />
                    </Field>
                  )}
                </>
              )}
              {task.mode === "charge" && (
                <Notice>
                  Đỗ tạm không kết thúc chuyến đi. Sau khi sạc, dùng “Tiếp tục sau khi sạc” hoặc trả
                  xe để hoàn tất.
                </Notice>
              )}
              <Alternatives
                hubId={hubId}
                intent={task.mode === "return" ? "return" : "charging"}
                revision={revision}
                select={setHubId}
              />
              <div className="modal-actions">
                <Button type="submit" disabled={busy}>
                  {busy
                    ? "Đang xử lý…"
                    : task.mode === "return"
                      ? "Xác nhận trả xe"
                      : "Gửi yêu cầu sạc"}
                </Button>
              </div>
            </div>
          </form>
        </Modal>
      )}
      {reportOpen && (
        <Modal title="Báo sự cố cho Điều phối viên" close={() => setReportOpen(false)}>
          <form
            className="stack"
            onSubmit={async (e) => {
              e.preventDefault();
              const result = await run(
                () =>
                  api("/operations/student-incidents", "POST", {
                    type: reportType,
                    title: reportTitle.trim(),
                    description: reportDesc.trim(),
                    hub_id: reportHubId || null,
                    resource_type: active[0] ? "Vehicle" : null,
                    resource_id: active[0]?.vehicle_id ?? null,
                  }),
                "Đã gửi báo cáo sự cố tới đội điều phối.",
              );
              if (result) setReportOpen(false);
            }}
          >
            <Field label="Loại sự cố">
              <select
                value={reportType}
                onChange={(e) =>
                  setReportType(e.target.value as "VEHICLE_FAILURE" | "CHARGER_FAILURE" | "OTHER")
                }
              >
                <option value="VEHICLE_FAILURE">Sự cố xe (phanh, pin, khóa…)</option>
                <option value="CHARGER_FAILURE">Lỗi cổng sạc tại Hub</option>
                <option value="OTHER">Vấn đề khác</option>
              </select>
            </Field>
            <Field label="Hub liên quan">
              <select value={reportHubId} onChange={(e) => setReportHubId(e.target.value)}>
                {hubs
                  .filter((h) => h.active)
                  .map((h) => (
                    <option key={h.id} value={h.id}>
                      {h.name}
                    </option>
                  ))}
              </select>
            </Field>
            <Field label="Tiêu đề ngắn">
              <input
                required
                maxLength={160}
                value={reportTitle}
                onChange={(e) => setReportTitle(e.target.value)}
                placeholder="VD: Xe EV-001 bị kẹt phanh trước"
              />
            </Field>
            <Field label="Mô tả chi tiết">
              <textarea
                required
                maxLength={2000}
                value={reportDesc}
                onChange={(e) => setReportDesc(e.target.value)}
                placeholder="Mô tả tình trạng bạn gặp phải để điều phối viên hỗ trợ nhanh…"
              />
            </Field>
            <div className="modal-actions">
              <Button variant="secondary" type="button" onClick={() => setReportOpen(false)}>
                Hủy
              </Button>
              <Button type="submit" disabled={busy}>
                {busy ? "Đang gửi…" : "Gửi báo cáo"}
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}
