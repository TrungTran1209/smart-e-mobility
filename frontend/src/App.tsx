import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ACTOR_PROFILES,
  Hub,
  mobilityApi,
  NotificationItem,
  operationsApi,
  ParkingResponse,
  setCurrentActor,
  Vehicle,
} from "./api";
import { NetworkDashboard } from "../operator/NetworkDashboard";
import { IncidentCenter } from "../operator/IncidentCenter";
import { RedistributionView } from "../operator/RedistributionView";
import { SimulationWorkspace } from "../simulation/SimulationWorkspace";
import { AuditHistoryView } from "../operator/AuditHistoryView";
import { formatDateTime, SeverityBadge } from "../shared/P4Primitives";

type PersonaKey = "student" | "operator" | "supervisor";
type MainNav =
  | "student_explore"
  | "p4_dashboard"
  | "p4_incidents"
  | "p4_redistribution"
  | "p4_simulation"
  | "p4_audit"
  | "p1_maintenance";
type StudentTab = "vehicles" | "parking";

function App() {
  const [persona, setPersona] = useState<PersonaKey>("operator");
  const [nav, setNav] = useState<MainNav>("p4_dashboard");
  const [tab, setTab] = useState<StudentTab>("vehicles");

  // Cross-screen deep link targets
  const [focusIncidentId, setFocusIncidentId] = useState<string | null>(null);
  const [focusPlanId, setFocusPlanId] = useState<string | null>(null);

  // Notifications popover
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [notifOpen, setNotifOpen] = useState(false);

  // P1 Mobility state (used by Student Explorer & P1 Maintenance views)
  const [hubs, setHubs] = useState<Hub[]>([]);
  const [selectedHubId, setSelectedHubId] = useState("");
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [parking, setParking] = useState<ParkingResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyKey, setBusyKey] = useState("");
  const [error, setError] = useState("");

  // Sync current actor header whenever persona changes
  useEffect(() => {
    setCurrentActor(ACTOR_PROFILES[persona]);
  }, [persona]);

  const switchPersona = (next: PersonaKey) => {
    setCurrentActor(ACTOR_PROFILES[next]);
    setPersona(next);
    if (next === "student") {
      setNav("student_explore");
    } else if (nav === "student_explore") {
      setNav("p4_dashboard");
    }
  };

  const selectOperatorNav = (target: MainNav) => {
    if (target === "student_explore") {
      setCurrentActor(ACTOR_PROFILES.student);
      setPersona("student");
      setNav("student_explore");
      return;
    }
    if (persona === "student") {
      setCurrentActor(ACTOR_PROFILES.operator);
      setPersona("operator");
    }
    setNav(target);
  };

  const loadNotifications = useCallback(async () => {
    if (persona === "student") return;
    try {
      const list = await operationsApi.listNotifications(false);
      setNotifications(list);
    } catch {
      // Non-blocking notification refresh
    }
  }, [persona]);

  useEffect(() => {
    void loadNotifications();
  }, [loadNotifications, nav]);

  const selectedHub = useMemo(
    () => hubs.find((hub) => hub.id === selectedHubId) ?? hubs[0],
    [hubs, selectedHubId],
  );

  const isStudentMode = nav === "student_explore";

  const loadHubData = useCallback(async () => {
    const hubId = selectedHub?.id;
    if (!hubId) return;
    setLoading(true);
    setError("");
    try {
      const [hub, vehicleRows, parkingRows] = await Promise.all([
        mobilityApi.hub(hubId),
        mobilityApi.vehicles(hubId, isStudentMode),
        mobilityApi.parking(hubId),
      ]);
      setHubs((current) => current.map((item) => (item.id === hubId ? hub : item)));
      setVehicles(vehicleRows);
      setParking(parkingRows);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tải dữ liệu Hub.");
    } finally {
      setLoading(false);
    }
  }, [isStudentMode, selectedHub?.id]);

  useEffect(() => {
    mobilityApi
      .hubs()
      .then((rows) => {
        setHubs(rows);
        if (rows.length) setSelectedHubId((current) => current || rows[0].id);
        setError("");
      })
      .catch((err: unknown) =>
        setError(err instanceof Error ? err.message : "Không thể kết nối API."),
      )
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if ((nav === "student_explore" || nav === "p1_maintenance") && selectedHub) {
      void loadHubData();
    }
  }, [selectedHub?.id, nav, loadHubData]);

  const updateVehicle = async (vehicle: Vehicle) => {
    const nextStatus = vehicle.status === "Maintenance" ? "Available" : "Maintenance";
    const note = window.prompt(
      nextStatus === "Maintenance" ? "Lý do bắt đầu bảo trì:" : "Ghi chú hoàn tất bảo trì:",
      nextStatus === "Maintenance" ? "Kiểm tra kỹ thuật" : "Đã hoàn tất sửa chữa",
    );
    if (note === null || !note.trim()) return;
    setBusyKey(vehicle.id);
    try {
      await mobilityApi.setVehicleStatus(vehicle.id, nextStatus, note.trim());
      await loadHubData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không cập nhật được trạng thái xe.");
    } finally {
      setBusyKey("");
    }
  };

  const updateSpace = async (spaceId: string, current: string) => {
    const nextStatus = current === "Unavailable" ? "Available" : "Unavailable";
    const note = window.prompt(
      nextStatus === "Unavailable" ? "Lý do khóa chỗ đỗ:" : "Ghi chú khôi phục chỗ đỗ:",
      nextStatus === "Unavailable" ? "Bảo trì mặt bằng" : "Đã hoàn tất bảo trì",
    );
    if (note === null || !note.trim()) return;
    setBusyKey(spaceId);
    try {
      await mobilityApi.setSpaceStatus(spaceId, nextStatus, note.trim());
      await loadHubData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không cập nhật được trạng thái chỗ đỗ.");
    } finally {
      setBusyKey("");
    }
  };

  const unreadCount = notifications.filter((n) => !n.is_read).length;

  const handleNotificationClick = async (n: NotificationItem) => {
    if (!n.is_read) {
      await operationsApi.markNotificationRead(n.notification_id).catch(() => null);
      void loadNotifications();
    }
    setNotifOpen(false);
    if (n.entity_type === "INCIDENT") {
      setFocusIncidentId(n.entity_id);
      selectOperatorNav("p4_incidents");
    } else if (n.entity_type === "REDISTRIBUTION_PLAN") {
      setFocusPlanId(n.entity_id);
      selectOperatorNav("p4_redistribution");
    }
  };

  const breadcrumbLabel: Record<MainNav, string> = {
    student_explore: "P1 · Student Explorer",
    p4_dashboard: "P4 · Network Operations Overview",
    p4_incidents: "P4 · Operational Incident Center",
    p4_redistribution: "P4 · Vehicle Redistribution",
    p4_simulation: "P4 · What-if Simulation",
    p4_audit: "P4 · Audit Trail",
    p1_maintenance: "P1 · Hub & Fleet Maintenance",
  };

  const activeProfile = ACTOR_PROFILES[persona];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a
          className="brand"
          href="#top"
          aria-label="Mobility Hub home"
          style={{ marginBottom: "26px" }}
        >
          <span className="brand-mark">
            <span />
          </span>
          <span className="brand-text">
            mobility<span>hub</span>
          </span>
        </a>

        <div className="side-label">P4 · OPERATIONS &amp; SIM</div>
        <button
          className={`side-link ${nav === "p4_dashboard" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p4_dashboard")}
        >
          <span className="side-icon">▦</span> Tổng quan Mạng lưới
        </button>
        <button
          className={`side-link ${nav === "p4_incidents" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p4_incidents")}
        >
          <span className="side-icon">!</span> Quản lý Sự cố
        </button>
        <button
          className={`side-link ${nav === "p4_redistribution" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p4_redistribution")}
        >
          <span className="side-icon">⇄</span> Điều phối Đội xe
        </button>
        <button
          className={`side-link ${nav === "p4_simulation" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p4_simulation")}
        >
          <span className="side-icon">◷</span> Mô phỏng What-if
        </button>
        <button
          className={`side-link ${nav === "p4_audit" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p4_audit")}
        >
          <span className="side-icon">≡</span> Nhật ký Kiểm toán
        </button>

        <div className="side-label" style={{ marginTop: "14px" }}>
          P1 · MOBILITY CORE
        </div>
        <button
          className={`side-link ${nav === "p1_maintenance" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p1_maintenance")}
        >
          <span className="side-icon">⚙</span> Bảo trì Tài nguyên P1
        </button>
        <button
          className={`side-link ${nav === "student_explore" ? "active" : ""}`}
          onClick={() => selectOperatorNav("student_explore")}
        >
          <span className="side-icon">⌕</span> Khám phá (Sinh viên)
        </button>

        <div className="sidebar-bottom">
          <div className="p4-role-switcher">
            <label>VAI TRÒ HIỆN TẠI (RBAC)</label>
            <select
              value={persona}
              onChange={(e) => switchPersona(e.target.value as PersonaKey)}
              aria-label="Chọn vai trò người dùng"
            >
              <option value="operator">Operator (OP-01)</option>
              <option value="supervisor">Supervisor (SUP-01 · Duyệt Plan)</option>
              <option value="student">Sinh viên (SV)</option>
            </select>
          </div>
          <div className="profile-row">
            <div className="avatar">
              {persona === "student" ? "SV" : persona === "supervisor" ? "SP" : "OP"}
            </div>
            <div>
              <strong>{activeProfile.actorName}</strong>
              <small>
                {activeProfile.actorId} · {activeProfile.actorRole}
              </small>
            </div>
          </div>
        </div>
      </aside>

      <main className="main-area" id="top">
        <header className="topbar">
          <div className="breadcrumb">
            <span>VNU-HCM</span>
            <b>/</b>
            <strong>{breadcrumbLabel[nav]}</strong>
          </div>
          <div className="top-actions">
            <span className="live-dot" />
            <span>
              Actor: <b>{activeProfile.actorRole}</b>
            </span>
            <span className="top-divider" />
            {persona !== "student" && (
              <div className="p4-notif-wrap">
                <button
                  className="icon-button"
                  aria-label="Thông báo vận hành"
                  onClick={() => {
                    setNotifOpen((o) => !o);
                    void loadNotifications();
                  }}
                >
                  ♧{unreadCount > 0 && <i />}
                </button>
                {unreadCount > 0 && <span className="p4-notif-count">{unreadCount}</span>}
                {notifOpen && (
                  <div className="p4-notif-popover">
                    <div className="p4-notif-header">
                      <strong>Thông báo vận hành ({notifications.length})</strong>
                      <button className="p4-link-btn" onClick={() => setNotifOpen(false)}>
                        Đóng
                      </button>
                    </div>
                    {!notifications.length ? (
                      <div className="p4-notif-empty">Chưa có thông báo.</div>
                    ) : (
                      <div className="p4-notif-list">
                        {notifications.slice(0, 12).map((n) => (
                          <button
                            key={n.notification_id}
                            className={`p4-notif-item ${n.is_read ? "read" : "unread"}`}
                            onClick={() => void handleNotificationClick(n)}
                          >
                            <div className="p4-alert-top">
                              <SeverityBadge severity={n.severity} />
                              <small>{formatDateTime(n.created_at)}</small>
                            </div>
                            <strong>{n.title}</strong>
                            <small>{n.message}</small>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        </header>

        {(nav === "student_explore" || nav === "p1_maintenance") && error && (
          <div className="notice error">
            <span>!</span>
            <div>
              <strong>Không thể hoàn tất yêu cầu</strong>
              <small>
                {error} Kiểm tra API tại <code>127.0.0.1:8000</code>.
              </small>
            </div>
            <button onClick={() => void loadHubData()}>Thử lại</button>
          </div>
        )}

        {nav === "p4_dashboard" && (
          <section className="page-content operator-content">
            <NetworkDashboard
              onOpenIncident={(incId) => {
                if (incId) setFocusIncidentId(incId);
                selectOperatorNav("p4_incidents");
              }}
              onOpenRedistribution={() => selectOperatorNav("p4_redistribution")}
              onOpenP1Maintenance={(hubId) => {
                setSelectedHubId(hubId);
                selectOperatorNav("p1_maintenance");
              }}
            />
          </section>
        )}

        {nav === "p4_incidents" && (
          <section className="page-content operator-content">
            <IncidentCenter
              initialIncidentId={focusIncidentId}
              onClearInitialIncident={() => setFocusIncidentId(null)}
            />
          </section>
        )}

        {nav === "p4_redistribution" && (
          <section className="page-content operator-content">
            <RedistributionView
              initialPlanId={focusPlanId}
              onClearInitialPlan={() => setFocusPlanId(null)}
            />
          </section>
        )}

        {nav === "p4_simulation" && (
          <section className="page-content operator-content">
            <SimulationWorkspace
              onOpenPlan={(planId) => {
                setFocusPlanId(planId);
                selectOperatorNav("p4_redistribution");
              }}
            />
          </section>
        )}

        {nav === "p4_audit" && (
          <section className="page-content operator-content">
            <AuditHistoryView />
          </section>
        )}

        {nav === "student_explore" && (
          <section className="page-content">
            <div className="welcome-row">
              <div>
                <div className="eyebrow">
                  <span className="eyebrow-line" /> DI CHUYỂN XANH, DỄ DÀNG HƠN
                </div>
                <h1>
                  Tìm chuyến đi
                  <br />
                  <em>tiếp theo của bạn.</em>
                </h1>
                <p>Chọn một Hub để xem xe điện và tình trạng chỗ đỗ trong khuôn viên.</p>
              </div>
              <div className="welcome-art">
                <div className="art-sun" />
                <div className="art-ring ring-one" />
                <div className="art-ring ring-two" />
                <div className="art-pin">↗</div>
                <div className="art-caption">
                  VNU
                  <br />
                  <b>GREEN ROUTE</b>
                </div>
              </div>
            </div>

            <div className="section-heading">
              <div>
                <span className="section-kicker">MẠNG LƯỚI</span>
                <h2>Chọn điểm đến</h2>
              </div>
              <span className="hub-count">
                {hubs.filter((h) => h.active).length} HUB ĐANG HOẠT ĐỘNG
              </span>
            </div>
            <div className="hub-grid">
              {hubs
                .filter((h) => h.active)
                .map((hub, index) => (
                  <button
                    className={`hub-card ${selectedHub?.id === hub.id ? "selected" : ""}`}
                    key={hub.id}
                    onClick={() => setSelectedHubId(hub.id)}
                  >
                    <span className="hub-number">0{index + 1}</span>
                    <span className="hub-card-icon">{index === 0 ? "↗" : "⌂"}</span>
                    <span className="hub-card-name">{hub.name}</span>
                    <span className="hub-card-address">{hub.address}</span>
                    <span className="hub-card-bottom">
                      <span>
                        <i className="green-dot" /> {hub.spaces_available_for_return} chỗ đỗ trống
                      </span>
                      <b>→</b>
                    </span>
                  </button>
                ))}
              {!hubs.length && !loading && (
                <div className="empty-card">Chưa có Hub để hiển thị.</div>
              )}
            </div>

            {selectedHub && (
              <>
                <div className="selected-hub-row">
                  <div>
                    <span className="section-kicker">HUB ĐANG CHỌN</span>
                    <h2>
                      {selectedHub.name}
                      <span className="active-pill">
                        ● {selectedHub.active ? "Đang hoạt động" : "Ngưng hoạt động"}
                      </span>
                    </h2>
                  </div>
                  <button className="outline-button" onClick={() => void loadHubData()}>
                    ↻ <span>Làm mới</span>
                  </button>
                </div>
                <div className="student-stats">
                  <div className="student-stat">
                    <span className="stat-symbol lime">↗</span>
                    <div>
                      <small>Xe khả dụng</small>
                      <strong>{vehicles.length.toString().padStart(2, "0")}</strong>
                    </div>
                    <span className="stat-note">Sẵn sàng di chuyển</span>
                  </div>
                  <div className="student-stat">
                    <span className="stat-symbol peach">▤</span>
                    <div>
                      <small>Chỗ nhận xe</small>
                      <strong>
                        {selectedHub.spaces_available_for_return.toString().padStart(2, "0")}
                      </strong>
                    </div>
                    <span className="stat-note">Còn trống tại Hub</span>
                  </div>
                  <div className="student-stat">
                    <span className="stat-symbol blue">⌖</span>
                    <div>
                      <small>Mức sử dụng Hub</small>
                      <strong>
                        {selectedHub.effective_utilization_percent == null
                          ? "N/A"
                          : `${selectedHub.effective_utilization_percent}%`}
                      </strong>
                    </div>
                    <span className="stat-note">Đã gồm chỗ đặt trước</span>
                  </div>
                </div>

                <div className="content-panel student-panel">
                  <div className="panel-heading">
                    <div>
                      <span className="section-kicker">TÀI NGUYÊN HUB</span>
                      <h2>{tab === "vehicles" ? "Xe khả dụng" : "Sơ đồ chỗ đỗ"}</h2>
                    </div>
                    <div className="tab-switch">
                      <button
                        className={tab === "vehicles" ? "current" : ""}
                        onClick={() => setTab("vehicles")}
                      >
                        Xe điện
                      </button>
                      <button
                        className={tab === "parking" ? "current" : ""}
                        onClick={() => setTab("parking")}
                      >
                        Chỗ đỗ
                      </button>
                    </div>
                  </div>
                  {loading ? (
                    <div className="loading-state">
                      <span className="spinner" /> Đang tải dữ liệu Hub…
                    </div>
                  ) : tab === "vehicles" ? (
                    <VehicleTable vehicles={vehicles} student />
                  ) : (
                    <ParkingGrid response={parking} />
                  )}
                </div>
              </>
            )}
          </section>
        )}

        {nav === "p1_maintenance" && (
          <section className="page-content operator-content">
            <div className="operator-title-row">
              <div>
                <div className="eyebrow">
                  <span className="eyebrow-line" /> P1 MOBILITY DOMAIN · RESOURCE MAINTENANCE
                </div>
                <h1>
                  Bảo trì <em>tài nguyên P1.</em>
                </h1>
                <p>
                  Quản lý trực tiếp trạng thái bảo trì phương tiện và khóa/mở chỗ đỗ thuộc phân hệ
                  P1 Mobility.
                </p>
              </div>
              <div className="date-chip">
                <span>◷</span> P1 STATUS{" "}
                <b>
                  <i
                    className={
                      hubs.some((hub) => hub.capacity_warning) ? "orange-dot" : "green-dot"
                    }
                  />{" "}
                  {hubs.some((hub) => hub.capacity_warning) ? "ATTENTION" : "NORMAL"}
                </b>
              </div>
            </div>

            {selectedHub && (
              <section className="content-panel resource-panel">
                <div className="panel-heading">
                  <div>
                    <span className="section-kicker">RESOURCE MANAGEMENT (P1)</span>
                    <h2>
                      {selectedHub.name}
                      <span className="resource-subtitle">Xe và hạ tầng chỗ đỗ</span>
                    </h2>
                  </div>
                  <select
                    className="hub-select"
                    value={selectedHub.id}
                    onChange={(e) => setSelectedHubId(e.target.value)}
                    aria-label="Chọn Hub"
                  >
                    {hubs.map((hub) => (
                      <option value={hub.id} key={hub.id}>
                        {hub.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="resource-columns">
                  <div>
                    <div className="table-title">
                      <strong>PHƯƠNG TIỆN</strong>
                      <span>{vehicles.length} tài nguyên</span>
                    </div>
                    <VehicleTable
                      vehicles={vehicles}
                      onMaintenance={updateVehicle}
                      busyKey={busyKey}
                    />
                  </div>
                  <div>
                    <div className="table-title">
                      <strong>CHỖ ĐỖ</strong>
                      <span>{parking?.spaces.length ?? 0} vị trí</span>
                    </div>
                    <SpaceTable
                      spaces={parking?.spaces ?? []}
                      onMaintenance={updateSpace}
                      busyKey={busyKey}
                    />
                  </div>
                </div>
              </section>
            )}
          </section>
        )}

        <footer className="footer">
          <span>© 2026 SMART E-MOBILITY HUB</span>
          <span>
            VNU-HCM <i /> P1 MOBILITY · P4 OPERATIONS &amp; WHAT-IF SIMULATION
          </span>
        </footer>
      </main>
    </div>
  );
}

function VehicleTable({
  vehicles,
  student = false,
  onMaintenance,
  busyKey = "",
}: {
  vehicles: Vehicle[];
  student?: boolean;
  onMaintenance?: (vehicle: Vehicle) => void;
  busyKey?: string;
}) {
  if (!vehicles.length) {
    return (
      <div className="empty-state">
        <span>⌕</span>
        <strong>Chưa có xe phù hợp</strong>
        <small>
          {student
            ? "Hub hiện không có xe đủ điều kiện (Available và pin trên 25%)."
            : "Không tìm thấy phương tiện tại Hub này."}
        </small>
      </div>
    );
  }
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>PHƯƠNG TIỆN</th>
            <th>PIN</th>
            <th>TRẠNG THÁI</th>
            {!student && <th>THAO TÁC</th>}
          </tr>
        </thead>
        <tbody>
          {vehicles.map((vehicle) => (
            <tr key={vehicle.id}>
              <td>
                <span className="vehicle-icon">{vehicle.type === "BIKE" ? "♧" : "⚡"}</span>
                <span className="vehicle-name">
                  <strong>{vehicle.id}</strong>
                  <small>
                    {vehicle.type === "BIKE" ? "Xe đạp điện" : "Xe máy điện"}
                    {vehicle.parking_space_id
                      ? ` · ${vehicle.parking_space_id.split("-").at(-1)}`
                      : ""}
                  </small>
                </span>
              </td>
              <td>
                <span className={`battery ${vehicle.low_battery ? "low" : ""}`}>
                  <span className="battery-shell">
                    <i style={{ width: `${vehicle.battery_percent}%` }} />
                  </span>
                  {vehicle.battery_percent}%
                </span>
              </td>
              <td>
                <span
                  className={`status-pill ${
                    vehicle.status === "Available"
                      ? "good"
                      : vehicle.status === "Maintenance"
                        ? "muted"
                        : "neutral"
                  }`}
                >
                  <i />
                  {vehicle.status}
                </span>
              </td>
              {!student && (
                <td>
                  {onMaintenance &&
                  (vehicle.status === "Available" || vehicle.status === "Maintenance") ? (
                    <button
                      className={`maintenance-button ${
                        vehicle.status === "Maintenance" ? "restore" : ""
                      }`}
                      disabled={busyKey === vehicle.id}
                      onClick={() => onMaintenance(vehicle)}
                    >
                      {busyKey === vehicle.id
                        ? "Đang lưu…"
                        : vehicle.status === "Maintenance"
                          ? "Khôi phục"
                          : "Bảo trì"}
                    </button>
                  ) : (
                    <span className="no-action">—</span>
                  )}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SpaceTable({
  spaces,
  onMaintenance,
  busyKey,
}: {
  spaces: ParkingResponse["spaces"];
  onMaintenance: (id: string, status: string) => void;
  busyKey: string;
}) {
  return (
    <div className="table-scroll">
      <table className="data-table space-table">
        <thead>
          <tr>
            <th>VỊ TRÍ</th>
            <th>TRẠNG THÁI</th>
            <th>THAO TÁC</th>
          </tr>
        </thead>
        <tbody>
          {spaces.map((space) => (
            <tr key={space.id}>
              <td>
                <span className="space-icon">▦</span>
                <span className="vehicle-name">
                  <strong>{space.id.split("-").at(-1)}</strong>
                  <small>{space.kind}</small>
                </span>
              </td>
              <td>
                <span
                  className={`status-pill ${
                    space.status === "Available"
                      ? "good"
                      : space.status === "Unavailable"
                        ? "muted"
                        : "neutral"
                  }`}
                >
                  <i />
                  {space.status}
                </span>
              </td>
              <td>
                {space.status === "Available" || space.status === "Unavailable" ? (
                  <button
                    className={`maintenance-button ${
                      space.status === "Unavailable" ? "restore" : ""
                    }`}
                    disabled={busyKey === space.id}
                    onClick={() => onMaintenance(space.id, space.status)}
                  >
                    {busyKey === space.id
                      ? "Đang lưu…"
                      : space.status === "Unavailable"
                        ? "Mở lại"
                        : "Bảo trì"}
                  </button>
                ) : (
                  <span className="no-action">—</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ParkingGrid({ response }: { response: ParkingResponse | null }) {
  if (!response) return <div className="empty-state">Không có dữ liệu chỗ đỗ.</div>;
  const legend = ["Available", "Reserved", "Occupied", "Unavailable"] as const;
  return (
    <div className="parking-layout">
      <div className="parking-map">
        <div className="parking-map-header">
          <span>
            ZONE A <b>· TẦNG TRỆT</b>
          </span>
          <span className="map-live">
            <i className="green-dot" /> LIVE
          </span>
        </div>
        <div className="parking-spaces">
          {response.spaces.map((space) => (
            <div
              key={space.id}
              className={`parking-space ${space.status.toLowerCase()}`}
              title={`${space.id}: ${space.status}`}
            >
              <small>{space.id.split("-").at(-1)}</small>
              <strong>
                {space.status === "Occupied"
                  ? "⚡"
                  : space.status === "Reserved"
                    ? "◷"
                    : space.status === "Unavailable"
                      ? "×"
                      : "·"}
              </strong>
            </div>
          ))}
        </div>
        <div className="parking-map-footer">
          <span>← LỐI VÀO</span>
          <span>HUB {response.hub_id.replace("HUB_", "")}</span>
        </div>
      </div>
      <div className="parking-legend">
        <span className="section-kicker">TÌNH TRẠNG CHỖ ĐỖ</span>
        {legend.map((state) => (
          <div className="legend-row" key={state}>
            <i className={`legend-square ${state.toLowerCase()}`} />
            <span>
              {state === "Available"
                ? "Còn trống"
                : state === "Reserved"
                  ? "Đã giữ chỗ"
                  : state === "Occupied"
                    ? "Đang sử dụng"
                    : "Bảo trì"}
            </span>
            <strong>{response.counts[state] ?? 0}</strong>
          </div>
        ))}
        <div className="legend-total">
          <span>Chỗ nhận xe còn trống</span>
          <strong>{response.capacity.spaces_available_for_return}</strong>
        </div>
      </div>
    </div>
  );
}

export default App;
