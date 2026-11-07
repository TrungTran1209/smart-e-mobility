import { useCallback, useEffect, useState } from "react";
import {
  HubOperationalDetailResponse,
  NetworkOverviewResponse,
  operationsApi,
} from "../src/api";
import {
  formatDateTime,
  SeverityBadge,
  SourceFreshnessBar,
  StatusBadge,
} from "../shared/P4Primitives";
import {
  IconAlertTriangle,
  IconRedistribute,
  IconX,
  IconSearch,
  IconWrench,
  IconMapPin,
} from "../shared/Icons";

type Props = {
  onOpenIncident: (incidentId?: string) => void;
  onOpenRedistribution: () => void;
  onOpenP1Maintenance: (hubId: string) => void;
};

export function NetworkDashboard({
  onOpenIncident,
  onOpenRedistribution,
  onOpenP1Maintenance,
}: Props) {
  const [data, setData] = useState<NetworkOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [hubFilter, setHubFilter] = useState("ALL");
  const [zoneFilter, setZoneFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [severityFilter, setSeverityFilter] = useState("ALL");

  const [detailHubId, setDetailHubId] = useState<string | null>(null);
  const [hubDetail, setHubDetail] = useState<HubOperationalDetailResponse | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await operationsApi.networkOverview({
        hub_id: hubFilter !== "ALL" ? hubFilter : undefined,
        zone: zoneFilter !== "ALL" ? zoneFilter : undefined,
        status: statusFilter !== "ALL" ? statusFilter : undefined,
        severity: severityFilter !== "ALL" ? severityFilter : undefined,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tải Network Operations Overview.");
    } finally {
      setLoading(false);
    }
  }, [hubFilter, zoneFilter, statusFilter, severityFilter]);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  const openHubDetail = async (hubId: string) => {
    setDetailHubId(hubId);
    setDetailLoading(true);
    setDetailError("");
    try {
      const res = await operationsApi.hubStatus(hubId);
      setHubDetail(res);
    } catch (err) {
      setDetailError(err instanceof Error ? err.message : "Không thể tải chi tiết Hub.");
    } finally {
      setDetailLoading(false);
    }
  };

  const sum = data?.summary;
  const p1Available = sum && sum.total_hubs !== null;
  const charging = sum?.charging ?? null;
  const demand = sum?.demand ?? null;

  return (
    <div className="p4-stack">
      <div className="operator-title-row">
        <div>
          <div className="eyebrow">
            <span className="eyebrow-line" /> CONTROL CENTER / P4 NETWORK OPERATIONS (UC-P4-01)
          </div>
          <h1>
            Giám sát <em>toàn mạng lưới.</em>
          </h1>
          <p>
            Tổng hợp telemetry thời gian thực từ P1 Mobility, P2 Demand, P3 Charging và P4 Incident
            Center với cảnh báo độ tươi dữ liệu.
          </p>
        </div>
        <div className="p4-header-actions">
          <button className="outline-button" onClick={() => onOpenIncident()}>
            <IconAlertTriangle size={15} /> Sự cố ({sum?.open_incidents ?? "—"})
          </button>
          <button className="p4-primary-btn" onClick={onOpenRedistribution}>
            <IconRedistribute size={15} /> Đề xuất điều phối xe
          </button>
        </div>
      </div>

      <SourceFreshnessBar
        freshness={data?.source_freshness ?? null}
        generatedAt={data?.generated_at}
        onRefresh={() => void loadOverview()}
        loading={loading}
      />

      {data && (data.data_quality_warnings?.length ?? 0) > 0 && (
        <div className="p4-banner warn">
          <strong>Cảnh báo nguồn dữ liệu / Data Quality:</strong>
          <ul>
            {(data.data_quality_warnings ?? []).map((w, idx) => (
              <li key={idx}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      {error && (
        <div className="notice error" style={{ margin: 0 }}>
          <span>!</span>
          <div>
            <strong>Lỗi kết nối Network Overview</strong>
            <small>{error}</small>
          </div>
          <button onClick={() => void loadOverview()}>Thử lại</button>
        </div>
      )}

      {/* Filter Bar */}
      <div className="content-panel p4-filter-bar">
        <div className="p4-filter-group">
          <label>ZONE</label>
          <select value={zoneFilter} onChange={(e) => setZoneFilter(e.target.value)}>
            <option value="ALL">Tất cả Zone</option>
            {(data?.available_zones ?? ["CAMPUS_WEST", "CAMPUS_CENTRAL", "CAMPUS_EAST", "MAINTENANCE"]).map(
              (z) => (
                <option key={z} value={z}>
                  {z}
                </option>
              ),
            )}
          </select>
        </div>
        <div className="p4-filter-group">
          <label>HUB</label>
          <select value={hubFilter} onChange={(e) => setHubFilter(e.target.value)}>
            <option value="ALL">Tất cả Hub</option>
            <option value="HUB_METRO">HUB_METRO</option>
            <option value="HUB_LIBRARY">HUB_LIBRARY</option>
            <option value="HUB_DORM_A">HUB_DORM_A</option>
            <option value="HUB_CAMPUS_EAST">HUB_CAMPUS_EAST</option>
            <option value="HUB_SERVICE">HUB_SERVICE</option>
          </select>
        </div>
        <div className="p4-filter-group">
          <label>TRẠNG THÁI HUB</label>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="ALL">Tất cả trạng thái</option>
            <option value="CRITICAL">CRITICAL (≥95%)</option>
            <option value="WARNING">WARNING (≥80%)</option>
            <option value="NORMAL">NORMAL</option>
            <option value="INACTIVE">INACTIVE</option>
          </select>
        </div>
        <div className="p4-filter-group">
          <label>MỨC ĐỘ CẢNH BÁO</label>
          <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)}>
            <option value="ALL">Mọi mức độ</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </div>
        {(hubFilter !== "ALL" ||
          zoneFilter !== "ALL" ||
          statusFilter !== "ALL" ||
          severityFilter !== "ALL") && (
          <button
            className="outline-button"
            onClick={() => {
              setHubFilter("ALL");
              setZoneFilter("ALL");
              setStatusFilter("ALL");
              setSeverityFilter("ALL");
            }}
          >
            <IconX size={14} /> Xóa bộ lọc
          </button>
        )}
      </div>

      {/* Row 1: Primary KPI Cards (Strictly never fake 0 when unavailable) */}
      <div className="p4-kpi-grid">
        <div className="summary-card dark-card">
          <span className="summary-label">HUB ACTIVE / INACTIVE</span>
          <div className="summary-value">
            {p1Available ? (
              <>
                {sum.active_hubs}
                <span>
                  {" "}
                  active · {sum.inactive_hubs} inactive (/{sum.total_hubs})
                </span>
              </>
            ) : (
              <span className="p4-unavail-text">Unavailable</span>
            )}
          </div>
          <div className="summary-foot">
            <i className="green-dot" />
            {p1Available
              ? `${sum.capacity_warnings ?? 0} Hub cảnh báo sức chứa (≥80%)`
              : "Nguồn P1 hiện không phản hồi"}
          </div>
          <span className="summary-watermark">⌖</span>
        </div>

        <div className="summary-card">
          <span className="summary-label">ĐỘI XE (THEO TRẠNG THÁI & PIN)</span>
          <div className="summary-value">
            {p1Available ? (
              <>
                {sum.available_vehicles}
                <span> / {sum.total_vehicles} xe sẵn sàng (&gt;25%)</span>
              </>
            ) : (
              <span className="p4-unavail-text">Unavailable</span>
            )}
          </div>
          <div className="summary-foot">
            {p1Available && sum.vehicles_by_status
              ? `Res:${sum.vehicles_by_status["Reserved"] ?? 0} · Use:${sum.vehicles_by_status["In Use"] ?? 0} · Chg:${sum.vehicles_by_status["Charging"] ?? 0} · Mnt:${sum.vehicles_by_status["Maintenance"] ?? 0} · Pin yếu:${sum.low_battery_count ?? 0}`
              : "Không có dữ liệu phương tiện"}
          </div>
          <span className="summary-glyph green">↗</span>
        </div>

        <div className="summary-card">
          <span className="summary-label">HẠ TẦNG CHỖ ĐỖ (P1 PARKING)</span>
          <div className="summary-value">
            {p1Available && sum.parking_spaces ? (
              <>
                {sum.parking_spaces.available_for_return}
                <span> / {sum.parking_spaces.usable} chỗ nhận trả trống</span>
              </>
            ) : (
              <span className="p4-unavail-text">Unavailable</span>
            )}
          </div>
          <div className="summary-foot">
            {p1Available && sum.parking_spaces
              ? `Occupied: ${sum.parking_spaces.occupied} · Reserved: ${sum.parking_spaces.reserved} · Bảo trì: ${sum.parking_spaces.unavailable}`
              : "Không có dữ liệu chỗ đỗ"}
          </div>
          <span className="summary-glyph orange">▤</span>
        </div>

        <div className="summary-card">
          <span className="summary-label">TRẠM SẠC & HÀNG ĐỢI ƯU TIÊN (P3)</span>
          <div className="summary-value">
            {charging ? (
              <>
                {charging.available}
                <span>
                  {" "}
                  trống · {charging.in_use} đang sạc · {charging.faulty} lỗi
                </span>
              </>
            ) : (
              <span className="p4-unavail-text">Unavailable</span>
            )}
          </div>
          <div className="summary-foot">
            {charging
              ? `Sessions: ${charging.active_sessions ?? 0} active · Queue: ${charging.priority_queue?.queued_count ?? 0} xe (chờ tối đa ${charging.priority_queue?.max_estimated_wait_minutes ?? 0}p)`
              : "Nguồn P3 Charging không khả dụng (không hiển thị 0 giả)"}
          </div>
          <span className="summary-glyph green">⚡</span>
        </div>

        <div className="summary-card">
          <span className="summary-label">TÍN HIỆU NHU CẦU 60 PHÚT (P2)</span>
          <div className="summary-value">
            {demand ? (
              <>
                {demand.forecast_demand_60m ?? 0}
                <span> dự báo mượn · {demand.expected_returns_60m ?? 0} trả</span>
              </>
            ) : (
              <span className="p4-unavail-text">Unavailable</span>
            )}
          </div>
          <div className="summary-foot">
            {demand
              ? `Reservations đang giữ: ${demand.active_reservations ?? 0} · Chuyến đang chạy: ${demand.active_trips ?? 0}`
              : "Nguồn P2 Demand không khả dụng"}
          </div>
          <span className="summary-glyph orange">◷</span>
        </div>

        <div className={`summary-card ${(sum?.open_incidents ?? 0) > 0 ? "warning-card" : ""}`}>
          <span className="summary-label">OPEN INCIDENTS & CAPACITY WARNINGS</span>
          <div className="summary-value">
            {sum ? (
              <>
                {sum.open_incidents ?? 0}
                <span> sự cố mở · {sum.capacity_warnings ?? "—"} Hub ≥80%</span>
              </>
            ) : (
              <span className="p4-unavail-text">—</span>
            )}
          </div>
          <div className="summary-foot">
            {sum
              ? `CRIT: ${sum.open_incidents_by_severity?.["CRITICAL"] ?? 0} · HIGH: ${sum.open_incidents_by_severity?.["HIGH"] ?? 0} · MED: ${sum.open_incidents_by_severity?.["MEDIUM"] ?? 0} · LOW: ${sum.open_incidents_by_severity?.["LOW"] ?? 0}`
              : "Đang tải sự cố…"}
          </div>
          <span className="summary-glyph red">!</span>
        </div>
      </div>

      {/* Row 2: Hub Operational Status Table + Priority Alerts */}
      <div className="operator-grid">
        <section className="content-panel p4-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">HUB OPERATIONAL MATRIX</span>
              <h2>Trạng thái vận hành các Hub ({data?.hubs?.length ?? 0})</h2>
            </div>
            <span className="unit-label">NHẤN VÀO HUB ĐỂ XEM CHI TIẾT</span>
          </div>

          {loading && !data ? (
            <div className="loading-state">
              <span className="spinner" /> Đang tải dữ liệu mạng lưới…
            </div>
          ) : !(data?.hubs?.length) ? (
            <div className="empty-state">
              <span>⌖</span>
              <strong>Không có Hub phù hợp bộ lọc</strong>
              <small>Điều chỉnh bộ lọc Zone/Trạng thái hoặc kiểm tra nguồn P1.</small>
            </div>
          ) : (
            <div className="table-scroll">
              <table className="data-table p4-table">
                <thead>
                  <tr>
                    <th>HUB / ZONE</th>
                    <th>TRẠNG THÁI</th>
                    <th>SỬ DỤNG (EFF.)</th>
                    <th>XE KHẢ DỤNG</th>
                    <th>CHỖ TRẢ XE</th>
                    <th>TRẠM SẠC (P3)</th>
                    <th>NHU CẦU 60P</th>
                    <th>SỰ CỐ</th>
                  </tr>
                </thead>
                <tbody>
                  {(data?.hubs ?? []).map((hub) => (
                    <tr
                      key={hub.hub_id}
                      className="p4-clickable-row"
                      onClick={() => void openHubDetail(hub.hub_id)}
                    >
                      <td>
                        <div className="vehicle-name">
                          <strong>{hub.name}</strong>
                          <small>
                            {hub.hub_id} · {hub.zone}
                          </small>
                        </div>
                      </td>
                      <td>
                        <StatusBadge status={hub.operational_state} />
                      </td>
                      <td>
                        <div className="p4-util-cell">
                          <span className="capacity-bar">
                            <i
                              className={hub.capacity_warning ? "hot" : ""}
                              style={{
                                width: `${Math.min(hub.effective_utilization_pct ?? 0, 100)}%`,
                              }}
                            />
                          </span>
                          <b>
                            {hub.effective_utilization_pct == null
                              ? "N/A"
                              : `${hub.effective_utilization_pct}%`}
                          </b>
                        </div>
                      </td>
                      <td>
                        <strong>{hub.available_vehicles}</strong>/{hub.total_vehicles} xe
                        {hub.low_battery_vehicles > 0 && (
                          <small className="p4-inline-warn">
                            {" "}
                            ({hub.low_battery_vehicles} pin ≤25%)
                          </small>
                        )}
                      </td>
                      <td>
                        <strong>{hub.spaces_available_for_return}</strong>/{hub.usable_capacity}
                      </td>
                      <td>
                        {hub.charging ? (
                          <span>
                            {hub.charging.available} trống · {hub.charging.in_use} sạc
                            {hub.charging.faulty > 0 ? ` · ${hub.charging.faulty} lỗi` : ""}
                            {hub.charging.queued_count > 0
                              ? ` (Q:${hub.charging.queued_count})`
                              : ""}
                          </span>
                        ) : (
                          <span className="p4-muted">Unavailable</span>
                        )}
                      </td>
                      <td>
                        {hub.demand ? (
                          <span>
                            Dự báo {hub.demand.forecast_demand} · Reserve {hub.demand.safety_reserve}
                          </span>
                        ) : (
                          <span className="p4-muted">Unavailable</span>
                        )}
                      </td>
                      <td>
                        {hub.open_incident_count > 0 ? (
                          <span className="p4-badge sev-high">{hub.open_incident_count} mở</span>
                        ) : (
                          <span className="p4-muted">0</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="content-panel p4-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">PRIORITY ALERTS</span>
              <h2>Cảnh báo ưu tiên</h2>
            </div>
            <span className="alert-count">{data?.priority_alerts?.length ?? 0}</span>
          </div>
          {!(data?.priority_alerts?.length) ? (
            <div className="all-clear">
              <span>✓</span>
              <strong>Không có cảnh báo theo bộ lọc</strong>
              <small>Hệ thống vận hành trong ngưỡng an toàn.</small>
            </div>
          ) : (
            <div className="p4-alert-list">
              {(data?.priority_alerts ?? []).map((alert) => (
                <button
                  key={alert.alert_id}
                  className="p4-alert-card"
                  onClick={() => {
                    if (alert.incident_id) {
                      onOpenIncident(alert.incident_id);
                    } else if (alert.hub_id) {
                      void openHubDetail(alert.hub_id);
                    }
                  }}
                >
                  <div className="p4-alert-top">
                    <SeverityBadge severity={alert.severity} />
                    <span className="p4-mono">{alert.hub_id ?? "NETWORK"}</span>
                    <small>{formatDateTime(alert.timestamp)}</small>
                  </div>
                  <strong>{alert.title}</strong>
                  <p>{alert.description}</p>
                </button>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Row 3: Low Battery Vehicles Watchlist & Priority Queue Snapshot */}
      <div className="p4-two-col">
        <section className="content-panel p4-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">LOW BATTERY WATCHLIST (≤ 25%)</span>
              <h2>Phương tiện pin yếu cần sạc ({data?.low_battery_vehicles?.length ?? 0})</h2>
            </div>
          </div>
          {!(data?.low_battery_vehicles?.length) ? (
            <div className="empty-state" style={{ padding: "20px" }}>
              <small>Không có xe pin yếu trong phạm vi đang lọc.</small>
            </div>
          ) : (
            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>XE</th>
                    <th>HUB</th>
                    <th>PIN</th>
                    <th>TRẠNG THÁI P1</th>
                  </tr>
                </thead>
                <tbody>
                  {(data?.low_battery_vehicles ?? []).map((v) => (
                    <tr key={v.id}>
                      <td>
                        <strong>{v.id}</strong> <small>({v.type})</small>
                      </td>
                      <td>{v.hub_id}</td>
                      <td>
                        <span className="battery low">
                          <span className="battery-shell">
                            <i style={{ width: `${v.battery_percent}%` }} />
                          </span>
                          {v.battery_percent}%
                        </span>
                      </td>
                      <td>
                        <StatusBadge status={v.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="content-panel p4-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">P3 CHARGING & QUEUE SUMMARY</span>
              <h2>Tổng quan Phiên sạc & Hàng đợi ưu tiên</h2>
            </div>
          </div>
          {!charging ? (
            <div className="empty-state" style={{ padding: "20px" }}>
              <strong>Nguồn P3 Charging Unavailable</strong>
              <small>Hệ thống ẩn số liệu thay vì hiển thị giá trị 0 sai lệch.</small>
            </div>
          ) : (
            <div className="p4-stat-kv-grid">
              <div className="p4-kv-box">
                <small>Tổng trụ sạc</small>
                <strong>{charging.total_points}</strong>
                <span>{charging.available} sẵn sàng</span>
              </div>
              <div className="p4-kv-box">
                <small>Trụ đang sạc / Lỗi</small>
                <strong>
                  {charging.in_use} / {charging.faulty}
                </strong>
                <span>{charging.active_sessions} phiên ACTIVE</span>
              </div>
              <div className="p4-kv-box">
                <small>Hàng đợi ưu tiên</small>
                <strong>{charging.priority_queue.queued_count} xe</strong>
                <span>{charging.priority_queue.booking_priority_count} xe có lịch đặt sắp tới</span>
              </div>
              <div className="p4-kv-box">
                <small>Thời gian chờ ước tính</small>
                <strong>{charging.priority_queue.max_estimated_wait_minutes} phút</strong>
                <span>{charging.scheduled_sessions} phiên sạc theo lịch</span>
              </div>
            </div>
          )}
        </section>
      </div>

      {/* Hub Operational Detail Modal (Screen #2) */}
      {detailHubId && (
        <div className="p4-modal-backdrop" role="dialog" aria-modal="true">
          <div className="p4-modal p4-modal-wide">
            <div className="p4-modal-header">
              <div>
                <span className="section-kicker">HUB OPERATIONAL DETAIL · {detailHubId}</span>
                <h3>{hubDetail?.hub.name ?? detailHubId}</h3>
              </div>
              <div className="p4-header-actions">
                <button
                  className="outline-button"
                  onClick={() => {
                    const target = detailHubId;
                    setDetailHubId(null);
                    onOpenP1Maintenance(target);
                  }}
                >
                  ⚙ Bảo trì tài nguyên tại P1
                </button>
                <button className="p4-close-btn" onClick={() => setDetailHubId(null)}>
                  ×
                </button>
              </div>
            </div>

            {detailLoading ? (
              <div className="loading-state">
                <span className="spinner" /> Đang tải chi tiết vận hành Hub…
              </div>
            ) : detailError ? (
              <div className="p4-banner danger">{detailError}</div>
            ) : (
              hubDetail && (
                <div className="p4-stack">
                  <div className="p4-stat-kv-grid">
                    <div className="p4-kv-box">
                      <small>Trạng thái Hub</small>
                      <strong>{hubDetail.hub.active ? "Active" : "Inactive"}</strong>
                      <span>{hubDetail.hub.address}</span>
                    </div>
                    <div className="p4-kv-box">
                      <small>Effective Utilization</small>
                      <strong>
                        {hubDetail.hub.effective_utilization_percent == null
                          ? "N/A"
                          : `${hubDetail.hub.effective_utilization_percent}%`}
                      </strong>
                      <span>
                        Occupied {hubDetail.hub.occupied} · Reserved {hubDetail.hub.reserved} / Usable{" "}
                        {hubDetail.hub.usable_capacity}
                      </span>
                    </div>
                    <div className="p4-kv-box">
                      <small>Chỗ nhận trả xe trống</small>
                      <strong>{hubDetail.hub.spaces_available_for_return}</strong>
                      <span>Bảo trì: {hubDetail.hub.unavailable} chỗ</span>
                    </div>
                    <div className="p4-kv-box">
                      <small>Tín hiệu P2 (60p tới)</small>
                      <strong>
                        {hubDetail.demand
                          ? `${hubDetail.demand.forecast_demand} mượn / ${hubDetail.demand.expected_returns} trả`
                          : "Unavailable"}
                      </strong>
                      <span>
                        {hubDetail.demand
                          ? `Safety Reserve: ${hubDetail.demand.safety_reserve} xe`
                          : "P2 không khả dụng"}
                      </span>
                    </div>
                  </div>

                  <div className="p4-two-col">
                    <div>
                      <div className="table-title">
                        <strong>PHƯƠNG TIỆN TẠI HUB ({hubDetail.vehicles.length})</strong>
                        <span>Dữ liệu gốc P1 (Read-only tại P4)</span>
                      </div>
                      <div className="table-scroll">
                        <table className="data-table">
                          <thead>
                            <tr>
                              <th>XE</th>
                              <th>LOẠI</th>
                              <th>PIN</th>
                              <th>TRẠNG THÁI</th>
                            </tr>
                          </thead>
                          <tbody>
                            {hubDetail.vehicles.map((v) => (
                              <tr key={v.id}>
                                <td>
                                  <strong>{v.id}</strong>
                                </td>
                                <td>{v.type}</td>
                                <td>{v.battery_percent}%</td>
                                <td>
                                  <StatusBadge status={v.status} />
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </div>

                    <div>
                      <div className="table-title">
                        <strong>TRẠM SẠC & HÀNG ĐỢI P3</strong>
                        <span>Read-only Telemetry</span>
                      </div>
                      {!hubDetail.charging ? (
                        <div className="empty-state">Nguồn P3 Unavailable.</div>
                      ) : (
                        <>
                          <div className="table-scroll">
                            <table className="data-table">
                              <thead>
                                <tr>
                                  <th>TRỤ SẠC</th>
                                  <th>CÔNG SUẤT</th>
                                  <th>XE</th>
                                  <th>TRẠNG THÁI</th>
                                </tr>
                              </thead>
                              <tbody>
                                {hubDetail.charging.points.map((pt) => (
                                  <tr key={pt.id}>
                                    <td>
                                      <strong>{pt.id}</strong>
                                    </td>
                                    <td>
                                      {pt.connector_type} · {pt.max_kw}kW
                                    </td>
                                    <td>{pt.vehicle_id ?? "—"}</td>
                                    <td>
                                      <StatusBadge status={pt.status} />
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                          {hubDetail.charging.priority_queue.length > 0 && (
                            <div className="p4-subbox">
                              <strong>
                                Priority Queue ({hubDetail.charging.priority_queue.length} xe):
                              </strong>
                              {hubDetail.charging.priority_queue.map((q) => (
                                <div key={q.queue_id} className="p4-mini-row">
                                  <span>
                                    <b>{q.vehicle_id}</b> ({q.battery_percent}% · Score{" "}
                                    {q.priority_score})
                                  </span>
                                  <small>Chờ ~{q.estimated_wait_minutes}p</small>
                                </div>
                              ))}
                            </div>
                          )}
                        </>
                      )}
                    </div>
                  </div>

                  <div>
                    <div className="table-title">
                      <strong>SỰ CỐ LIÊN QUAN TẠI HUB ({hubDetail.incidents.length})</strong>
                    </div>
                    {!hubDetail.incidents.length ? (
                      <small className="p4-muted">Chưa ghi nhận sự cố nào tại Hub này.</small>
                    ) : (
                      <div className="table-scroll">
                        <table className="data-table">
                          <thead>
                            <tr>
                              <th>MÃ INCIDENT</th>
                              <th>MỨC ĐỘ</th>
                              <th>TRẠNG THÁI</th>
                              <th>TIÊU ĐỀ</th>
                              <th>PHỤ TRÁCH</th>
                            </tr>
                          </thead>
                          <tbody>
                            {hubDetail.incidents.map((inc) => (
                              <tr
                                key={inc.incident_id}
                                className="p4-clickable-row"
                                onClick={() => {
                                  setDetailHubId(null);
                                  onOpenIncident(inc.incident_id);
                                }}
                              >
                                <td className="p4-mono">{inc.incident_id}</td>
                                <td>
                                  <SeverityBadge severity={inc.severity} />
                                </td>
                                <td>
                                  <StatusBadge status={inc.status} />
                                </td>
                                <td>{inc.title}</td>
                                <td>{inc.owner_name ?? "Chưa phân công"}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                </div>
              )
            )}
          </div>
        </div>
      )}
    </div>
  );
}

