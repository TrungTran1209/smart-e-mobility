/** Network overview, analytics bar chart, CSV export and resource filter. */
import { useMemo, useState } from "react";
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

const VEHICLE_STATUSES = ["ALL", "Available", "Reserved", "In Use", "Charging", "Maintenance"];

export default function Operations(props: PageProps) {
  const { hubs, revision, busy, run } = props;
  const [hubId, setHubId] = useState(hubs[0]?.id ?? "");
  const [vehicleSearch, setVehicleSearch] = useState("");
  const [vehicleStatus, setVehicleStatus] = useState("ALL");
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

  const filteredVehicles = useMemo(() => {
    const rows = detail.data?.vehicles ?? [];
    return rows.filter((v) => {
      const matchStatus = vehicleStatus === "ALL" || v.status === vehicleStatus;
      const matchQuery =
        !vehicleSearch.trim() ||
        v.id.toLowerCase().includes(vehicleSearch.trim().toLowerCase()) ||
        (v.parking_space_id ?? "").toLowerCase().includes(vehicleSearch.trim().toLowerCase());
      return matchStatus && matchQuery;
    });
  }, [detail.data?.vehicles, vehicleSearch, vehicleStatus]);

  const exportCsv = () => {
    const rows: JsonRecord[] = overview.data?.hubs ?? [];
    if (!rows.length) return;
    const header = [
      "Hub ID",
      "Tên Hub",
      "Trạng thái",
      "Xe thuê được",
      "Tổng xe",
      "Chỗ trả xe",
      "Mức sử dụng (%)",
      "Cổng sạc đang dùng",
      "Cổng lỗi",
      "Sự cố mở",
    ];
    const lines = [
      header.join(","),
      ...rows.map((h) =>
        [
          h.hub_id,
          `"${String(h.name).replace(/"/g, '""')}"`,
          h.active ? "Active" : "Inactive",
          h.vehicles.rentable,
          h.vehicles.total,
          h.capacity.spaces_available_for_return,
          number(h.capacity.effective_utilization_percent, 1),
          h.charging.in_use_points,
          h.charging.faulty_points,
          h.open_incident_count,
        ].join(","),
      ),
    ];
    const blob = new Blob(["\uFEFF" + lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `campus-hub-health-${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  if (overview.loading) return <Loading />;
  if (overview.error) return <ErrorState error={overview.error} retry={overview.reload} />;

  const totals = overview.data?.totals ?? {};
  const overviewHubs: JsonRecord[] = overview.data?.hubs ?? [];

  return (
    <>
      <PageTitle
        title="Toàn cảnh mạng lưới"
        description={`Cập nhật lúc ${formatTime(overview.data?.as_of)}. Nhấn vào từng Hub để kiểm tra xe và chỗ đỗ.`}
      >
        <Button variant="secondary" onClick={exportCsv}>
          <Icon name="download" size={16} />
          Xuất CSV
        </Button>
        <Button onClick={() => props.go("incidents")}>
          <Icon name="alert" size={16} />
          Xử lý sự cố
        </Button>
      </PageTitle>

      <div className="kpi-grid">
        <Kpi title="Hub đang mở" value={totals.active_hubs} icon="pin" />
        <Kpi
          title="Xe sẵn sàng thuê"
          value={totals.rentable_vehicles}
          detail={`Trên tổng ${totals.shared_vehicles} xe chung`}
          icon="bike"
        />
        <Kpi title="Đang chờ sạc" value={totals.queued_charging_requests} icon="bolt" />
        <Kpi title="Sự cố đang mở" value={totals.open_incidents} icon="alert" />
      </div>

      <Panel title="So sánh mức sử dụng các Hub" description="Nhấn vào một dòng để xem chi tiết tài nguyên bên dưới.">
        <div className="util-chart">
          {overviewHubs.map((h) => {
            const pct = Math.min(100, Math.max(0, h.capacity.effective_utilization_percent ?? 0));
            const color = pct >= 85 ? "var(--red)" : pct >= 70 ? "var(--amber)" : "var(--green)";
            return (
              <div
                key={h.hub_id}
                className={`util-bar-row ${h.hub_id === hubId ? "selected" : ""}`}
                onClick={() => setHubId(h.hub_id)}
              >
                <span className="util-bar-label">{h.name}</span>
                <div className="util-bar-track">
                  <div
                    className="util-bar-fill"
                    style={{ width: `${pct}%`, background: color }}
                  />
                </div>
                <span className="util-bar-stat">
                  {number(pct, 0)}% · {h.vehicles.rentable} xe
                </span>
              </div>
            );
          })}
        </div>
      </Panel>

      <Panel title="Sơ đồ mạng lưới">
        <CampusMap hubs={hubs} selected={hubId} select={setHubId} />
      </Panel>

      <Panel title="Chi tiết vận hành từng Hub">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Hub</th>
                <th>Xe thuê được</th>
                <th>Chỗ trả xe</th>
                <th>Mức sử dụng</th>
                <th>Cổng sạc</th>
                <th>Sự cố</th>
              </tr>
            </thead>
            <tbody>
              {overviewHubs.map((h) => (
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
                    {h.charging.in_use_points}/{h.charging.total_points} đang dùng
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
        title={`Tài nguyên tại ${hubs.find((h) => h.id === hubId)?.name ?? hubId}`}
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
            <div className="filter-toolbar">
              <div className="search-input">
                <Icon name="search" size={16} />
                <input
                  placeholder="Tìm mã xe hoặc chỗ đỗ…"
                  value={vehicleSearch}
                  onChange={(e) => setVehicleSearch(e.target.value)}
                />
              </div>
              <div className="inline wrap">
                {VEHICLE_STATUSES.map((st) => (
                  <button
                    key={st}
                    type="button"
                    className={`pill ${vehicleStatus === st ? "active" : ""}`}
                    onClick={() => setVehicleStatus(st)}
                  >
                    {st === "ALL" ? "Tất cả" : label(st)}
                  </button>
                ))}
              </div>
            </div>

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
                  {filteredVehicles.map((v) => (
                    <tr key={v.id}>
                      <td>
                        <strong className="mono">{v.id}</strong>
                      </td>
                      <td>{label(v.type)}</td>
                      <td>
                        <Battery value={v.battery_percent} />
                      </td>
                      <td>
                        <Status value={v.status} />
                      </td>
                      <td className="mono">{v.parking_space_id ?? "—"}</td>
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
                  {!filteredVehicles.length && (
                    <tr>
                      <td colSpan={6} className="center muted">
                        Không có xe phù hợp bộ lọc hiện tại.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <h3 className="section-heading">Các chỗ đỗ</h3>
            <div className="space-grid">
              {detail.data?.parking_spaces.map((s) => (
                <div className={`space-card ${s.status.toLowerCase()}`} key={s.id}>
                  <strong className="mono">{s.id}</strong>
                  <Status value={s.status} />
                  <span className="small muted">{s.vehicle_id ?? "Trống"}</span>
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
        title="Nhật ký thay đổi"
        description="300 sự kiện gần nhất theo bộ lọc."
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
