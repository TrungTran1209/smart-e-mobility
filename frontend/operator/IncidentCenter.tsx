import { useCallback, useEffect, useState } from "react";
import {
  getCurrentActor,
  IncidentItem,
  IncidentTypeEnum,
  operationsApi,
  SeverityLevel,
} from "../src/api";
import {
  ConfirmDialog,
  formatDateTime,
  SeverityBadge,
  StatusBadge,
} from "../shared/P4Primitives";
import {
  IconAlertTriangle,
  IconCheck,
  IconClock,
  IconSearch,
  IconX,
  IconZap,
} from "../shared/Icons";

type Props = {
  initialIncidentId?: string | null;
  onClearInitialIncident?: () => void;
};

const INCIDENT_TYPES: IncidentTypeEnum[] = [
  "VEHICLE_FAILURE",
  "CHARGER_FAILURE",
  "HUB_OVER_CAPACITY",
  "VEHICLE_SHORTAGE",
  "SENSOR_DATA_ISSUE",
  "SERVICE_OUTAGE",
  "OTHER",
];

const HUB_OPTIONS = [
  "HUB_METRO",
  "HUB_LIBRARY",
  "HUB_DORM_A",
  "HUB_CAMPUS_EAST",
  "HUB_SERVICE",
];

export function IncidentCenter({ initialIncidentId, onClearInitialIncident }: Props) {
  const [incidents, setIncidents] = useState<IncidentItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(initialIncidentId ?? null);
  const [detail, setDetail] = useState<IncidentItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState("");

  const [statusFilter, setStatusFilter] = useState("OPEN");
  const [severityFilter, setSeverityFilter] = useState("ALL");
  const [hubFilter, setHubFilter] = useState("ALL");
  const [search, setSearch] = useState("");

  // Create Manual Incident Modal
  const [createOpen, setCreateOpen] = useState(false);
  const [newType, setNewType] = useState<IncidentTypeEnum>("CHARGER_FAILURE");
  const [newSeverity, setNewSeverity] = useState<SeverityLevel | "AUTO">("AUTO");
  const [newTitle, setNewTitle] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [newHub, setNewHub] = useState("HUB_METRO");
  const [newResType, setNewResType] = useState("CHARGING_POINT");
  const [newResId, setNewResId] = useState("CP-MET-03");

  // External Event Simulator Modal
  const [eventOpen, setEventOpen] = useState(false);
  const [evType, setEvType] = useState("ChargerFaultReported");
  const [evHub, setEvHub] = useState("HUB_METRO");
  const [evResType, setEvResType] = useState("CHARGING_POINT");
  const [evResId, setEvResId] = useState("CP-MET-03");
  const [evDesc, setEvDesc] = useState("Cảnh báo quá nhiệt cổng sạc CP-MET-03 từ IoT Gateway");

  // Lifecycle Action Modal / ConfirmDialog
  const [activeAction, setActiveAction] = useState<
    | null
    | "assign"
    | "mitigate"
    | "escalate"
    | "resolve"
    | "close"
    | "reopen"
    | "add_note"
  >(null);
  const [ownerIdInput, setOwnerIdInput] = useState("");
  const [ownerNameInput, setOwnerNameInput] = useState("");
  const [noteInput, setNoteInput] = useState("");
  const [evidenceInput, setEvidenceInput] = useState("");
  const [rootCauseInput, setRootCauseInput] = useState("");
  const [resolutionInput, setResolutionInput] = useState("");
  const [targetSeverityInput, setTargetSeverityInput] = useState<SeverityLevel>("CRITICAL");

  const loadList = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const rows = await operationsApi.listIncidents({
        status: statusFilter,
        severity: severityFilter,
        hub_id: hubFilter,
        search: search.trim() || undefined,
      });
      setIncidents(rows);
      setSelectedId((prev) => {
        if (initialIncidentId) return initialIncidentId;
        if (prev && rows.some((r) => r.incident_id === prev)) return prev;
        return rows[0]?.incident_id ?? null;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tải danh sách Incident.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, severityFilter, hubFilter, search, initialIncidentId]);

  const loadDetail = useCallback(async (id: string) => {
    try {
      const item = await operationsApi.getIncident(id);
      setDetail(item);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tải chi tiết Incident.");
    }
  }, []);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  useEffect(() => {
    if (initialIncidentId) {
      setSelectedId(initialIncidentId);
      setStatusFilter("ALL");
      onClearInitialIncident?.();
    }
  }, [initialIncidentId, onClearInitialIncident]);

  useEffect(() => {
    if (selectedId) {
      void loadDetail(selectedId);
    } else {
      setDetail(null);
    }
  }, [selectedId, loadDetail]);

  const handleQuickAction = async (action: "acknowledge" | "start_investigation") => {
    if (!detail) return;
    setBusy(true);
    setError("");
    try {
      const actor = getCurrentActor();
      const updated = await operationsApi.updateIncident(detail.incident_id, {
        action,
        owner_id: detail.owner_id ?? actor.actorId,
        owner_name: detail.owner_name ?? actor.actorName,
        note:
          action === "acknowledge"
            ? "Operator xác nhận tiếp nhận sự cố."
            : "Bắt đầu điều tra nguyên nhân kỹ thuật tại hiện trường.",
      });
      setDetail(updated);
      setToast(`Đã cập nhật trạng thái Incident sang ${updated.status}.`);
      await loadList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể thực hiện thao tác.");
    } finally {
      setBusy(false);
    }
  };

  const openModalForAction = (
    action: NonNullable<typeof activeAction>,
  ) => {
    if (!detail) return;
    const actor = getCurrentActor();
    setOwnerIdInput(detail.owner_id ?? actor.actorId);
    setOwnerNameInput(detail.owner_name ?? actor.actorName);
    setNoteInput("");
    setEvidenceInput(detail.evidence_note ?? "");
    setRootCauseInput(detail.root_cause ?? "");
    setResolutionInput(detail.resolution_summary ?? "");
    setTargetSeverityInput("CRITICAL");
    setActiveAction(action);
  };

  const submitModalAction = async () => {
    if (!detail || !activeAction) return;
    setBusy(true);
    setError("");
    try {
      const updated = await operationsApi.updateIncident(detail.incident_id, {
        action: activeAction,
        owner_id: activeAction === "assign" ? ownerIdInput : undefined,
        owner_name: activeAction === "assign" ? ownerNameInput : undefined,
        note: noteInput || undefined,
        evidence_note: activeAction === "resolve" ? evidenceInput : undefined,
        root_cause:
          activeAction === "resolve" || activeAction === "close" ? rootCauseInput : undefined,
        resolution_summary:
          activeAction === "resolve" || activeAction === "close" ? resolutionInput : undefined,
        target_severity: activeAction === "escalate" ? targetSeverityInput : undefined,
      });
      setDetail(updated);
      setActiveAction(null);
      setToast(`Cập nhật Incident ${updated.incident_id} thành công (${updated.status}).`);
      await loadList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Thao tác bị từ chối theo quy tắc nghiệp vụ.");
    } finally {
      setBusy(false);
    }
  };

  const handleCreateManual = async () => {
    if (!newTitle.trim() || !newDesc.trim()) {
      setError("Vui lòng nhập đầy đủ tiêu đề và mô tả sự cố.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const created = await operationsApi.createIncident({
        incident_type: newType,
        severity: newSeverity === "AUTO" ? null : newSeverity,
        title: newTitle.trim(),
        description: newDesc.trim(),
        hub_id: newHub || null,
        resource_type: newResId.trim() ? newResType : null,
        resource_id: newResId.trim() || null,
      });
      setCreateOpen(false);
      setNewTitle("");
      setNewDesc("");
      setSelectedId(created.incident_id);
      setDetail(created);
      setToast(
        created.deduplicated
          ? `Đã gộp vào sự cố đang mở ${created.incident_id} (occurrence #${created.occurrence_count})${created.escalated ? " & tự động nâng mức độ ưu tiên!" : "."}`
          : `Đã tạo sự cố mới ${created.incident_id}.`,
      );
      await loadList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tạo Incident.");
    } finally {
      setBusy(false);
    }
  };

  const handleSimulateEvent = async () => {
    setBusy(true);
    setError("");
    try {
      const created = await operationsApi.ingestExternalEvent({
        event_type: evType,
        hub_id: evHub || null,
        resource_type: evResId.trim() ? evResType : null,
        resource_id: evResId.trim() || null,
        source: "IOT_GATEWAY_P3",
        description: evDesc.trim(),
        payload: { simulated_from_ui: true },
      });
      setEventOpen(false);
      setSelectedId(created.incident_id);
      setDetail(created);
      setToast(
        created.deduplicated
          ? `Deduplicated vào ${created.incident_id} (lần #${created.occurrence_count})${created.escalated ? " — ĐÃ ESCALATE SEVERITY!" : ""}`
          : `Đã tiếp nhận event thành Incident mới ${created.incident_id}.`,
      );
      await loadList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể gửi sự kiện IoT.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="p4-stack">
      <div className="operator-title-row">
        <div>
          <div className="eyebrow">
            <span className="eyebrow-line" /> INCIDENT MANAGEMENT (UC-P4-02)
          </div>
          <h1>
            Trung tâm <em>Sự cố vận hành.</em>
          </h1>
          <p>
            Tiếp nhận, gộp trùng (deduplicate), phân công xử lý, theo dõi timeline và đóng sự cố mà
            không can thiệp trực tiếp trạng thái gốc P1/P2/P3.
          </p>
        </div>
        <div className="p4-header-actions">
          <button className="outline-button" onClick={() => setEventOpen(true)}>
            <IconZap size={15} /> Nhận Event P1/P3/IoT
          </button>
          <button className="p4-primary-btn" onClick={() => setCreateOpen(true)}>
            + Tạo Incident thủ công
          </button>
        </div>
      </div>

      {toast && (
        <div className="p4-banner good">
          <span>✓ {toast}</span>
          <button className="p4-link-btn" onClick={() => setToast("")}>
            Đóng
          </button>
        </div>
      )}

      {error && (
        <div className="p4-banner danger">
          <span>! {error}</span>
          <button className="p4-link-btn" onClick={() => setError("")}>
            Đóng
          </button>
        </div>
      )}

      {/* Filter Bar */}
      <div className="content-panel p4-filter-bar">
        <div className="p4-filter-group">
          <label>TRẠNG THÁI</label>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="OPEN">Đang mở (Chưa Closed)</option>
            <option value="ALL">Tất cả</option>
            <option value="NEW">NEW</option>
            <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
            <option value="INVESTIGATING">INVESTIGATING</option>
            <option value="MITIGATED">MITIGATED</option>
            <option value="RESOLVED">RESOLVED</option>
            <option value="CLOSED">CLOSED</option>
          </select>
        </div>
        <div className="p4-filter-group">
          <label>SEVERITY</label>
          <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)}>
            <option value="ALL">Tất cả mức độ</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </div>
        <div className="p4-filter-group">
          <label>HUB</label>
          <select value={hubFilter} onChange={(e) => setHubFilter(e.target.value)}>
            <option value="ALL">Tất cả Hub</option>
            {HUB_OPTIONS.map((h) => (
              <option key={h} value={h}>
                {h}
              </option>
            ))}
          </select>
        </div>
        <div className="p4-filter-group p4-grow">
          <label>TÌM KIẾM MÃ / TÀI NGUYÊN</label>
          <input
            type="text"
            placeholder="Ví dụ: INC-2026, CP-MET-03, EV-002…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <button className="outline-button" onClick={() => void loadList()} disabled={loading}>
          ↻ Làm mới
        </button>
      </div>

      {/* Master-Detail Split */}
      <div className="p4-master-detail">
        <section className="content-panel p4-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">INCIDENT QUEUE</span>
              <h2>Danh sách sự cố ({incidents.length})</h2>
            </div>
          </div>

          {loading ? (
            <div className="loading-state">
              <span className="spinner" /> Đang tải Incident…
            </div>
          ) : !incidents.length ? (
            <div className="empty-state">
              <span>✓</span>
              <strong>Không có sự cố phù hợp</strong>
              <small>Thử chuyển bộ lọc sang "Tất cả" hoặc tạo Incident mới.</small>
            </div>
          ) : (
            <div className="p4-list-cards">
              {incidents.map((inc) => (
                <button
                  key={inc.incident_id}
                  className={`p4-list-card ${selectedId === inc.incident_id ? "selected" : ""}`}
                  onClick={() => setSelectedId(inc.incident_id)}
                >
                  <div className="p4-list-card-top">
                    <span className="p4-mono">{inc.incident_id}</span>
                    <SeverityBadge severity={inc.severity} />
                  </div>
                  <strong>{inc.title}</strong>
                  <div className="p4-list-card-meta">
                    <StatusBadge status={inc.status} />
                    <span>{inc.hub_id ?? "NETWORK"}</span>
                    {inc.resource_id && <span>· {inc.resource_id}</span>}
                    {inc.occurrence_count > 1 && (
                      <span className="p4-occ-pill">×{inc.occurrence_count} gộp</span>
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="content-panel p4-panel">
          {!detail ? (
            <div className="empty-state">
              <span>⌕</span>
              <strong>Chọn một Incident để xem chi tiết</strong>
              <small>Timeline sự kiện, bằng chứng xử lý và thao tác chuyển trạng thái sẽ hiển thị tại đây.</small>
            </div>
          ) : (
            <div className="p4-stack">
              <div className="p4-detail-header">
                <div>
                  <div className="p4-inline-badges">
                    <span className="p4-mono">{detail.incident_id}</span>
                    <SeverityBadge severity={detail.severity} />
                    <StatusBadge status={detail.status} />
                    {detail.occurrence_count > 1 && (
                      <span className="p4-occ-pill">
                        Deduplicated ×{detail.occurrence_count} sự kiện
                      </span>
                    )}
                    {detail.unlinked && <span className="p4-occ-pill">UNLINKED RESOURCE</span>}
                  </div>
                  <h2 style={{ marginTop: "8px" }}>{detail.title}</h2>
                  <p className="p4-desc">{detail.description}</p>
                </div>
              </div>

              {/* Lifecycle Stepper */}
              <div className="p4-stepper">
                {(
                  ["NEW", "ACKNOWLEDGED", "INVESTIGATING", "MITIGATED", "RESOLVED", "CLOSED"] as const
                ).map((step) => (
                  <div
                    key={step}
                    className={`p4-step ${detail.status === step ? "current" : ""}`}
                  >
                    <span>{step}</span>
                  </div>
                ))}
              </div>

              {/* Boundary Rule Info */}
              <div className="p4-boundary-note">
                <strong>Ranh giới phân hệ (BR-OPS-05):</strong> Đóng/Giải quyết Incident tại P4 chỉ ghi
                nhận nghiệp vụ vận hành, <b>không tự động đổi trạng thái tài nguyên</b> của P1/P2/P3.
              </div>

              {/* Metadata Grid */}
              <div className="p4-stat-kv-grid">
                <div className="p4-kv-box">
                  <small>Phân loại & Nguồn</small>
                  <strong>{detail.incident_type}</strong>
                  <span>Nguồn: {detail.source}</span>
                </div>
                <div className="p4-kv-box">
                  <small>Hub & Tài nguyên tham chiếu</small>
                  <strong>{detail.resource_id ?? "Unlinked"}</strong>
                  <span>
                    {detail.hub_id ?? "Toàn mạng"} · {detail.resource_type ?? "N/A"}
                  </span>
                </div>
                <div className="p4-kv-box">
                  <small>Người phụ trách (Owner)</small>
                  <strong>{detail.owner_name ?? "Chưa phân công"}</strong>
                  <span>{detail.owner_id ?? "—"}</span>
                </div>
                <div className="p4-kv-box">
                  <small>Mốc thời gian</small>
                  <strong>Mở: {formatDateTime(detail.opened_at)}</strong>
                  <span>
                    {detail.closed_at
                      ? `Đóng: ${formatDateTime(detail.closed_at)}`
                      : detail.resolved_at
                        ? `Resolved: ${formatDateTime(detail.resolved_at)}`
                        : `Cập nhật: ${formatDateTime(detail.last_seen_at)}`}
                  </span>
                </div>
              </div>

              {/* Evidence & Resolution Summary if present */}
              {(detail.evidence_note || detail.resolution_summary || detail.root_cause) && (
                <div className="p4-subbox">
                  <strong>Hồ sơ khắc phục & Nguyên nhân gốc (Evidence & RCA)</strong>
                  {detail.evidence_note && (
                    <p>
                      <b>Bằng chứng (Evidence):</b> {detail.evidence_note}
                    </p>
                  )}
                  {detail.root_cause && (
                    <p>
                      <b>Nguyên nhân gốc (Root Cause):</b> {detail.root_cause}
                    </p>
                  )}
                  {detail.resolution_summary && (
                    <p>
                      <b>Tóm tắt xử lý (Resolution Summary):</b> {detail.resolution_summary}
                    </p>
                  )}
                </div>
              )}

              {/* Context-Sensitive Action Toolbar */}
              <div className="p4-action-bar">
                {detail.allowed_actions.includes("acknowledge") && (
                  <button
                    className="p4-primary-btn"
                    disabled={busy}
                    onClick={() => void handleQuickAction("acknowledge")}
                  >
                    ✓ Acknowledge
                  </button>
                )}
                {detail.allowed_actions.includes("start_investigation") && (
                  <button
                    className="p4-primary-btn"
                    disabled={busy}
                    onClick={() => void handleQuickAction("start_investigation")}
                  >
                    🔎 Bắt đầu Investigating
                  </button>
                )}
                {detail.allowed_actions.includes("mitigate") && (
                  <button
                    className="outline-button"
                    disabled={busy}
                    onClick={() => openModalForAction("mitigate")}
                  >
                    🛡 Đánh dấu Mitigated
                  </button>
                )}
                {detail.allowed_actions.includes("resolve") && (
                  <button
                    className="p4-primary-btn"
                    disabled={busy}
                    onClick={() => openModalForAction("resolve")}
                  >
                    ✓ Đánh dấu Resolved
                  </button>
                )}
                {detail.allowed_actions.includes("close") && (
                  <button
                    className="p4-primary-btn"
                    disabled={busy}
                    onClick={() => openModalForAction("close")}
                  >
                    🔒 Đóng Incident (Close)
                  </button>
                )}
                {detail.allowed_actions.includes("reopen") && (
                  <button
                    className="outline-button"
                    disabled={busy}
                    onClick={() => openModalForAction("reopen")}
                  >
                    ↺ Mở lại (Reopen)
                  </button>
                )}
                {detail.allowed_actions.includes("assign") && (
                  <button
                    className="outline-button"
                    disabled={busy}
                    onClick={() => openModalForAction("assign")}
                  >
                    👤 Phân công Owner
                  </button>
                )}
                {detail.allowed_actions.includes("escalate") && detail.severity !== "CRITICAL" && (
                  <button
                    className="outline-button"
                    disabled={busy}
                    onClick={() => openModalForAction("escalate")}
                  >
                    ↑ Escalate Severity
                  </button>
                )}
                {detail.allowed_actions.includes("add_note") && (
                  <button
                    className="outline-button"
                    disabled={busy}
                    onClick={() => openModalForAction("add_note")}
                  >
                    + Ghi chú Timeline
                  </button>
                )}
                {detail.status === "CLOSED" && (
                  <span className="p4-muted">
                    Incident đã đóng vĩnh viễn (Closed). Nếu lỗi tái diễn, sự kiện mới sẽ tạo Incident
                    mới.
                  </span>
                )}
              </div>

              {/* Incident Timeline */}
              <div>
                <div className="table-title">
                  <strong>INCIDENT TIMELINE ({detail.events?.length ?? 0} SỰ KIỆN)</strong>
                  <span>Lưu vết bất biến theo trình tự thời gian</span>
                </div>
                <div className="p4-timeline">
                  {(detail.events ?? []).map((ev) => (
                    <div key={ev.event_id} className="p4-timeline-item">
                      <div className="p4-timeline-dot" />
                      <div className="p4-timeline-content">
                        <div className="p4-timeline-head">
                          <strong>{ev.event_type}</strong>
                          <span className="p4-mono">{ev.source}</span>
                          {ev.actor_id && <span>· Actor: {ev.actor_id}</span>}
                          <small>{formatDateTime(ev.occurred_at)}</small>
                        </div>
                        <p>{ev.description}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </section>
      </div>

      {/* Create Manual Incident Modal */}
      <ConfirmDialog
        open={createOpen}
        title="Tạo sự cố vận hành thủ công"
        description="Ghi nhận sự cố mới từ trung tâm điều hành. Nếu trùng tài nguyên + loại sự cố chưa đóng, hệ thống sẽ tự động gộp trùng (deduplicate)."
        confirmLabel="Tạo Incident"
        busy={busy}
        onConfirm={() => void handleCreateManual()}
        onCancel={() => setCreateOpen(false)}
      >
        <div className="p4-form-grid">
          <div className="p4-field">
            <label>Loại sự cố *</label>
            <select
              value={newType}
              onChange={(e) => setNewType(e.target.value as IncidentTypeEnum)}
            >
              {INCIDENT_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <div className="p4-field">
            <label>Mức độ nghiêm trọng</label>
            <select
              value={newSeverity}
              onChange={(e) => setNewSeverity(e.target.value as SeverityLevel | "AUTO")}
            >
              <option value="AUTO">Tự động phân loại (Auto)</option>
              <option value="CRITICAL">CRITICAL</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </select>
          </div>
          <div className="p4-field">
            <label>Hub liên quan</label>
            <select value={newHub} onChange={(e) => setNewHub(e.target.value)}>
              <option value="">Toàn mạng / Không xác định</option>
              {HUB_OPTIONS.map((h) => (
                <option key={h} value={h}>
                  {h}
                </option>
              ))}
            </select>
          </div>
          <div className="p4-field">
            <label>Loại tài nguyên</label>
            <select value={newResType} onChange={(e) => setNewResType(e.target.value)}>
              <option value="CHARGING_POINT">CHARGING_POINT</option>
              <option value="VEHICLE">VEHICLE</option>
              <option value="HUB">HUB</option>
              <option value="PARKING_SPACE">PARKING_SPACE</option>
            </select>
          </div>
          <div className="p4-field p4-span-2">
            <label>Mã tài nguyên (để trống nếu Unlinked)</label>
            <input
              type="text"
              value={newResId}
              onChange={(e) => setNewResId(e.target.value)}
              placeholder="Ví dụ: CP-MET-03, EV-002, HUB_METRO"
            />
          </div>
          <div className="p4-field p4-span-2">
            <label>Tiêu đề sự cố *</label>
            <input
              type="text"
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              placeholder="Ví dụ: Lỗi giao tiếp trụ sạc nhanh tại Metro"
            />
          </div>
          <div className="p4-field p4-span-2">
            <label>Mô tả chi tiết *</label>
            <textarea
              rows={3}
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              placeholder="Mô tả triệu chứng, chỉ số bất thường hoặc báo cáo hiện trường…"
            />
          </div>
        </div>
      </ConfirmDialog>

      {/* External Event Intake Simulator Modal */}
      <ConfirmDialog
        open={eventOpen}
        title="Mô phỏng tiếp nhận sự kiện từ P1 / P3 / IoT"
        description="Gửi sự kiện qua adapter /api/v1/operations/incidents/events để kiểm chứng deduplication (cùng resourceRef + incidentType) và tự động nâng mức độ ưu tiên khi lặp lại ≥3 lần."
        confirmLabel="Gửi sự kiện IoT"
        busy={busy}
        onConfirm={() => void handleSimulateEvent()}
        onCancel={() => setEventOpen(false)}
      >
        <div className="p4-form-grid">
          <div className="p4-field">
            <label>Loại Domain Event</label>
            <select value={evType} onChange={(e) => setEvType(e.target.value)}>
              <option value="ChargerFaultReported">ChargerFaultReported (P3)</option>
              <option value="VehicleFaultReported">VehicleFaultReported (P1)</option>
              <option value="HubCapacityChanged">HubCapacityChanged (P1)</option>
              <option value="ReservationDemandChanged">ReservationDemandChanged (P2)</option>
              <option value="SensorOutageReported">SensorOutageReported (IoT)</option>
            </select>
          </div>
          <div className="p4-field">
            <label>Hub</label>
            <select value={evHub} onChange={(e) => setEvHub(e.target.value)}>
              {HUB_OPTIONS.map((h) => (
                <option key={h} value={h}>
                  {h}
                </option>
              ))}
            </select>
          </div>
          <div className="p4-field">
            <label>Resource Type</label>
            <input
              type="text"
              value={evResType}
              onChange={(e) => setEvResType(e.target.value)}
            />
          </div>
          <div className="p4-field">
            <label>Resource ID</label>
            <input type="text" value={evResId} onChange={(e) => setEvResId(e.target.value)} />
          </div>
          <div className="p4-field p4-span-2">
            <label>Nội dung cảnh báo</label>
            <textarea
              rows={2}
              value={evDesc}
              onChange={(e) => setEvDesc(e.target.value)}
            />
          </div>
        </div>
      </ConfirmDialog>

      {/* Lifecycle Transition Confirmation & Input Dialog */}
      <ConfirmDialog
        open={activeAction !== null}
        title={
          activeAction === "resolve"
            ? "Xác nhận giải quyết sự cố (RESOLVED)"
            : activeAction === "close"
              ? "Xác nhận đóng sự cố (CLOSED)"
              : activeAction === "reopen"
                ? "Xác nhận mở lại sự cố (REOPEN -> INVESTIGATING)"
                : activeAction === "mitigate"
                  ? "Ghi nhận biện pháp giảm thiểu (MITIGATED)"
                  : activeAction === "assign"
                    ? "Phân công người phụ trách (Assign Owner)"
                    : activeAction === "escalate"
                      ? "Nâng mức độ nghiêm trọng (Escalate Severity)"
                      : "Thêm ghi chú vào Incident Timeline"
        }
        description={
          activeAction === "resolve"
            ? "Theo quy tắc nghiệp vụ TC-OPS-08, bắt buộc cung cấp cả Bằng chứng xác minh (evidence_note) và Tóm tắt xử lý (resolution_summary)."
            : activeAction === "close"
              ? "Theo UC-P4-02 10a, đóng sự cố là trạng thái kết thúc và bắt buộc điền đầy đủ Nguyên nhân gốc (root_cause) cùng Tóm tắt xử lý."
              : "Mọi cập nhật đều được lưu vết bất biến vào IncidentEvent và AuditLog."
        }
        confirmLabel="Xác nhận lưu"
        danger={activeAction === "reopen" || activeAction === "escalate"}
        busy={busy}
        onConfirm={() => void submitModalAction()}
        onCancel={() => setActiveAction(null)}
      >
        <div className="p4-form-grid">
          {activeAction === "assign" && (
            <>
              <div className="p4-field">
                <label>Mã người phụ trách *</label>
                <input
                  type="text"
                  value={ownerIdInput}
                  onChange={(e) => setOwnerIdInput(e.target.value)}
                />
              </div>
              <div className="p4-field">
                <label>Họ tên người phụ trách *</label>
                <input
                  type="text"
                  value={ownerNameInput}
                  onChange={(e) => setOwnerNameInput(e.target.value)}
                />
              </div>
            </>
          )}

          {activeAction === "escalate" && (
            <div className="p4-field p4-span-2">
              <label>Mức độ đích *</label>
              <select
                value={targetSeverityInput}
                onChange={(e) => setTargetSeverityInput(e.target.value as SeverityLevel)}
              >
                <option value="MEDIUM">MEDIUM</option>
                <option value="HIGH">HIGH</option>
                <option value="CRITICAL">CRITICAL</option>
              </select>
            </div>
          )}

          {activeAction === "resolve" && (
            <div className="p4-field p4-span-2">
              <label>Bằng chứng xác minh (Evidence Note) *</label>
              <textarea
                rows={2}
                value={evidenceInput}
                onChange={(e) => setEvidenceInput(e.target.value)}
                placeholder="Ví dụ: Đã kiểm tra dòng sạc ổn định 7.2kW qua log kỹ thuật lúc 14:20…"
              />
            </div>
          )}

          {(activeAction === "resolve" || activeAction === "close") && (
            <>
              <div className="p4-field p4-span-2">
                <label>
                  Nguyên nhân gốc (Root Cause) {activeAction === "close" ? "*" : "(tùy chọn)"}
                </label>
                <input
                  type="text"
                  value={rootCauseInput}
                  onChange={(e) => setRootCauseInput(e.target.value)}
                  placeholder="Ví dụ: Relay bảo vệ nhiệt ngắt do bụi bẩn tại đầu nối Type-2"
                />
              </div>
              <div className="p4-field p4-span-2">
                <label>Tóm tắt kết quả xử lý (Resolution Summary) *</label>
                <textarea
                  rows={2}
                  value={resolutionInput}
                  onChange={(e) => setResolutionInput(e.target.value)}
                  placeholder="Ví dụ: Đã vệ sinh tiếp điểm, reset bộ điều khiển trụ sạc và thử tải đạt chuẩn."
                />
              </div>
            </>
          )}

          {(activeAction === "mitigate" ||
            activeAction === "reopen" ||
            activeAction === "add_note" ||
            activeAction === "assign" ||
            activeAction === "escalate") && (
            <div className="p4-field p4-span-2">
              <label>
                Ghi chú vận hành{" "}
                {activeAction === "mitigate" ||
                activeAction === "reopen" ||
                activeAction === "add_note"
                  ? "*"
                  : ""}
              </label>
              <textarea
                rows={3}
                value={noteInput}
                onChange={(e) => setNoteInput(e.target.value)}
                placeholder="Nhập chi tiết biện pháp tạm thời, lý do mở lại hoặc ghi chú điều hành…"
              />
            </div>
          )}
        </div>
      </ConfirmDialog>
    </div>
  );
}

