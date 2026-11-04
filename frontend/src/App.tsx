import { useCallback, useEffect, useMemo, useState } from "react";
import { Hub, mobilityApi, ParkingResponse, Vehicle } from "./api";

type Role = "student" | "operator";
type StudentTab = "vehicles" | "parking";

function App() {
  const [role, setRole] = useState<Role>("student");
  const [tab, setTab] = useState<StudentTab>("vehicles");
  const [hubs, setHubs] = useState<Hub[]>([]);
  const [selectedHubId, setSelectedHubId] = useState("");
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [parking, setParking] = useState<ParkingResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyKey, setBusyKey] = useState("");
  const [error, setError] = useState("");

  const selectedHub = useMemo(
    () => hubs.find((hub) => hub.id === selectedHubId) ?? hubs[0],
    [hubs, selectedHubId],
  );

  const loadHubData = useCallback(async () => {
    const hubId = selectedHub?.id;
    if (!hubId) return;
    setLoading(true);
    setError("");
    try {
      const [hub, vehicleRows, parkingRows] = await Promise.all([
        mobilityApi.hub(hubId),
        mobilityApi.vehicles(hubId, role === "student"),
        mobilityApi.parking(hubId),
      ]);
      setHubs((current) => current.map((item) => item.id === hubId ? hub : item));
      setVehicles(vehicleRows);
      setParking(parkingRows);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tải dữ liệu Hub.");
    } finally {
      setLoading(false);
    }
  }, [role, selectedHub?.id]);

  useEffect(() => {
    mobilityApi.hubs()
      .then((rows) => {
        setHubs(rows);
        if (rows.length) setSelectedHubId((current) => current || rows[0].id);
        setError("");
      })
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "Không thể kết nối API."))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selectedHub) void loadHubData();
  }, [selectedHub?.id, role, loadHubData]);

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

  const allVehicles = vehicles;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#top" aria-label="Mobility Hub home">
          <span className="brand-mark"><span /></span>
          <span className="brand-text">mobility<span>hub</span></span>
        </a>
        <div className="side-label">WORKSPACE</div>
        <button className={`side-link ${role === "student" ? "active" : ""}`} onClick={() => setRole("student")}>
          <span className="side-icon">⌕</span> Khám phá
        </button>
        <button className={`side-link ${role === "operator" ? "active" : ""}`} onClick={() => setRole("operator")}>
          <span className="side-icon">▦</span> Vận hành
        </button>
        <div className="sidebar-bottom">
          <div className="campus-card">
            <div className="campus-icon">⌖</div>
            <div><strong>ĐHQG TP.HCM</strong><small>Mạng lưới di chuyển xanh</small></div>
          </div>
          <div className="profile-row"><div className="avatar">{role === "student" ? "SV" : "OP"}</div><div><strong>{role === "student" ? "Sinh viên" : "Operator"}</strong><small>{role === "student" ? "Thành viên campus" : "Điều phối viên"}</small></div><span className="more">···</span></div>
        </div>
      </aside>

      <main className="main-area" id="top">
        <header className="topbar">
          <div className="breadcrumb"><span>VNU-HCM</span><b>/</b><strong>{role === "student" ? "Mobility" : "Operations"}</strong></div>
          <div className="top-actions"><span className="live-dot" /> Dữ liệu trực tiếp <span className="top-divider" /><button className="icon-button" aria-label="Thông báo">♧<i /></button></div>
        </header>

        {error && <div className="notice error"><span>!</span><div><strong>Không thể hoàn tất yêu cầu</strong><small>{error} Kiểm tra API tại <code>127.0.0.1:8000</code>.</small></div><button onClick={() => void loadHubData()}>Thử lại</button></div>}

        {role === "student" ? (
          <section className="page-content">
            <div className="welcome-row"><div><div className="eyebrow"><span className="eyebrow-line" /> DI CHUYỂN XANH, DỄ DÀNG HƠN</div><h1>Tìm chuyến đi<br /><em>tiếp theo của bạn.</em></h1><p>Chọn một Hub để xem xe điện và tình trạng chỗ đỗ trong khuôn viên.</p></div><div className="welcome-art"><div className="art-sun" /><div className="art-ring ring-one" /><div className="art-ring ring-two" /><div className="art-pin">↗</div><div className="art-caption">VNU<br /><b>GREEN ROUTE</b></div></div></div>

            <div className="section-heading"><div><span className="section-kicker">MẠNG LƯỚI</span><h2>Chọn điểm đến</h2></div><span className="hub-count">{hubs.length} HUB ĐANG HOẠT ĐỘNG</span></div>
            <div className="hub-grid">
              {hubs.map((hub, index) => <button className={`hub-card ${selectedHub?.id === hub.id ? "selected" : ""}`} key={hub.id} onClick={() => setSelectedHubId(hub.id)}>
                <span className="hub-number">0{index + 1}</span><span className="hub-card-icon">{index === 0 ? "↗" : "⌂"}</span>
                <span className="hub-card-name">{hub.name}</span><span className="hub-card-address">{hub.address}</span>
                <span className="hub-card-bottom"><span><i className="green-dot" /> {hub.spaces_available_for_return} chỗ đỗ trống</span><b>→</b></span>
              </button>)}
              {!hubs.length && !loading && <div className="empty-card">Chưa có Hub để hiển thị.</div>}
            </div>

            {selectedHub && <>
              <div className="selected-hub-row"><div><span className="section-kicker">HUB ĐANG CHỌN</span><h2>{selectedHub.name}<span className="active-pill">● Đang hoạt động</span></h2></div><button className="outline-button" onClick={() => void loadHubData()}>↻ <span>Làm mới</span></button></div>
              <div className="student-stats">
                <div className="student-stat"><span className="stat-symbol lime">↗</span><div><small>Xe khả dụng</small><strong>{vehicles.length.toString().padStart(2, "0")}</strong></div><span className="stat-note">Sẵn sàng di chuyển</span></div>
                <div className="student-stat"><span className="stat-symbol peach">▤</span><div><small>Chỗ nhận xe</small><strong>{selectedHub.spaces_available_for_return.toString().padStart(2, "0")}</strong></div><span className="stat-note">Còn trống tại Hub</span></div>
                <div className="student-stat"><span className="stat-symbol blue">⌖</span><div><small>Mức sử dụng Hub</small><strong>{selectedHub.effective_utilization_percent == null ? "N/A" : `${selectedHub.effective_utilization_percent}%`}</strong></div><span className="stat-note">Đã gồm chỗ đặt trước</span></div>
              </div>

              <div className="content-panel student-panel">
                <div className="panel-heading"><div><span className="section-kicker">TÀI NGUYÊN HUB</span><h2>{tab === "vehicles" ? "Xe khả dụng" : "Sơ đồ chỗ đỗ"}</h2></div><div className="tab-switch"><button className={tab === "vehicles" ? "current" : ""} onClick={() => setTab("vehicles")}>Xe điện</button><button className={tab === "parking" ? "current" : ""} onClick={() => setTab("parking")}>Chỗ đỗ</button></div></div>
                {loading ? <div className="loading-state"><span className="spinner" /> Đang tải dữ liệu Hub…</div> : tab === "vehicles" ? <VehicleTable vehicles={vehicles} student /> : <ParkingGrid response={parking} />}
              </div>
            </>}
          </section>
        ) : (
          <section className="page-content operator-content">
            <div className="operator-title-row"><div><div className="eyebrow"><span className="eyebrow-line" /> CONTROL CENTER / P1 MOBILITY</div><h1>Toàn cảnh <em>vận hành.</em></h1><p>Theo dõi sức chứa và quản lý tình trạng tài nguyên tại các Hub.</p></div><div className="date-chip"><span>◷</span> NETWORK STATUS <b><i className={hubs.some((hub) => hub.capacity_warning) ? "orange-dot" : "green-dot"} /> {hubs.some((hub) => hub.capacity_warning) ? "ATTENTION" : "NORMAL"}</b></div></div>
            <div className="dashboard-summary">
              <div className="summary-card dark-card"><span className="summary-label">HUB ĐANG VẬN HÀNH</span><div className="summary-value">{hubs.length}<span> / {hubs.length}</span></div><div className="summary-foot"><i className="green-dot" /> Tất cả Hub đang hoạt động</div><span className="summary-watermark">⌖</span></div>
              <div className="summary-card"><span className="summary-label">XE KHẢ DỤNG</span><div className="summary-value">{vehicles.filter((vehicle) => vehicle.status === "Available" && vehicle.battery_percent > 25).length}<span> xe</span></div><div className="summary-foot">Trong Hub đang chọn</div><span className="summary-glyph green">↗</span></div>
              <div className="summary-card"><span className="summary-label">CHỖ ĐỖ CÒN TRỐNG</span><div className="summary-value">{hubs.reduce((n, hub) => n + hub.spaces_available_for_return, 0)}<span> chỗ</span></div><div className="summary-foot">Toàn mạng lưới</div><span className="summary-glyph orange">▤</span></div>
              <div className={`summary-card ${hubs.some((hub) => hub.capacity_warning) ? "warning-card" : ""}`}><span className="summary-label">CẢNH BÁO SỨC CHỨA</span><div className="summary-value">{hubs.filter((hub) => hub.capacity_warning).length.toString().padStart(2, "0")}<span> Hub</span></div><div className="summary-foot">Ngưỡng cảnh báo ≥ 80%</div><span className="summary-glyph red">!</span></div>
            </div>

            <div className="operator-grid">
              <section className="content-panel capacity-panel"><div className="panel-heading"><div><span className="section-kicker">NETWORK OVERVIEW</span><h2>Sức chứa các Hub</h2></div><span className="unit-label">EFFECTIVE UTILIZATION</span></div>
                <div className="hub-capacity-list">{hubs.map((hub) => <button key={hub.id} className={`capacity-row ${selectedHub?.id === hub.id ? "chosen" : ""}`} onClick={() => setSelectedHubId(hub.id)}><span className="capacity-hub-icon">⌖</span><span className="capacity-name"><strong>{hub.name}</strong><small>{hub.id} · {hub.usable_capacity} chỗ khả dụng</small></span><span className="capacity-bar"><i className={hub.capacity_warning ? "hot" : ""} style={{ width: `${Math.min(hub.effective_utilization_percent ?? 0, 100)}%` }} /></span><span className="capacity-percent">{hub.effective_utilization_percent == null ? "N/A" : `${hub.effective_utilization_percent}%`}</span><span className={`capacity-state ${hub.capacity_warning ? "warning" : "normal"}`}>{hub.capacity_warning ? "Cảnh báo" : hub.usable_capacity ? "Bình thường" : "Ngưng nhận"}</span></button>)}</div>
                {selectedHub && <div className="capacity-detail"><div><span>OCCUPIED <b>{selectedHub.occupied}</b></span><span>RESERVED <b>{selectedHub.reserved}</b></span><span>TRỐNG <b>{selectedHub.spaces_available_for_return}</b></span></div><div className="physical-line"><span>Physical occupancy</span><strong>{selectedHub.physical_occupancy_percent == null ? "N/A" : `${selectedHub.physical_occupancy_percent}%`}</strong></div></div>}
              </section>
              <section className="content-panel alerts-panel"><div className="panel-heading"><div><span className="section-kicker">CẦN CHÚ Ý</span><h2>Tình trạng mạng</h2></div><span className="alert-count">{hubs.filter((hub) => hub.capacity_warning).length}</span></div>
                {hubs.some((hub) => hub.capacity_warning) ? hubs.filter((hub) => hub.capacity_warning).map((hub) => <button className="alert-item" key={hub.id} onClick={() => setSelectedHubId(hub.id)}><span className="alert-mark">!</span><span><strong>{hub.name} gần đầy</strong><small>Mức sử dụng {hub.effective_utilization_percent}% · Ngưỡng 80%</small></span><b>→</b></button>) : <div className="all-clear"><span>✓</span><strong>Mạng lưới ổn định</strong><small>Chưa có Hub vượt ngưỡng cảnh báo.</small></div>}
                <div className="legend"><span><i className="green-dot" /> Bình thường</span><span><i className="orange-dot" /> Cần theo dõi</span></div>
              </section>
            </div>

            {selectedHub && <section className="content-panel resource-panel"><div className="panel-heading"><div><span className="section-kicker">RESOURCE MANAGEMENT</span><h2>{selectedHub.name}<span className="resource-subtitle">Xe và hạ tầng chỗ đỗ</span></h2></div><select className="hub-select" value={selectedHub.id} onChange={(e) => setSelectedHubId(e.target.value)} aria-label="Chọn Hub">{hubs.map((hub) => <option value={hub.id} key={hub.id}>{hub.name}</option>)}</select></div>
              <div className="resource-columns"><div><div className="table-title"><strong>PHƯƠNG TIỆN</strong><span>{allVehicles.length} tài nguyên</span></div><VehicleTable vehicles={allVehicles} onMaintenance={updateVehicle} busyKey={busyKey} /></div><div><div className="table-title"><strong>CHỖ ĐỖ</strong><span>{parking?.spaces.length ?? 0} vị trí</span></div><SpaceTable spaces={parking?.spaces ?? []} onMaintenance={updateSpace} busyKey={busyKey} /></div></div>
            </section>}
          </section>
        )}
        <footer className="footer"><span>© 2026 SMART E-MOBILITY HUB</span><span>VNU-HCM <i /> P1 · MOBILITY</span></footer>
      </main>
    </div>
  );
}

function VehicleTable({ vehicles, student = false, onMaintenance, busyKey = "" }: { vehicles: Vehicle[]; student?: boolean; onMaintenance?: (vehicle: Vehicle) => void; busyKey?: string }) {
  if (!vehicles.length) return <div className="empty-state"><span>⌕</span><strong>Chưa có xe phù hợp</strong><small>{student ? "Hub hiện không có xe đủ điều kiện (Available và pin trên 25%)." : "Không tìm thấy phương tiện tại Hub này."}</small></div>;
  return <div className="table-scroll"><table className="data-table"><thead><tr><th>PHƯƠNG TIỆN</th><th>PIN</th><th>TRẠNG THÁI</th>{!student && <th>THAO TÁC</th>}</tr></thead><tbody>{vehicles.map((vehicle) => <tr key={vehicle.id}><td><span className="vehicle-icon">{vehicle.type === "BIKE" ? "♧" : "⚡"}</span><span className="vehicle-name"><strong>{vehicle.id}</strong><small>{vehicle.type === "BIKE" ? "Xe đạp điện" : "Xe máy điện"}{vehicle.parking_space_id ? ` · ${vehicle.parking_space_id.split("-").at(-1)}` : ""}</small></span></td><td><span className={`battery ${vehicle.low_battery ? "low" : ""}`}><span className="battery-shell"><i style={{ width: `${vehicle.battery_percent}%` }} /></span>{vehicle.battery_percent}%</span></td><td><span className={`status-pill ${vehicle.status === "Available" ? "good" : vehicle.status === "Maintenance" ? "muted" : "neutral"}`}><i />{vehicle.status}</span></td>{!student && <td>{onMaintenance && (vehicle.status === "Available" || vehicle.status === "Maintenance") ? <button className={`maintenance-button ${vehicle.status === "Maintenance" ? "restore" : ""}`} disabled={busyKey === vehicle.id} onClick={() => onMaintenance(vehicle)}>{busyKey === vehicle.id ? "Đang lưu…" : vehicle.status === "Maintenance" ? "Khôi phục" : "Bảo trì"}</button> : <span className="no-action">—</span>}</td>}</tr>)}</tbody></table></div>;
}

function SpaceTable({ spaces, onMaintenance, busyKey }: { spaces: ParkingResponse["spaces"]; onMaintenance: (id: string, status: string) => void; busyKey: string }) {
  return <div className="table-scroll"><table className="data-table space-table"><thead><tr><th>VỊ TRÍ</th><th>TRẠNG THÁI</th><th>THAO TÁC</th></tr></thead><tbody>{spaces.map((space) => <tr key={space.id}><td><span className="space-icon">▦</span><span className="vehicle-name"><strong>{space.id.split("-").at(-1)}</strong><small>{space.kind}</small></span></td><td><span className={`status-pill ${space.status === "Available" ? "good" : space.status === "Unavailable" ? "muted" : "neutral"}`}><i />{space.status}</span></td><td>{(space.status === "Available" || space.status === "Unavailable") ? <button className={`maintenance-button ${space.status === "Unavailable" ? "restore" : ""}`} disabled={busyKey === space.id} onClick={() => onMaintenance(space.id, space.status)}>{busyKey === space.id ? "Đang lưu…" : space.status === "Unavailable" ? "Mở lại" : "Bảo trì"}</button> : <span className="no-action">—</span>}</td></tr>)}</tbody></table></div>;
}

function ParkingGrid({ response }: { response: ParkingResponse | null }) {
  if (!response) return <div className="empty-state">Không có dữ liệu chỗ đỗ.</div>;
  const legend = ["Available", "Reserved", "Occupied", "Unavailable"] as const;
  return <div className="parking-layout"><div className="parking-map"><div className="parking-map-header"><span>ZONE A <b>· TẦNG TRỆT</b></span><span className="map-live"><i className="green-dot" /> LIVE</span></div><div className="parking-spaces">{response.spaces.map((space) => <div key={space.id} className={`parking-space ${space.status.toLowerCase()}`} title={`${space.id}: ${space.status}`}><small>{space.id.split("-").at(-1)}</small><strong>{space.status === "Occupied" ? "⚡" : space.status === "Reserved" ? "◷" : space.status === "Unavailable" ? "×" : "·"}</strong></div>)}</div><div className="parking-map-footer"><span>← LỐI VÀO</span><span>HUB {response.hub_id.replace("HUB_", "")}</span></div></div><div className="parking-legend"><span className="section-kicker">TÌNH TRẠNG CHỖ ĐỖ</span>{legend.map((state) => <div className="legend-row" key={state}><i className={`legend-square ${state.toLowerCase()}`} /><span>{state === "Available" ? "Còn trống" : state === "Reserved" ? "Đã giữ chỗ" : state === "Occupied" ? "Đang sử dụng" : "Bảo trì"}</span><strong>{response.counts[state] ?? 0}</strong></div>)}<div className="legend-total"><span>Chỗ nhận xe còn trống</span><strong>{response.capacity.spaces_available_for_return}</strong></div></div></div>;
}

export default App;
