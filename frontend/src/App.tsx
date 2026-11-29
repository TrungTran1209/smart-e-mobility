import Login from "./student/Login";
import Brand from "./shared/Brand";
import { useCallback, useEffect, useState } from "react";
import { api, errorMessage } from "./shared/api";
import type { Booking, Clock, Hub, Rental, User } from "./shared/api";
import { useAction, useResource } from "./shared/hooks";
import type { Notify } from "./shared/hooks";
import type { PageProps } from "./shared/view";
import { Button, ErrorState, Icon, Loading, Modal, Notice } from "./shared/ui";
import { DemoLab } from "./shared/DemoLab";
import Explore from "./student/Explore";
import Journeys from "./student/Journeys";
import Charging from "./student/Charging";
import Operations, { AuditPage } from "./operator/Dashboard";
import Incidents from "./operator/Incidents";
import Plans from "./operator/Plans";
import Users from "./operator/Users";
import Simulation from "./simulation/Simulation";

const studentNav = [
  { id: "explore", name: "Khám phá Hub", icon: "pin" },
  { id: "journeys", name: "Chuyến đi của tôi", icon: "bike" },
  { id: "charging", name: "Đỗ xe & sạc", icon: "bolt" },
];
const staffNav = [
  { id: "overview", name: "Tổng quan", icon: "chart" },
  { id: "explore", name: "Hub & xe", icon: "pin" },
  { id: "charging", name: "Điều phối sạc", icon: "bolt" },
  { id: "incidents", name: "Sự cố", icon: "alert" },
  { id: "plans", name: "Điều chuyển xe", icon: "arrows" },
  { id: "users", name: "Người dùng", icon: "shield" },
  { id: "simulation", name: "What-if", icon: "lab" },
  { id: "audit", name: "Nhật ký", icon: "file" },
];
const roleNames = {
  STUDENT: "Sinh viên",
  OPERATOR: "Điều phối viên",
  SUPERVISOR: "Giám sát vận hành",
};
const views: Record<string, (props: PageProps) => JSX.Element> = {
  explore: Explore,
  journeys: Journeys,
  charging: Charging,
  overview: Operations,
  incidents: Incidents,
  plans: Plans,
  users: Users,
  simulation: Simulation,
  audit: AuditPage,
};

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [initializing, setInitializing] = useState(true);
  const [authError, setAuthError] = useState("");
  const [revision, setRevision] = useState(0);
  const [clock, setClock] = useState<Clock | null>(null);
  const [clockError, setClockError] = useState("");
  const [page, setPage] = useState(location.hash.slice(1));
  const [menu, setMenu] = useState(false);
  const [lab, setLab] = useState(false);
  const [account, setAccount] = useState(false);
  const [cmdOpen, setCmdOpen] = useState(false);
  const [cmdQuery, setCmdQuery] = useState("");
  const [theme, setTheme] = useState<"light" | "dark">(() =>
    localStorage.getItem("campus-theme") === "dark" ? "dark" : "light",
  );
  const [toast, setToast] = useState<{ message: string; tone: string } | null>(null);
  const refresh = useCallback(() => setRevision((n) => n + 1), []);
  const notify: Notify = (message, tone = "success") => setToast({ message, tone });
  const { busy, run } = useAction(notify, refresh);
  const hubs = useResource<Hub[]>(user ? "/mobility/hubs" : null, revision);
  const studentBookings = useResource<Booking[]>(
    user?.role === "STUDENT" ? "/reservations/vehicles?status=RESERVED" : null,
    revision,
  );
  const studentRentals = useResource<Rental[]>(
    user?.role === "STUDENT" ? "/rental-sessions" : null,
    revision,
  );
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("campus-theme", theme);
  }, [theme]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen((v) => !v);
        setCmdQuery("");
      } else if (e.key === "Escape") {
        setCmdOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  useEffect(() => {
    api<User>("/auth/me")
      .then(setUser)
      .catch((error) => {
        if (error.status !== 401) setAuthError(errorMessage(error));
      })
      .finally(() => setInitializing(false));
  }, []);
  useEffect(() => {
    const expired = () => {
      setUser(null);
      setLab(false);
    };
    window.addEventListener("campus-session-expired", expired);
    return () => window.removeEventListener("campus-session-expired", expired);
  }, []);
  useEffect(() => {
    const handle = () => setPage(location.hash.slice(1));
    window.addEventListener("hashchange", handle);
    return () => window.removeEventListener("hashchange", handle);
  }, []);
  useEffect(() => {
    if (!user) return;
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible" && !busy) refresh();
    }, 20000);
    return () => clearInterval(timer);
  }, [user, busy, refresh]);
  useEffect(() => {
    if (!user) return;
    let live = true;
    fetch("/health", { credentials: "include" })
      .then(async (response) => {
        if (!response.ok) throw new Error("Chưa kết nối được máy chủ.");
        const health = await response.json();
        let value: Clock = {
          current_time: health.campus_time,
          offset_minutes: 0,
          demo_enabled: health.demo_enabled,
        };
        if (user.role !== "STUDENT" && health.demo_enabled) value = await api<Clock>("/demo/clock");
        if (live) {
          setClock(value);
          setClockError("");
        }
      })
      .catch((error) => {
        if (live) setClockError(errorMessage(error));
      });
    return () => {
      live = false;
    };
  }, [user, revision]);
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), toast.tone === "error" ? 8000 : 5000);
    return () => clearTimeout(timer);
  }, [toast]);
  const go = (id: string) => {
    location.hash = id;
    setPage(id);
    setMenu(false);
    window.scrollTo({
      top: 0,
      behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
    });
  };
  if (initializing)
    return (
      <div className="full-loading">
        <Brand />
        <Loading />
      </div>
    );
  if (!user)
    return (
      <Login
        initialError={authError}
        done={(value) => {
          setUser(value);
          setAuthError("");
          go(value.role === "STUDENT" ? "explore" : "overview");
          refresh();
        }}
      />
    );
  const navigation = user.role === "STUDENT" ? studentNav : staffNav;
  const current = navigation.find((n) => n.id === page) ?? navigation[0];
  const View = views[current.id];
  const props: PageProps | null =
    hubs.data && clock ? { user, hubs: hubs.data, clock, revision, busy, run, refresh, go } : null;
  const activeRental =
    user.role === "STUDENT"
      ? (studentRentals.data?.find((r) => r.status === "ACTIVE") ?? null)
      : null;
  const pendingBooking =
    user.role === "STUDENT" && !activeRental
      ? (studentBookings.data?.find((b) => b.status === "RESERVED") ?? null)
      : null;
  const nowMs = clock ? new Date(clock.current_time).getTime() : Date.now();
  const pendingMinutesLeft = pendingBooking
    ? Math.max(0, Math.ceil((new Date(pendingBooking.pickup_deadline).getTime() - nowMs) / 60000))
    : null;
  const activeElapsedMin = activeRental
    ? Math.max(0, Math.floor((nowMs - new Date(activeRental.started_at).getTime()) / 60000))
    : null;
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Chuyển đến nội dung chính
      </a>
      <aside className={`sidebar ${menu ? "open" : ""}`}>
        <Brand />
        <div className="workspace-label">
          {user.role === "STUDENT" ? "KHÔNG GIAN SINH VIÊN" : "KHÔNG GIAN VẬN HÀNH"}
        </div>
        <nav aria-label="Điều hướng chính">
          {navigation.map((item) => (
            <button
              key={item.id}
              className={current.id === item.id ? "active" : ""}
              aria-current={current.id === item.id ? "page" : undefined}
              onClick={() => go(item.id)}
            >
              <Icon name={item.icon} />
              <span>{item.name}</span>
              {current.id === item.id && <i />}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          {user.role !== "STUDENT" && clock?.demo_enabled && (
            <button
              className="lab-button"
              onClick={() => {
                setLab(true);
                setMenu(false);
              }}
            >
              <Icon name="lab" />
              Demo Lab<span>DEMO</span>
            </button>
          )}
          <button className="profile-button" onClick={() => setAccount(true)}>
            <span className="avatar">{user.name.split(" ").at(-1)?.slice(0, 1)}</span>
            <span>
              <strong>{user.name}</strong>
              <small>{roleNames[user.role]}</small>
            </span>
            <Icon name="shield" size={17} />
          </button>
        </div>
      </aside>
      {menu && (
        <button
          className="sidebar-backdrop"
          aria-label="Đóng menu"
          onClick={() => setMenu(false)}
        />
      )}
      <div className="main-shell">
        <header className="topbar">
          <button
            className="icon-button mobile-menu"
            aria-label="Mở menu"
            aria-expanded={menu}
            onClick={() => setMenu(!menu)}
          >
            <Icon name="menu" />
          </button>
          <div className="breadcrumb">
            <strong>{current.name}</strong>
          </div>
          <div className="topbar-right">
            <button
              className="cmd-trigger"
              type="button"
              onClick={() => {
                setCmdOpen(true);
                setCmdQuery("");
              }}
              aria-label="Tìm nhanh (Ctrl+K)"
            >
              <Icon name="search" size={15} />
              <span>Tìm nhanh…</span>
              <kbd>Ctrl K</kbd>
            </button>
            <button
              className="theme-toggle"
              type="button"
              aria-label="Làm mới dữ liệu"
              title="Làm mới dữ liệu"
              onClick={refresh}
            >
              <Icon name="refresh" size={16} />
            </button>
            <button
              className="theme-toggle"
              type="button"
              aria-label={theme === "dark" ? "Chế độ sáng" : "Chế độ tối"}
              title={theme === "dark" ? "Chế độ sáng" : "Chế độ tối"}
              onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
            >
              <Icon name={theme === "dark" ? "sun" : "moon"} size={16} />
            </button>
            {clock && (
              <span className="clock-chip" title="Thời gian hệ thống">
                <Icon name="clock" size={15} />
                {new Date(clock.current_time).toLocaleTimeString("vi-VN", {
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </span>
            )}
            <button
              className="avatar small-avatar"
              aria-label="Xem tài khoản"
              onClick={() => setAccount(true)}
            >
              {user.name.split(" ").at(-1)?.slice(0, 1)}
            </button>
          </div>
        </header>
        {user.role === "STUDENT" && (activeRental || pendingBooking) && (
          <div
            className={`live-trip-bar ${pendingMinutesLeft !== null && pendingMinutesLeft <= 5 ? "urgent" : ""}`}
          >
            <div className="live-trip-info">
              <span className="live-trip-dot" />
              {activeRental ? (
                <span>
                  Đang đi xe <strong className="mono">{activeRental.vehicle_id}</strong> · đã đi{" "}
                  <strong>{activeElapsedMin} phút</strong>
                </span>
              ) : (
                pendingBooking && (
                  <span>
                    Đang giữ xe <strong className="mono">{pendingBooking.vehicle_id}</strong> tại{" "}
                    <strong>
                      {hubs.data?.find((h) => h.id === pendingBooking.hub_id)?.name ??
                        pendingBooking.hub_id}
                    </strong>{" "}
                    · còn <strong>{pendingMinutesLeft} phút</strong> để nhận xe
                  </span>
                )
              )}
            </div>
            {current.id !== "journeys" && (
              <Button variant="secondary" onClick={() => go("journeys")}>
                Mở Chuyến đi
                <Icon name="arrow" size={15} />
              </Button>
            )}
          </div>
        )}
        <main id="main-content" tabIndex={-1}>
          {hubs.loading || (!clock && !clockError) ? (
            <Loading />
          ) : hubs.error || clockError ? (
            <ErrorState error={hubs.error || clockError} retry={refresh} />
          ) : (
            props && <View {...props} />
          )}
        </main>
        <footer className="app-footer">
          <span>Campus Move · Smart E-Mobility Hub</span>
          <span>Đồ án Công nghệ phần mềm · Bản demo học tập</span>
        </footer>
      </div>
      {user.role === "STUDENT" && (
        <nav className="mobile-bottom-nav" aria-label="Điều hướng nhanh">
          {studentNav.map((item) => (
            <button
              key={item.id}
              className={current.id === item.id ? "active" : ""}
              onClick={() => go(item.id)}
            >
              <Icon name={item.icon} size={21} />
              <span>{item.name}</span>
            </button>
          ))}
        </nav>
      )}
      {toast && (
        <div className={`toast ${toast.tone}`} role={toast.tone === "error" ? "alert" : "status"}>
          <Icon name={toast.tone === "error" ? "alert" : "check"} />
          <span>{toast.message}</span>
          <button
            className="icon-button"
            aria-label="Đóng thông báo"
            onClick={() => setToast(null)}
          >
            <Icon name="close" size={17} />
          </button>
        </div>
      )}
      {lab && props && <DemoLab {...props} close={() => setLab(false)} />}
      {cmdOpen && (
        <div className="cmd-overlay" onClick={() => setCmdOpen(false)}>
          <div className="cmd-box" onClick={(e) => e.stopPropagation()}>
            <div className="cmd-head">
              <Icon name="search" size={18} />
              <input
                autoFocus
                placeholder="Chuyển trang hoặc thao tác nhanh…"
                value={cmdQuery}
                onChange={(e) => setCmdQuery(e.target.value)}
              />
              <button className="icon-button" aria-label="Đóng" onClick={() => setCmdOpen(false)}>
                <Icon name="close" size={16} />
              </button>
            </div>
            <div className="cmd-list">
              <div className="cmd-section">Điều hướng</div>
              {navigation
                .filter((item) => item.name.toLowerCase().includes(cmdQuery.toLowerCase()))
                .map((item) => (
                  <button
                    key={item.id}
                    className="cmd-item"
                    onClick={() => {
                      go(item.id);
                      setCmdOpen(false);
                    }}
                  >
                    <span className="cmd-item-left">
                      <Icon name={item.icon} size={17} />
                      <span>{item.name}</span>
                    </span>
                    <Icon name="arrow" size={15} />
                  </button>
                ))}
              <div className="cmd-section">Thao tác</div>
              <button
                className="cmd-item"
                onClick={() => {
                  setTheme((t) => (t === "dark" ? "light" : "dark"));
                  setCmdOpen(false);
                }}
              >
                <span className="cmd-item-left">
                  <Icon name={theme === "dark" ? "sun" : "moon"} size={17} />
                  <span>Chuyển sang giao diện {theme === "dark" ? "sáng" : "tối"}</span>
                </span>
              </button>
              <button
                className="cmd-item"
                onClick={() => {
                  refresh();
                  setCmdOpen(false);
                }}
              >
                <span className="cmd-item-left">
                  <Icon name="refresh" size={17} />
                  <span>Làm mới dữ liệu</span>
                </span>
              </button>
              {user.role !== "STUDENT" && clock?.demo_enabled && (
                <button
                  className="cmd-item"
                  onClick={() => {
                    setLab(true);
                    setCmdOpen(false);
                  }}
                >
                  <span className="cmd-item-left">
                    <Icon name="lab" size={17} />
                    <span>Mở Demo Lab</span>
                  </span>
                </button>
              )}
            </div>
          </div>
        </div>
      )}
      {account && (
        <Modal title="Tài khoản của bạn" close={() => setAccount(false)}>
          <div className="stack">
            <div className="account-card">
              <span className="avatar large-avatar">
                {user.name.split(" ").at(-1)?.slice(0, 1)}
              </span>
              <h3>{user.name}</h3>
              <p className="muted">{roleNames[user.role]}</p>
            </div>
            <dl className="detail-list">
              <dt>Email</dt>
              <dd>{user.email}</dd>
              <dt>{user.role === "STUDENT" ? "Mã số sinh viên" : "Mã nhân sự"}</dt>
              <dd>{user.student_number}</dd>
            </dl>
            <div className="modal-actions">
              <Button
                variant="secondary"
                disabled={busy}
                onClick={async () => {
                  const value = await run(() => api("/auth/logout", "POST"));
                  if (value) {
                    setUser(null);
                    setAccount(false);
                  }
                }}
              >
                <Icon name="out" />
                Đăng xuất
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
