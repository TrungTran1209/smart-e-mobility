import { useCallback, useEffect, useMemo, useRef, useState } from "react";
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
import {
  ConfirmDialog,
  formatDateTime,
  SeverityBadge,
  ToastAlert,
} from "../shared/P4Primitives";
import {
  IconAlertTriangle,
  IconAudit,
  IconBattery,
  IconBell,
  IconBike,
  IconBuilding,
  IconChevronRight,
  IconClock,
  IconDashboard,
  IconMapPin,
  IconParking,
  IconRedistribute,
  IconRefresh,
  IconSearch,
  IconSimulation,
  IconTrendingUp,
  IconWrench,
  IconZap,
} from "../shared/Icons";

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

type MaintenanceModalState =
  | { type: "vehicle"; vehicle: Vehicle; nextStatus: string }
  | { type: "space"; spaceId: string; nextStatus: string }
  | null;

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

  // Toast feedback
  const [toast, setToast] = useState<string>("");

  // In-app Maintenance Action Modal
  const [maintenanceModal, setMaintenanceModal] = useState<MaintenanceModalState>(null);
  const [maintenanceNote, setMaintenanceNote] = useState<string>("");

  // P1 Mobility state
  const [hubs, setHubs] = useState<Hub[]>([]);
  const [selectedHubId, setSelectedHubId] = useState("");
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [parking, setParking] = useState<ParkingResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyKey, setBusyKey] = useState("");
  const [error, setError] = useState("");
  const hubRequestId = useRef(0);

  // Filter for hubs in student explore mode
  const [hubSearchTerm, setHubSearchTerm] = useState("");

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
    const requestId = ++hubRequestId.current;
    const hubId = selectedHub?.id;
    if (!hubId) return;
    setLoading(true);
    setError("");
    setVehicles([]);
    setParking(null);
    try {
      const [hub, vehicleRows, parkingRows] = await Promise.all([
        mobilityApi.hub(hubId),
        mobilityApi.vehicles(hubId, isStudentMode),
        mobilityApi.parking(hubId),
      ]);
      if (requestId !== hubRequestId.current) return;
      setHubs((current) => current.map((item) => (item.id === hubId ? hub : item)));
      setVehicles(vehicleRows);
      setParking(parkingRows);
    } catch (err) {
      if (requestId !== hubRequestId.current) return;
      setError(err instanceof Error ? err.message : "Không thể tải dữ liệu Hub.");
    } finally {
      if (requestId === hubRequestId.current) setLoading(false);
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

  const requestVehicleMaintenance = (vehicle: Vehicle) => {
    const nextStatus = vehicle.status === "Maintenance" ? "Available" : "Maintenance";
    setMaintenanceNote(
      nextStatus === "Maintenance" ? "Kiểm tra kỹ thuật định kỳ" : "Đã hoàn tất sửa chữa và sạc pin",
    );
    setMaintenanceModal({
      type: "vehicle",
      vehicle,
      nextStatus,
    });
  };

  const requestSpaceMaintenance = (spaceId: string, current: string) => {
    const nextStatus = current === "Unavailable" ? "Available" : "Unavailable";
    setMaintenanceNote(
      nextStatus === "Unavailable" ? "Khóa bảo dưỡng hạ tầng trạm sạc" : "Đã hoàn tất kiểm tra mặt bằng",
    );
    setMaintenanceModal({
      type: "space",
      spaceId,
      nextStatus,
    });
  };

  const submitMaintenanceModal = async () => {
    if (!maintenanceModal || !maintenanceNote.trim()) return;
    const note = maintenanceNote.trim();

    if (maintenanceModal.type === "vehicle") {
      const { vehicle, nextStatus } = maintenanceModal;
      setBusyKey(vehicle.id);
      setMaintenanceModal(null);
      try {
        await mobilityApi.setVehicleStatus(vehicle.id, nextStatus, note);
        setToast(`Đã cập nhật xe ${vehicle.id} sang trạng thái ${nextStatus}`);
        await loadHubData();
      } catch (err) {
        setError(err instanceof Error ? err.message : "Không cập nhật được trạng thái xe.");
      } finally {
        setBusyKey("");
      }
    } else {
      const { spaceId, nextStatus } = maintenanceModal;
      setBusyKey(spaceId);
      setMaintenanceModal(null);
      try {
        await mobilityApi.setSpaceStatus(spaceId, nextStatus, note);
        setToast(`Đã cập nhật chỗ đỗ ${spaceId} sang trạng thái ${nextStatus}`);
        await loadHubData();
      } catch (err) {
        setError(err instanceof Error ? err.message : "Không cập nhật được trạng thái chỗ đỗ.");
      } finally {
        setBusyKey("");
      }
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

  const filteredHubs = useMemo(() => {
    if (!hubSearchTerm.trim()) return hubs.filter((h) => h.active);
    const q = hubSearchTerm.toLowerCase();
    return hubs.filter(
      (h) => h.active && (h.name.toLowerCase().includes(q) || h.address.toLowerCase().includes(q)),
    );
  }, [hubs, hubSearchTerm]);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a
          className="brand"
          href="#top"
          aria-label="Mobility Hub home"
        >
          <span className="brand-mark">
            <span />
          </span>
          <span className="brand-text">
            Smart Mobility
            <span>VNU-HCM Control</span>
          </span>
        </a>

        <div className="side-label">
          <span>P4 · OPERATIONS &amp; SIM</span>
        </div>
        <button
          className={`side-link ${nav === "p4_dashboard" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p4_dashboard")}
        >
          <span className="side-icon">
            <IconDashboard size={17} />
          </span>
          Tổng quan Mạng lưới
        </button>
        <button
          className={`side-link ${nav === "p4_incidents" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p4_incidents")}
        >
          <span className="side-icon">
            <IconAlertTriangle size={17} />
          </span>
          Quản lý Sự cố
        </button>
        <button
          className={`side-link ${nav === "p4_redistribution" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p4_redistribution")}
        >
          <span className="side-icon">
            <IconRedistribute size={17} />
          </span>
          Điều phối Đội xe
        </button>
        <button
          className={`side-link ${nav === "p4_simulation" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p4_simulation")}
        >
          <span className="side-icon">
            <IconSimulation size={17} />
          </span>
          Mô phỏng What-if
        </button>
        <button
          className={`side-link ${nav === "p4_audit" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p4_audit")}
        >
          <span className="side-icon">
            <IconAudit size={17} />
          </span>
          Nhật ký Kiểm toán
        </button>

        <div className="side-label" style={{ marginTop: "16px" }}>
          <span>P1 · MOBILITY CORE</span>
        </div>
        <button
          className={`side-link ${nav === "p1_maintenance" ? "active" : ""}`}
          onClick={() => selectOperatorNav("p1_maintenance")}
        >
          <span className="side-icon">
            <IconWrench size={17} />
          </span>
          Bảo trì Tài nguyên P1
        </button>
        <button
          className={`side-link ${nav === "student_explore" ? "active" : ""}`}
          onClick={() => selectOperatorNav("student_explore")}
        >
          <span className="side-icon">
            <IconSearch size={17} />
          </span>
          Khám phá (Sinh viên)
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
            <span>VNU-HCM Mobility</span>
            <b>/</b>
            <strong>{breadcrumbLabel[nav]}</strong>
          </div>
          <div className="top-actions">
            <span className="live-dot" />
            <span>
              Telemetry Live · <b>{activeProfile.actorRole}</b>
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
                  <IconBell size={18} />
                  {unreadCount > 0 && <i />}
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
                      <div className="p4-notif-empty">Chưa có thông báo vận hành mới.</div>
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
                {error} Kiểm tra API backend tại <code>127.0.0.1:8000</code>.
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
                  <span className="eyebrow-line" /> DI CHUYỂN XANH THÔNG MINH · VNU-HCM
                </div>
                <h1>
                  Khám phá chuyến đi
                  <br />
                  <em>tiết kiệm &amp; bền vững.</em>
                </h1>
                <p>
                  Mạng lưới chia sẻ xe điện thông minh kết nối tất cả các trường thành viên, Ký túc xá và
                  ga Metro Suối Tiên. Xem xe khả dụng và bãi đỗ thời gian thực.
                </p>
              </div>
              <div className="welcome-art">
                <div className="art-sun" />
                <div className="art-ring ring-one" />
                <div className="art-ring ring-two" />
                <div className="art-pin">
                  <IconBike size={20} />
                </div>
                <div className="art-caption">
                  VNU ECO-ROUTE
                  <br />
                  <b>SMART MOBILITY</b>
                </div>
              </div>
            </div>

            <div className="section-heading">
              <div>
                <span className="section-kicker">MẠNG LƯỚI TRẠM SẠC &amp; XE</span>
                <h2>Chọn trạm Hub gần bạn</h2>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
                <input
                  type="text"
                  placeholder="Tìm trạm Hub theo tên/khu vực..."
                  value={hubSearchTerm}
                  onChange={(e) => setHubSearchTerm(e.target.value)}
                  style={{
                    border: "1px solid var(--line)",
                    borderRadius: "var(--radius-sm)",
                    padding: "6px 12px",
                    fontSize: "12.5px",
                    background: "#fff",
                    minWidth: "220px",
                  }}
                />
                <span className="hub-count">
                  {filteredHubs.length} HUB KHẢ DỤNG
                </span>
              </div>
            </div>

            <div className="hub-grid">
              {filteredHubs.map((hub, index) => (
                <button
                  className={`hub-card ${selectedHub?.id === hub.id ? "selected" : ""}`}
                  key={hub.id}
                  onClick={() => setSelectedHubId(hub.id)}
                >
                  <span className="hub-number">HUB #{index + 1}</span>
                  <span className="hub-card-icon">
                    <IconMapPin size={20} />
                  </span>
                  <span className="hub-card-name">{hub.name}</span>
                  <span className="hub-card-address">{hub.address}</span>
                  <span className="hub-card-bottom">
                    <span>
                      <i className="green-dot" /> <b>{hub.spaces_available_for_return}</b> chỗ trả trống
                    </span>
                    <b>
                      <IconChevronRight size={18} />
                    </b>
                  </span>
                </button>
              ))}
              {!filteredHubs.length && !loading && (
                <div className="empty-state" style={{ gridColumn: "1 / -1" }}>
                  <span>
                    <IconSearch size={28} />
                  </span>
                  <strong>Không tìm thấy trạm Hub phù hợp</strong>
                  <small>Thử thay đổi từ khóa tìm kiếm hoặc kiểm tra kết nối hệ thống.</small>
                </div>
              )}
            </div>

            {selectedHub && (
              <>
                <div className="selected-hub-row" style={{ marginTop: "36px" }}>
                  <div>
                    <span className="section-kicker">TRẠM HUB ĐANG XEM</span>
                    <h2>
                      {selectedHub.name}
                      <span className="active-pill">
                        ● {selectedHub.active ? "Đang hoạt động" : "Tạm ngưng"}
                      </span>
                    </h2>
                  </div>
                  <button className="outline-button" onClick={() => void loadHubData()} disabled={loading}>
                    <IconRefresh size={14} className={loading ? "spin-icon" : ""} />
                    <span>Làm mới</span>
                  </button>
                </div>

                <div className="student-stats">
                  <div className="student-stat">
                    <span className="stat-symbol lime">
                      <IconBike size={22} />
                    </span>
                    <div>
                      <small>Xe sẵn sàng di chuyển</small>
                      <strong>{vehicles.length.toString().padStart(2, "0")}</strong>
                    </div>
                    <span className="stat-note">Pin &gt; 25%</span>
                  </div>
                  <div className="student-stat">
                    <span className="stat-symbol peach">
                      <IconParking size={22} />
                    </span>
                    <div>
                      <small>Chỗ nhận xe còn trống</small>
                      <strong>
                        {selectedHub.spaces_available_for_return.toString().padStart(2, "0")}
                      </strong>
                    </div>
                    <span className="stat-note">Bãi đỗ Hub</span>
                  </div>
                  <div className="student-stat">
                    <span className="stat-symbol blue">
                      <IconTrendingUp size={22} />
                    </span>
                    <div>
                      <small>Mức sử dụng công suất</small>
                      <strong>
                        {selectedHub.effective_utilization_percent == null
                          ? "N/A"
                          : `${selectedHub.effective_utilization_percent}%`}
                      </strong>
                    </div>
                    <span className="stat-note">Gồm xe &amp; đặt chỗ</span>
                  </div>
                </div>

                <div className="content-panel student-panel">
                  <div className="panel-heading">
                    <div>
                      <span className="section-kicker">TÀI NGUYÊN CHI TIẾT</span>
                      <h2>{tab === "vehicles" ? "Danh sách xe tại trạm" : "Sơ đồ bãi đỗ thông minh"}</h2>
                    </div>
                    <div className="tab-switch">
                      <button
                        className={tab === "vehicles" ? "current" : ""}
                        onClick={() => setTab("vehicles")}
                      >
                        Xe điện ({vehicles.length})
                      </button>
                      <button
                        className={tab === "parking" ? "current" : ""}
                        onClick={() => setTab("parking")}
                      >
                        Chỗ đỗ ({parking?.spaces.length ?? 0})
                      </button>
                    </div>
                  </div>
                  {loading ? (
                    <div className="loading-state">
                      <span className="spinner" /> Đang cập nhật dữ liệu trạm…
                    </div>
                  ) : tab === "vehicles" ? (
                    <VehicleTable
                      vehicles={vehicles}
                      student
                    />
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
                  <span className="eyebrow-line" /> P1 MOBILITY DOMAIN · TÀI NGUYÊN HẠ TẦNG
                </div>
                <h1>
                  Bảo trì <em>tài nguyên trạm &amp; xe.</em>
                </h1>
                <p>
                  Chuyển đổi trạng thái phương tiện (Available / Maintenance) và khóa bảo trì các slot chỗ đỗ
                  thuộc hạ tầng phân hệ P1 Mobility.
                </p>
              </div>
              <div
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "8px",
                  padding: "8px 14px",
                  background: "#fff",
                  border: "1px solid var(--line)",
                  borderRadius: "var(--radius-sm)",
                  fontSize: "12px",
                  fontFamily: "var(--font-mono)",
                }}
              >
                <span>
                  <IconWrench size={14} style={{ display: "inline-block", verticalAlign: "-2px" }} />
                </span>
                TRẠNG THÁI P1:{" "}
                <b
                  style={{
                    color: hubs.some((hub) => hub.capacity_warning) ? "#d97706" : "#059669",
                  }}
                >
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
              <section className="content-panel" style={{ padding: "24px", marginTop: "20px" }}>
                <div className="panel-heading">
                  <div>
                    <span className="section-kicker">RESOURCE MANAGEMENT (P1)</span>
                    <h2>
                      {selectedHub.name}
                      <span style={{ fontSize: "13px", fontWeight: "400", color: "var(--muted)", marginLeft: "12px" }}>
                        Quản lý đội xe và cổng sạc bãi đỗ
                      </span>
                    </h2>
                  </div>
                  <select
                    className="hub-select"
                    value={selectedHub.id}
                    onChange={(e) => setSelectedHubId(e.target.value)}
                    aria-label="Chọn Hub"
                    style={{
                      border: "1px solid var(--line)",
                      background: "#fff",
                      padding: "8px 14px",
                      borderRadius: "var(--radius-sm)",
                      fontSize: "13px",
                      fontWeight: "500",
                    }}
                  >
                    {hubs.map((hub) => (
                      <option value={hub.id} key={hub.id}>
                        {hub.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(400px, 1fr))",
                    gap: "24px",
                  }}
                >
                  <div>
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        marginBottom: "12px",
                        fontSize: "12px",
                        fontWeight: "600",
                        fontFamily: "var(--font-mono)",
                        color: "var(--muted)",
                      }}
                    >
                      <span>DANH SÁCH XE ({vehicles.length})</span>
                    </div>
                    <VehicleTable
                      vehicles={vehicles}
                      onMaintenance={requestVehicleMaintenance}
                      busyKey={busyKey}
                    />
                  </div>
                  <div>
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "center",
                        marginBottom: "12px",
                        fontSize: "12px",
                        fontWeight: "600",
                        fontFamily: "var(--font-mono)",
                        color: "var(--muted)",
                      }}
                    >
                      <span>VỊ TRÍ CHỖ ĐỖ ({parking?.spaces.length ?? 0})</span>
                    </div>
                    <SpaceTable
                      spaces={parking?.spaces ?? []}
                      onMaintenance={requestSpaceMaintenance}
                      busyKey={busyKey}
                    />
                  </div>
                </div>
              </section>
            )}
          </section>
        )}

        {/* Maintenance Confirmation Dialog */}
        <ConfirmDialog
          open={maintenanceModal !== null}
          title={
            maintenanceModal?.type === "vehicle"
              ? `Chuyển trạng thái xe ${maintenanceModal.vehicle.id}`
              : `Khóa / Mở vị trí ${maintenanceModal?.spaceId}`
          }
          description={
            maintenanceModal?.type === "vehicle"
              ? `Xác nhận chuyển trạng thái xe sang "${maintenanceModal.nextStatus}". Vui lòng nhập lý do/ghi chú kỹ thuật bên dưới:`
              : `Xác nhận cập nhật vị trí chỗ đỗ sang "${maintenanceModal?.nextStatus}". Nhập lý do thực hiện:`
          }
          confirmLabel="Lưu trạng thái"
          onCancel={() => setMaintenanceModal(null)}
          onConfirm={() => void submitMaintenanceModal()}
          busy={Boolean(busyKey)}
        >
          <div className="p4-field" style={{ marginTop: "12px" }}>
            <label>GHI CHÚ / LÝ DO BẢO TRÌ</label>
            <input
              type="text"
              value={maintenanceNote}
              onChange={(e) => setMaintenanceNote(e.target.value)}
              placeholder="Nhập ghi chú kỹ thuật..."
              autoFocus
            />
          </div>
        </ConfirmDialog>

        {/* Toast Alert */}
        <ToastAlert message={toast} onClose={() => setToast("")} />

        <footer className="footer">
          <span>© 2026 SMART E-MOBILITY HUB · ĐHQG-HCM</span>
          <span>
            P1 MOBILITY CORE <i /> P4 OPERATIONS CONTROL &amp; WHAT-IF SIMULATION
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
        <span>
          <IconBike size={28} />
        </span>
        <strong>Chưa có xe khả dụng</strong>
        <small>
          {student
            ? "Trạm hiện không có xe đủ điều kiện (Available và mức pin trên 25%)."
            : "Không tìm thấy phương tiện tại trạm này."}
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
            <th>MỨC PIN</th>
            <th>TRẠNG THÁI</th>
            {!student && <th>THAO TÁC</th>}
          </tr>
        </thead>
        <tbody>
          {vehicles.map((vehicle) => (
            <tr key={vehicle.id}>
              <td>
                <span className="vehicle-icon">
                  {vehicle.type === "BIKE" ? <IconBike size={18} /> : <IconZap size={18} />}
                </span>
                <span className="vehicle-name">
                  <strong>{vehicle.id}</strong>
                  <small>
                    {vehicle.type === "BIKE" ? "Xe đạp điện" : "Xe máy điện"}
                    {vehicle.parking_space_id
                      ? ` · Ô ${vehicle.parking_space_id.split("-").pop() || vehicle.parking_space_id}`
                      : ""}
                  </small>
                </span>
              </td>
              <td>
                <span className={`battery ${vehicle.low_battery ? "low" : ""}`}>
                  <IconBattery percent={vehicle.battery_percent} isLow={vehicle.low_battery} size={20} />
                  <span>{vehicle.battery_percent}%</span>
                </span>
              </td>
              <td>
                <span
                  className={`status-pill ${
                    vehicle.status === "Available"
                      ? "good"
                      : vehicle.status === "Maintenance"
                        ? "muted"
                        : "warn"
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
                    <span style={{ color: "var(--muted-light)" }}>—</span>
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
      <table className="data-table">
        <thead>
          <tr>
            <th>VỊ TRÍ Ô</th>
            <th>TRẠNG THÁI</th>
            <th>THAO TÁC</th>
          </tr>
        </thead>
        <tbody>
          {spaces.map((space) => (
            <tr key={space.id}>
              <td>
                <span className="space-icon">
                  <IconParking size={16} />
                </span>
                <span className="vehicle-name">
                  <strong>Ô {space.id ? (space.id.split("-").pop() || space.id) : "—"}</strong>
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
                        : "warn"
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
                        : "Khóa bảo trì"}
                  </button>
                ) : (
                  <span style={{ color: "var(--muted-light)" }}>—</span>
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
  if (!response) {
    return (
      <div className="empty-state">
        <span>
          <IconParking size={28} />
        </span>
        <strong>Không có dữ liệu chỗ đỗ</strong>
        <small>Vui lòng làm mới hoặc chọn trạm Hub khác.</small>
      </div>
    );
  }

  const legend = ["Available", "Reserved", "Occupied", "Unavailable"] as const;

  return (
    <div className="parking-layout">
      <div className="parking-map">
        <div className="parking-map-header">
          <span>
            ZONE A <b>· SƠ ĐỒ ĐỖ XE &amp; CỔNG SẠC</b>
          </span>
          <span className="map-live">
            <span className="live-dot" style={{ width: "6px", height: "6px" }} />
            TRỰC TIẾP
          </span>
        </div>
        <div className="parking-spaces">
          {response.spaces.map((space) => {
            const st = space.status.toLowerCase();
            return (
              <div
                key={space.id}
                className={`parking-space ${st}`}
                title={`Vị trí ${space.id}: ${space.status} (${space.kind})`}
              >
                <small>{space.id ? (space.id.split("-").pop() || space.id) : "—"}</small>
                <strong>
                  {space.status === "Occupied" ? (
                    <IconZap size={14} />
                  ) : space.status === "Reserved" ? (
                    <IconClock size={14} />
                  ) : space.status === "Unavailable" ? (
                    <IconWrench size={14} />
                  ) : (
                    "•"
                  )}
                </strong>
              </div>
            );
          })}
        </div>
        <div className="parking-map-footer">
          <span>← LỐI VÀO TRẠM</span>
          <span>TRẠM {response.hub_id.replace("HUB_", "")}</span>
        </div>
      </div>
      <div className="parking-legend">
        <span className="section-kicker">TRẠNG THÁI Ô ĐỖ</span>
        {legend.map((state) => (
          <div className="legend-row" key={state}>
            <i className={`legend-square ${state.toLowerCase()}`} />
            <span>
              {state === "Available"
                ? "Còn trống"
                : state === "Reserved"
                  ? "Đã đặt chỗ"
                  : state === "Occupied"
                    ? "Đang sử dụng"
                    : "Đang bảo trì"}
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
