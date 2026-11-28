/** P1/P4: one consistent network read and guarded resource maintenance. */
import { useState } from "react";
import { api, formatTime, number, query } from "../shared/api";
import type { JsonRecord, Vehicle, Space } from "../shared/api";
import type { PageProps } from "../shared/view";
import { useResource } from "../shared/hooks";
import {
  Battery,
  Button,
  Empty,
  ErrorState,
  Field,
  Icon,
  JsonDetails,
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

export default function Operations(props: PageProps) {
  const { hubs, revision, busy, run } = props;
  const [hubId, setHubId] = useState(hubs[0]?.id ?? "");
  const [maintenance, setMaintenance] = useState<{
    kind: "vehicles" | "parking-spaces";
    entity: Vehicle | Space;
    status: string;
  } | null>(null);
  const [reason, setReason] = useState("");
  const overview = useResource<JsonRecord>("/operations/network/overview", revision);
  const detail = useResource<{ vehicles: Vehicle[]; parking_spaces: Space[] }>(
    `/operations/hubs/${hubId}/status`,
    revision,
  );
  if (overview.loading) return <Loading />;
  if (overview.error) return <ErrorState error={overview.error} retry={overview.reload} />;
  const totals = overview.data?.totals ?? {};
  return (
    <>
      <PageTitle
        eyebrow="TRUNG TÂM ĐIỀU HÀNH"
        title="Toàn cảnh mạng lưới"
        description={`Dữ liệu tại ${formatTime(overview.data?.as_of)}. Theo dõi xe, sức chứa và hoạt động sạc trong cùng một mạng lưới.`}
      >
        <Button variant="secondary" onClick={props.refresh}>
          Làm mới
        </Button>
        <Button onClick={() => props.go("incidents")}>
          <Icon name="alert" />
          Xử lý sự cố
        </Button>
      </PageTitle>
      <div className="kpi-grid">
        <Kpi title="Hub đang mở" value={totals.active_hubs} icon="pin" />
        <Kpi
          title="Xe có thể thuê"
          value={totals.rentable_vehicles}
          detail={`Trong ${totals.shared_vehicles} xe chung`}
          icon="bike"
        />
        <Kpi title="Lượt đang chờ sạc" value={totals.queued_charging_requests} icon="bolt" />
        <Kpi title="Sự cố chưa đóng" value={totals.open_incidents} icon="alert" />
      </div>
      <Panel
        title="Mạng lưới trong khuôn viên"
        action={
          <span className="badge good">
            <i />
            Đọc cùng một thời điểm
          </span>
        }
      >
        <CampusMap hubs={hubs} selected={hubId} select={setHubId} />
      </Panel>
      <Panel title="Sức khỏe từng Hub">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Hub</th>
                <th>Xe thuê được</th>
                <th>Chỗ nhận xe</th>
                <th>Mức sử dụng</th>
                <th>Sạc</th>
                <th>Cảnh báo</th>
              </tr>
            </thead>
            <tbody>
              {overview.data?.hubs.map((h: JsonRecord) => (
                <tr key={h.hub_id} className={h.hub_id === hubId ? "selected-row" : ""}>
                  <td>
                    <button className="text-button" onClick={() => setHubId(h.hub_id)}>
                      {h.name}
                    </button>
                    <p className="small muted">{h.active ? "Đang mở" : "Tạm ngưng"}</p>
                  </td>
                  <td>
                    <strong>{h.vehicles.rentable}</strong> / {h.vehicles.total}
                  </td>
                  <td>{h.capacity.spaces_available_for_return}</td>
                  <td>
                    <div className="mini-progress">
                      <i style={{ width: `${h.capacity.effective_utilization_percent ?? 0}%` }} />
                    </div>
                    {number(h.capacity.effective_utilization_percent, 1)}%
                  </td>
                  <td>
                    {h.charging.in_use_points}/{h.charging.total_points} cổng đang dùng
                    <p className="small muted">
                      {h.charging.queued_charging_requests} chờ · {h.charging.faulty_points} lỗi
                    </p>
                  </td>
                  <td>
                    {h.open_incident_count ? (
                      <span className="badge warm">{h.open_incident_count} sự cố</span>
                    ) : (
                      <span className="muted">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <Panel
        title={`Tài nguyên · ${hubs.find((h) => h.id === hubId)?.name}`}
        action={
          <Button variant="ghost" onClick={() => props.go("charging")}>
            Điều phối sạc
            <Icon name="arrow" size={16} />
          </Button>
        }
      >
        {detail.loading ? (
          <Loading />
        ) : detail.error ? (
          <ErrorState error={detail.error} retry={detail.reload} />
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Xe</th>
                    <th>Loại</th>
                    <th>Pin</th>
                    <th>Trạng thái</th>
                    <th>Chỗ đỗ</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {detail.data?.vehicles.map((v) => (
                    <tr key={v.id}>
                      <td>
                        <strong>{v.id}</strong>
                      </td>
                      <td>{label(v.type)}</td>
                      <td>
                        <Battery value={v.battery_percent} />
                      </td>
                      <td>
                        <Status value={v.status} />
                      </td>
                      <td>{v.parking_space_id ?? "—"}</td>
                      <td>
                        {["Available", "Maintenance"].includes(v.status) && (
                          <Button
                            variant="secondary"
                            disabled={busy}
                            onClick={() => {
                              setMaintenance({
                                kind: "vehicles",
                                entity: v,
                                status: v.status === "Maintenance" ? "Available" : "Maintenance",
                              });
                              setReason("");
                            }}
                          >
                            {v.status === "Maintenance" ? "Hoàn tất bảo trì" : "Bảo trì"}
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <h3 className="section-heading">Các chỗ đỗ</h3>
            <div className="space-grid">
              {detail.data?.parking_spaces.map((s) => (
                <div className={`space-card ${s.status.toLowerCase()}`} key={s.id}>
                  <strong>{s.id}</strong>
                  <Status value={s.status} />
                  <span className="small muted">{s.vehicle_id ?? "Chưa có xe"}</span>
                  {["Available", "Unavailable"].includes(s.status) && (
                    <Button
                      variant="ghost"
                      disabled={busy}
                      onClick={() => {
                        setMaintenance({
                          kind: "parking-spaces",
                          entity: s,
                          status: s.status === "Unavailable" ? "Available" : "Unavailable",
                        });
                        setReason("");
                      }}
                    >
                      {s.status === "Unavailable" ? "Mở lại" : "Tạm ngưng"}
                    </Button>
                  )}
                </div>
              ))}
            </div>
          </>
        )}
      </Panel>
      {maintenance && (
        <Modal title={`Cập nhật ${maintenance.entity.id}`} close={() => setMaintenance(null)}>
          <form
            className="stack"
            onSubmit={async (e) => {
              e.preventDefault();
              const result = await run(
                () =>
                  api(
                    `/mobility/${maintenance.kind}/${maintenance.entity.id}/maintenance`,
                    "PATCH",
                    { status: maintenance.status, reason },
                  ),
                "Đã cập nhật tài nguyên.",
              );
              if (result) setMaintenance(null);
            }}
          >
            <Notice>
              Trạng thái mới: {label(maintenance.status)}. Hệ thống kiểm tra các lịch và quyền giữ
              trước khi cập nhật.
            </Notice>
            <Field label="Lý do">
              <textarea
                required
                maxLength={500}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
            </Field>
            <div className="modal-actions">
              <Button disabled={busy} type="submit">
                Lưu thay đổi
              </Button>
            </div>
          </form>
        </Modal>
      )}
    </>
  );
}

export function AuditPage(props: PageProps) {
  const [kind, setKind] = useState("");
  const [entityId, setEntityId] = useState("");
  const state = useResource<JsonRecord[]>(
    `/operations/audit-logs${query({ entity_type: kind, entity_id: entityId })}`,
    props.revision,
  );
  return (
    <>
      <PageTitle
        eyebrow="TRUY VẾT NGHIỆP VỤ"
        title="Nhật ký thay đổi"
        description="300 sự kiện gần nhất theo bộ lọc. Nhật ký được ghi cùng giao dịch thay đổi dữ liệu."
      />
      <Panel>
        <div className="form-grid">
          <Field label="Loại đối tượng">
            <select value={kind} onChange={(e) => setKind(e.target.value)}>
              <option value="">Tất cả</option>
              {[
                "User",
                "Booking",
                "Rental",
                "ParkingBooking",
                "ChargeRequest",
                "ChargeSession",
                "Incident",
                "Plan",
                "TransferItem",
                "Clock",
                "SimulationRun",
              ].map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          </Field>
          <Field label="Mã đối tượng">
            <input
              value={entityId}
              onChange={(e) => setEntityId(e.target.value)}
              placeholder="Lọc theo mã đầy đủ"
            />
          </Field>
        </div>
      </Panel>
      <Panel title="Các sự kiện">
        {state.loading ? (
          <Loading />
        ) : state.error ? (
          <ErrorState error={state.error} retry={state.reload} />
        ) : state.data?.length ? (
          <div className="audit-list">
            {state.data.map((row) => (
              <article key={row.id}>
                <div className="record-row">
                  <div>
                    <strong>{row.action}</strong>
                    <p className="small muted">
                      {formatTime(row.at)} · {row.actor_id}
                    </p>
                  </div>
                  <span className="small mono">
                    {row.entity_type} / {row.entity_id}
                  </span>
                </div>
                <JsonDetails
                  value={{ before: row.old_value, after: row.new_value }}
                  title="Xem trước / sau"
                />
              </article>
            ))}
          </div>
        ) : (
          <Empty title="Không có sự kiện phù hợp" />
        )}
      </Panel>
    </>
  );
}
