/** Paired private parking/charging and visible queue/session lifecycle. */
import { useState } from "react";
import { api, formatTime, localInput, utcInput, query, number } from "../shared/api";
import type {
  ChargeRequest,
  ChargeSession,
  ParkingBooking,
  Point,
  PrivateVehicle,
  Vehicle,
} from "../shared/api";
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
} from "../shared/ui";
import { Alternatives } from "../shared/Alternatives";

type ChargeDetail = {
  request: ChargeRequest;
  session: ChargeSession | null;
  parking_reservation: ParkingBooking | null;
};
export default function Charging(props: PageProps) {
  const { hubs, user, clock, revision, run, busy } = props;
  const student = user.role === "STUDENT";
  const [hubId, setHubId] = useState(hubs.find((h) => h.active)?.id ?? "");
  const [bookingOpen, setBookingOpen] = useState(false);
  const [privateOpen, setPrivateOpen] = useState(false);
  const [pair, setPair] = useState(true);
  const [privateId, setPrivateId] = useState("");
  const [pin, setPin] = useState(40);
  const [plate, setPlate] = useState("");
  const [start, setStart] = useState(
    localInput(new Date(new Date(clock.current_time).getTime() + 5 * 60000)),
  );
  const [end, setEnd] = useState(
    localInput(new Date(new Date(clock.current_time).getTime() + 65 * 60000)),
  );
  const [detailId, setDetailId] = useState<string | null>(null);
  const [fleetId, setFleetId] = useState("");
  const [confirmPoint, setConfirmPoint] = useState<Point | null>(null);
  const [tab, setTab] = useState<"active" | "hub" | "history">("active");
  const [durationMin, setDurationMin] = useState<number | null>(60);
  const requests = useResource<ChargeRequest[]>(
    `/charging/requests${query(student ? {} : { hub_id: hubId })}`,
    revision,
  );
  const privateVehicles = useResource<PrivateVehicle[]>(
    student ? "/charging/private-vehicles" : null,
    revision,
  );
  const parking = useResource<ParkingBooking[]>(student ? "/reservations/parking" : null, revision);
  const points = useResource<Point[]>(`/charging/hubs/${hubId}/points`, revision);
  const queue = useResource<
    Array<{
      position: number;
      request_id: string | null;
      is_mine: boolean;
      reason: string;
      waited_minutes: number;
    }>
  >(`/charging/hubs/${hubId}/queue`, revision);
  const vehicles = useResource<Vehicle[]>(
    !student ? `/mobility/hubs/${hubId}/vehicles` : null,
    revision,
  );
  const detail = useResource<ChargeDetail>(
    detailId ? `/charging/requests/${detailId}` : null,
    revision,
  );
  const available = useResource<{
    points: Point[];
    parking_space_ids: string[];
    pair_available: boolean;
  }>(
    bookingOpen && start && end
      ? `/charging/hubs/${hubId}/availability${query({ start_time: utcInput(start), end_time: utcInput(end) })}`
      : null,
    revision,
  );
  const selectedPrivate = privateId || privateVehicles.data?.[0]?.id || "";
  const openBooking = () => {
    const current = new Date(clock.current_time).getTime();
    setStart(localInput(new Date(current + 5 * 60000)));
    setEnd(localInput(new Date(current + 65 * 60000)));
    setPin(privateVehicles.data?.find((v) => v.id === selectedPrivate)?.battery_percent ?? 40);
    setBookingOpen(true);
  };
  const submitBooking = async () => {
    const body = {
      private_vehicle_id: selectedPrivate,
      hub_id: hubId,
      start_time: utcInput(start),
      end_time: utcInput(end),
    };
    const result = await run(
      () =>
        pair
          ? api("/charging/scheduled-requests", "POST", { ...body, expected_battery_percent: pin })
          : api("/reservations/parking", "POST", body),
      pair ? "Đã đặt đồng thời chỗ đỗ và cổng sạc." : "Đã đặt chỗ đỗ xe cá nhân.",
    );
    if (result) setBookingOpen(false);
  };
  const mutateRequest = async (request: ChargeRequest, action: string) =>
    run(
      () =>
        api(
          `/charging/requests/${request.id}/${action}`,
          "POST",
          action === "check-in" ? { battery_percent: pin } : undefined,
        ),
      action === "check-in" ? "Đã check-in và bắt đầu lượt sạc." : "Đã cập nhật lượt sạc.",
    );
  const active =
    requests.data?.filter((r) => ["ACTIVE", "QUEUED", "SCHEDULED"].includes(r.status)) ?? [];
  const historical =
    requests.data?.filter((r) => !["ACTIVE", "QUEUED", "SCHEDULED"].includes(r.status)) ?? [];
  return (
    <>
      <PageTitle
        eyebrow="NĂNG LƯỢNG CHO CHUYẾN TIẾP THEO"
        title={student ? "Đỗ xe & sạc điện" : "Điều phối sạc"}
        description={
          student
            ? "Đặt chỗ cho xe cá nhân và theo dõi lượt sạc của bạn."
            : "Theo dõi thứ tự hàng chờ, cổng sạc và các phiên đang hoạt động."
        }
      >
        {student && (
          <>
            <Button variant="secondary" onClick={() => setPrivateOpen(true)}>
              Thêm xe cá nhân
            </Button>
            <Button onClick={openBooking}>
              <Icon name="bolt" />
              Đặt chỗ đỗ / sạc
            </Button>
          </>
        )}
      </PageTitle>
      <div className="view-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={tab === "active"}
          className={`view-tab ${tab === "active" ? "active" : ""}`}
          onClick={() => setTab("active")}
        >
          {student ? "Lượt sạc & Đỗ xe" : "Yêu cầu đang xử lý"}
          <span className="view-tab-count">{active.length}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "hub"}
          className={`view-tab ${tab === "hub" ? "active" : ""}`}
          onClick={() => setTab("hub")}
        >
          Cổng sạc & Hàng chờ
          <span className="view-tab-count">{queue.data?.length ?? 0}</span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === "history"}
          className={`view-tab ${tab === "history" ? "active" : ""}`}
          onClick={() => setTab("history")}
        >
          Lịch sử
          <span className="view-tab-count">{historical.length}</span>
        </button>
      </div>

      {tab === "hub" && (
        <>
          <div className="toolbar">
            <Field label="Xem tại Hub">
              <select value={hubId} onChange={(e) => setHubId(e.target.value)}>
                {hubs
                  .filter((h) => h.active)
                  .map((h) => (
                    <option key={h.id} value={h.id}>
                      {h.name}
                    </option>
                  ))}
              </select>
            </Field>
            <Button variant="secondary" onClick={props.refresh}>
              Làm mới
            </Button>
          </div>
          <div className="two-columns">
        <Panel title="Tình trạng cổng sạc">
          {points.loading ? (
            <Loading />
          ) : points.error ? (
            <ErrorState error={points.error} retry={points.reload} />
          ) : (
            <div className="point-grid">
              {points.data?.map((point) => (
                <article
                  className={`point-card ${point.status === "Faulty" ? "faulty" : ""}`}
                  key={point.id}
                >
                  <span className="point-icon">
                    <Icon name="bolt" size={25} />
                  </span>
                  <strong>{point.id}</strong>
                  <Status value={point.status} />
                  {!student && (
                    <Button variant="ghost" disabled={busy} onClick={() => setConfirmPoint(point)}>
                      {point.status === "Faulty" ? "Khôi phục cổng" : "Báo cổng hỏng"}
                    </Button>
                  )}
                </article>
              ))}
              {!points.data?.length && <p className="muted">Hub chưa có cổng sạc.</p>}
            </div>
          )}
        </Panel>
        <Panel
          title="Hàng chờ hiện tại"
          description="Ưu tiên khẩn cấp, lịch nhận xe gần, bậc pin và thời gian chờ."
        >
          {queue.loading ? (
            <Loading />
          ) : queue.error ? (
            <ErrorState error={queue.error} retry={queue.reload} />
          ) : queue.data?.length ? (
            <div className="record-list">
              {queue.data.map((row) => (
                <div className="queue-row" key={row.position}>
                  <span className="queue-number">{row.position}</span>
                  <div>
                    <strong>
                      {row.is_mine ? "Lượt của bạn" : (row.request_id ?? "Một lượt đang chờ")}
                    </strong>
                    <p className="small muted">
                      {row.reason} · đã chờ {number(row.waited_minutes, 1)} phút
                    </p>
                  </div>
                  {row.request_id && (
                    <Button variant="ghost" onClick={() => setDetailId(row.request_id)}>
                      Chi tiết
                    </Button>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <Empty
              title="Chưa có lượt đang chờ"
              description="Yêu cầu được cấp cổng tự động khi có tài nguyên phù hợp."
            />
          )}
        </Panel>
      </div>
      <Alternatives hubId={hubId} intent="charging" revision={revision} select={setHubId} />
      {!student && (
        <Panel title="Gửi xe của Hub vào hàng sạc">
          <form
            className="inline-form"
            onSubmit={async (e) => {
              e.preventDefault();
              const result = await run(
                () =>
                  api("/charging/requests", "POST", {
                    vehicle_type: "SHARED",
                    vehicle_id: fleetId,
                    hub_id: hubId,
                  }),
                "Đã gửi yêu cầu sạc xe của Hub.",
              );
              if (result) setFleetId("");
            }}
          >
            <Field label="Xe">
              <select required value={fleetId} onChange={(e) => setFleetId(e.target.value)}>
                <option value="">Chọn xe</option>
                {vehicles.data
                  ?.filter(
                    (v) =>
                      ["Available", "Reserved"].includes(v.status) &&
                      v.battery_percent < 100 &&
                      !active.some((r) => r.vehicle_id === v.id),
                  )
                  .map((v) => (
                    <option key={v.id} value={v.id}>
                      {v.id} · {number(v.battery_percent, 1)}%
                    </option>
                  ))}
              </select>
            </Field>
            <Button disabled={busy || !fleetId} type="submit">
              Gửi yêu cầu
            </Button>
          </form>
        </Panel>
      )}
        </>
      )}
      {tab === "active" && (
      <>
      <Panel
        title={student ? "Lượt sạc của tôi" : "Yêu cầu đang hoạt động"}
        action={<span className="count-pill">{active.length}</span>}
      >
        {requests.loading ? (
          <Loading />
        ) : requests.error ? (
          <ErrorState error={requests.error} retry={requests.reload} />
        ) : active.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Xe / lượt sạc</th>
                  <th>Hub</th>
                  <th>Pin</th>
                  <th>Trạng thái</th>
                  <th>Chờ dự kiến</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {active.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <strong>{r.vehicle_id}</strong>
                      <p className="small muted">
                        {r.context === "PRIVATE"
                          ? "Xe cá nhân"
                          : r.context === "RENTAL"
                            ? "Sạc trong chuyến"
                            : "Xe của Hub"}
                      </p>
                    </td>
                    <td>{hubs.find((h) => h.id === r.hub_id)?.name}</td>
                    <td>
                      <Battery value={r.current_battery_percent} />
                    </td>
                    <td>
                      <Status value={r.status} />
                      {r.is_interrupted && (
                        <p className="small warning-text">Đang khôi phục sau sự cố</p>
                      )}
                    </td>
                    <td>
                      {r.status === "QUEUED"
                        ? r.estimated_wait_minutes === null
                          ? "Chưa xác định"
                          : `${number(r.estimated_wait_minutes, 1)} phút`
                        : r.status === "SCHEDULED"
                          ? formatTime(r.start_time)
                          : "Đã cấp cổng"}
                    </td>
                    <td>
                      <div className="actions">
                        {r.status === "ACTIVE" && (
                          <Button
                            variant="secondary"
                            disabled={busy}
                            onClick={() => mutateRequest(r, "stop")}
                          >
                            Dừng sạc
                          </Button>
                        )}
                        {["QUEUED", "SCHEDULED"].includes(r.status) && (
                          <Button
                            variant="ghost"
                            disabled={busy}
                            onClick={() => mutateRequest(r, "cancel")}
                          >
                            Hủy
                          </Button>
                        )}
                        <Button
                          variant="secondary"
                          onClick={() => {
                            setDetailId(r.id);
                            setPin(r.current_battery_percent);
                          }}
                        >
                          Chi tiết
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty
            title="Chưa có lượt sạc đang hoạt động"
            description={
              student
                ? "Bạn có thể đặt lịch cho xe cá nhân hoặc sạc trong một chuyến đang đi."
                : "Chọn xe của Hub để tạo một yêu cầu sạc."
            }
          />
        )}
      </Panel>
      {student && (
        <Panel title="Chỗ đỗ xe cá nhân">
          {parking.loading ? (
            <Loading />
          ) : parking.error ? (
            <ErrorState error={parking.error} retry={parking.reload} />
          ) : parking.data?.length ? (
            <div className="record-list">
              {[...parking.data]
                .sort((a, b) => b.start_time.localeCompare(a.start_time))
                .map((p) => {
                  const request = requests.data?.find(
                    (r) =>
                      r.parking_reservation_id === p.id &&
                      ["SCHEDULED", "ACTIVE", "QUEUED"].includes(r.status),
                  );
                  return (
                    <div className="parking-record" key={p.id}>
                      <div className="record-row">
                        <div>
                          <strong>
                            {privateVehicles.data?.find((v) => v.id === p.private_vehicle_id)
                              ?.plate_or_label ?? p.private_vehicle_id}
                          </strong>
                          <p className="small muted">
                            {hubs.find((h) => h.id === p.hub_id)?.name} · {p.parking_space_id}
                          </p>
                          <p className="small muted">
                            {formatTime(p.start_time)} → {formatTime(p.end_time)}
                          </p>
                        </div>
                        <Status value={p.status} />
                      </div>
                      <div className="actions">
                        {p.status === "RESERVED" && (
                          <>
                            <Button
                              disabled={
                                busy || new Date(clock.current_time) < new Date(p.start_time)
                              }
                              onClick={() =>
                                request?.status === "SCHEDULED"
                                  ? (setDetailId(request.id),
                                    setPin(request.current_battery_percent))
                                  : run(
                                      () => api(`/reservations/parking/${p.id}/check-in`, "POST"),
                                      "Đã nhận chỗ đỗ.",
                                    )
                              }
                            >
                              Check-in{request ? " & sạc" : ""}
                            </Button>
                            <Button
                              variant="ghost"
                              disabled={busy}
                              onClick={() =>
                                run(
                                  () =>
                                    api(
                                      request?.status === "SCHEDULED"
                                        ? `/charging/requests/${request.id}/cancel`
                                        : `/reservations/parking/${p.id}/cancel`,
                                      "POST",
                                    ),
                                  "Đã hủy lịch đỗ và lượt sạc liên kết nếu có.",
                                )
                              }
                            >
                              Hủy lịch
                            </Button>
                          </>
                        )}
                        {p.status === "CHECKED_IN" && (
                          <>
                            <Button
                              variant="secondary"
                              disabled={busy}
                              onClick={() =>
                                run(
                                  () => api(`/reservations/parking/${p.id}/check-out`, "POST"),
                                  "Đã rời bãi, giải phóng chỗ đỗ và cổng sạc.",
                                )
                              }
                            >
                              Check-out / rời bãi
                            </Button>
                            {!request && (
                              <Button
                                disabled={
                                  busy ||
                                  (privateVehicles.data?.find((v) => v.id === p.private_vehicle_id)
                                    ?.battery_percent ?? 0) >= 100
                                }
                                onClick={() =>
                                  run(
                                    () =>
                                      api("/charging/requests", "POST", {
                                        vehicle_type: "PRIVATE",
                                        vehicle_id: p.private_vehicle_id,
                                        hub_id: p.hub_id,
                                        parking_reservation_id: p.id,
                                      }),
                                    "Đã gửi lượt sạc từ chỗ đỗ hiện tại.",
                                  )
                                }
                              >
                                Yêu cầu sạc ngay
                              </Button>
                            )}
                          </>
                        )}
                      </div>
                      {p.status === "CHECKED_IN" && (
                        <p className="small muted">
                          Khi sạc xong, chỗ đỗ được giữ đến lúc check-out.
                        </p>
                      )}
                    </div>
                  );
                })}
            </div>
          ) : (
            <p className="muted">Chưa đặt chỗ đỗ cho xe cá nhân.</p>
          )}
        </Panel>
      )}
      </>
      )}
      {tab === "history" && (
      <Panel title="Lịch sử sạc">
        {historical.length ? (
          <div className="record-list">
            {historical.map((r) => (
              <button
                className="record-row record-button"
                key={r.id}
                onClick={() => setDetailId(r.id)}
              >
                <span>
                  <strong>{r.vehicle_id}</strong>
                  <span className="small muted">
                    {" "}
                    · {hubs.find((h) => h.id === r.hub_id)?.name}
                  </span>
                </span>
                <span className="inline">
                  <Battery value={r.current_battery_percent} />
                  <Status value={r.status} />
                  <Icon name="arrow" size={16} />
                </span>
              </button>
            ))}
          </div>
        ) : (
          <Empty title="Chưa có lịch sử sạc" description="Các lượt sạc đã hoàn tất hoặc đã hủy sẽ hiển thị tại đây." />
        )}
      </Panel>
      )}
      {bookingOpen && (
        <Modal title="Đặt chỗ cho xe cá nhân" close={() => setBookingOpen(false)}>
          <form
            className="stack"
            onSubmit={(e) => {
              e.preventDefault();
              submitBooking();
            }}
          >
            {!privateVehicles.data?.length ? (
              <Notice>
                Thêm xe cá nhân trước khi đặt lịch.{" "}
                <Button
                  variant="secondary"
                  type="button"
                  onClick={() => {
                    setBookingOpen(false);
                    setPrivateOpen(true);
                  }}
                >
                  Thêm xe
                </Button>
              </Notice>
            ) : (
              <>
                <Field label="Xe của bạn">
                  <select
                    value={selectedPrivate}
                    onChange={(e) => {
                      setPrivateId(e.target.value);
                      setPin(
                        privateVehicles.data?.find((v) => v.id === e.target.value)
                          ?.battery_percent ?? 40,
                      );
                    }}
                  >
                    {privateVehicles.data.map((v) => (
                      <option value={v.id} key={v.id}>
                        {v.plate_or_label} · {number(v.battery_percent, 1)}%
                      </option>
                    ))}
                  </select>
                </Field>
                <Field label="Hub">
                  <select value={hubId} onChange={(e) => setHubId(e.target.value)}>
                    {hubs
                      .filter((h) => h.active)
                      .map((h) => (
                        <option value={h.id} key={h.id}>
                          {h.name}
                        </option>
                      ))}
                  </select>
                </Field>
                <div className="pill-row" style={{ marginTop: 0 }}>
                  <span className="small muted" style={{ fontWeight: 600 }}>
                    Thời lượng:
                  </span>
                  {[
                    { label: "30 phút", min: 30 },
                    { label: "1 giờ", min: 60 },
                    { label: "2 giờ", min: 120 },
                  ].map((p) => (
                    <button
                      key={p.min}
                      type="button"
                      className={`pill ${durationMin === p.min ? "active" : ""}`}
                      onClick={() => {
                        const base = new Date(start || clock.current_time).getTime();
                        setEnd(localInput(new Date(base + p.min * 60000)));
                        setDurationMin(p.min);
                      }}
                    >
                      {p.label}
                    </button>
                  ))}
                </div>
                <div className="form-grid">
                  <Field label="Giờ đến">
                    <input
                      type="datetime-local"
                      required
                      value={start}
                      onChange={(e) => {
                        setStart(e.target.value);
                        setDurationMin(null);
                      }}
                    />
                  </Field>
                  <Field label="Giờ rời dự kiến">
                    <input
                      type="datetime-local"
                      required
                      value={end}
                      onChange={(e) => {
                        setEnd(e.target.value);
                        setDurationMin(null);
                      }}
                    />
                  </Field>
                </div>
                <label className="checkbox">
                  <input
                    type="checkbox"
                    checked={pair}
                    onChange={(e) => setPair(e.target.checked)}
                  />
                  Đặt kèm cổng sạc trong cùng khoảng giờ
                </label>
                {pair && (
                  <Field label="Pin dự kiến khi đến (%)">
                    <input
                      required
                      type="number"
                      min="0"
                      max="99.9"
                      step="0.1"
                      value={pin}
                      onChange={(e) => setPin(Number(e.target.value))}
                    />
                  </Field>
                )}
                {available.loading ? (
                  <Loading />
                ) : available.error ? (
                  <ErrorState error={available.error} />
                ) : (
                  available.data && (
                    <Notice
                      tone={
                        (!pair || available.data.pair_available) &&
                        available.data.parking_space_ids.length > 0
                          ? "success"
                          : "warning"
                      }
                    >
                      {available.data.parking_space_ids.length} chỗ đỗ,{" "}
                      {available.data.points.length} cổng phù hợp khoảng giờ đã chọn.
                    </Notice>
                  )
                )}
                <p className="small muted">
                  Hệ thống giữ cả chỗ đỗ và cổng trong một giao dịch. Đến trước hạn 15 phút sau giờ
                  bắt đầu để check-in.
                </p>
                <div className="modal-actions">
                  <Button
                    disabled={
                      busy ||
                      !selectedPrivate ||
                      available.loading ||
                      !available.data ||
                      !available.data.parking_space_ids.length ||
                      (pair && !available.data.pair_available)
                    }
                    type="submit"
                  >
                    Xác nhận đặt lịch
                  </Button>
                </div>
              </>
            )}
          </form>
        </Modal>
      )}
      {privateOpen && (
        <Modal title="Thêm xe cá nhân" close={() => setPrivateOpen(false)}>
          <form
            className="stack"
            onSubmit={async (e) => {
              e.preventDefault();
              const result = await run(
                () =>
                  api<PrivateVehicle>("/charging/private-vehicles", "POST", {
                    plate_or_label: plate,
                    battery_percent: pin,
                  }),
                "Đã thêm xe cá nhân.",
              );
              if (result) {
                setPrivateId(result.id);
                setPrivateOpen(false);
                setPlate("");
              }
            }}
          >
            <Field label="Biển số hoặc tên nhận dạng">
              <input
                required
                maxLength={80}
                value={plate}
                onChange={(e) => setPlate(e.target.value)}
                placeholder="Ví dụ: Xe đạp xanh của tôi"
              />
            </Field>
            <Field label="Mức pin hiện tại (%)">
              <input
                type="number"
                min="0"
                max="100"
                required
                value={pin}
                onChange={(e) => setPin(Number(e.target.value))}
              />
            </Field>
            <div className="modal-actions">
              <Button disabled={busy} type="submit">
                Lưu xe cá nhân
              </Button>
            </div>
          </form>
        </Modal>
      )}
      {detailId && (
        <Modal title="Chi tiết lượt sạc" close={() => setDetailId(null)}>
          {detail.loading ? (
            <Loading />
          ) : detail.error ? (
            <ErrorState error={detail.error} retry={detail.reload} />
          ) : (
            detail.data && (
              <div className="stack">
                <div className="record-row">
                  <strong>{detail.data.request.vehicle_id}</strong>
                  <Status value={detail.data.request.status} />
                </div>
                <Battery value={detail.data.request.current_battery_percent} />
                <dl className="detail-list">
                  <dt>Hub</dt>
                  <dd>{hubs.find((h) => h.id === detail.data?.request.hub_id)?.name}</dd>
                  <dt>Cổng sạc</dt>
                  <dd>{detail.data.request.charging_point_id ?? "Chờ cấp cổng"}</dd>
                  <dt>Thứ tự chờ</dt>
                  <dd>{detail.data.request.queue_position ?? "—"}</dd>
                  {detail.data.request.priority && (
                    <>
                      <dt>Lý do ưu tiên</dt>
                      <dd>{detail.data.request.priority.reason}</dd>
                    </>
                  )}
                  {detail.data.session && (
                    <>
                      <dt>Thời gian bắt đầu</dt>
                      <dd>{formatTime(detail.data.session.started_at)}</dd>
                      <dt>Kết thúc dự kiến</dt>
                      <dd>{formatTime(detail.data.session.estimated_end_time)}</dd>
                    </>
                  )}
                </dl>
                {detail.data.request.message && (
                  <Notice tone="warning">{detail.data.request.message}</Notice>
                )}
                {detail.data.request.status === "SCHEDULED" && (
                  <>
                    <Field label="Pin thực tế khi đến (%)">
                      <input
                        type="number"
                        min="0"
                        max="99.9"
                        step="0.1"
                        value={pin}
                        onChange={(e) => setPin(Number(e.target.value))}
                      />
                    </Field>
                    <Button
                      disabled={
                        busy ||
                        (!!detail.data.request.start_time &&
                          new Date(clock.current_time) < new Date(detail.data.request.start_time))
                      }
                      onClick={() => mutateRequest(detail.data!.request, "check-in")}
                    >
                      Check-in & bắt đầu sạc
                    </Button>
                  </>
                )}
                <div className="actions">
                  {["QUEUED", "SCHEDULED"].includes(detail.data.request.status) && (
                    <Button
                      variant="secondary"
                      disabled={busy}
                      onClick={() => mutateRequest(detail.data!.request, "cancel")}
                    >
                      Hủy lượt sạc
                    </Button>
                  )}
                  {detail.data.request.status === "ACTIVE" && (
                    <Button
                      variant="secondary"
                      disabled={busy}
                      onClick={() => mutateRequest(detail.data!.request, "stop")}
                    >
                      Dừng sạc
                    </Button>
                  )}
                  {!student && detail.data.request.status === "QUEUED" && (
                    <Button
                      disabled={busy}
                      onClick={() =>
                        run(
                          () =>
                            api(`/charging/requests/${detailId}/priority`, "PATCH", {
                              operator_override: !detail.data!.request.operator_override,
                            }),
                          "Đã cập nhật ưu tiên.",
                        )
                      }
                    >
                      {detail.data.request.operator_override
                        ? "Bỏ ưu tiên thủ công"
                        : "Ưu tiên khẩn cấp"}
                    </Button>
                  )}
                </div>
              </div>
            )
          )}
        </Modal>
      )}
      {confirmPoint && (
        <Modal
          title={
            confirmPoint.status === "Faulty" ? "Khôi phục cổng sạc?" : "Đánh dấu cổng sạc hỏng?"
          }
          close={() => setConfirmPoint(null)}
        >
          <p>
            {confirmPoint.status === "Faulty"
              ? "Cổng sẽ tiếp nhận lại hàng chờ và lịch phù hợp."
              : "Phiên đang chạy sẽ dừng, giữ mức pin hiện tại và được xếp hàng khôi phục. Các lịch liên quan được kiểm tra lại."}
          </p>
          <div className="modal-actions">
            <Button variant="secondary" onClick={() => setConfirmPoint(null)}>
              Quay lại
            </Button>
            <Button
              disabled={busy}
              onClick={async () => {
                const result = await run(
                  () =>
                    api(`/charging/points/${confirmPoint.id}/status`, "PATCH", {
                      status: confirmPoint.status === "Faulty" ? "Available" : "Faulty",
                    }),
                  "Đã cập nhật cổng sạc.",
                );
                if (result) setConfirmPoint(null);
              }}
            >
              Xác nhận
            </Button>
          </div>
        </Modal>
      )}
    </>
  );
}
