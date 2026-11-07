import React, { useCallback, useEffect, useState } from "react";
import { AuditLogItem, operationsApi } from "../src/api";
import { formatDateTime } from "../shared/P4Primitives";
import { IconRefresh } from "../shared/Icons";

export function AuditHistoryView() {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [entityType, setEntityType] = useState("ALL");
  const [entityId, setEntityId] = useState("");
  const [actorId, setActorId] = useState("");
  const [actionFilter, setActionFilter] = useState("");
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const loadLogs = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const rows = await operationsApi.listAuditLogs({
        entity_type: entityType !== "ALL" ? entityType : undefined,
        entity_id: entityId.trim() || undefined,
        actor_id: actorId.trim() || undefined,
        action: actionFilter.trim() || undefined,
        limit: 120,
      });
      setLogs(rows);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Không thể tải Audit Log.");
    } finally {
      setLoading(false);
    }
  }, [entityType, entityId, actorId, actionFilter]);

  useEffect(() => {
    void loadLogs();
  }, [loadLogs]);

  return (
    <div className="p4-stack">
      <div className="operator-title-row">
        <div>
          <div className="eyebrow">
            <span className="eyebrow-line" /> APPEND-ONLY AUDIT TRAIL
          </div>
          <h1>
            Nhật ký <em>kiểm toán vận hành.</em>
          </h1>
          <p>
            Ghi vết bất biến mọi thao tác tạo/đóng Incident, phê duyệt/điều phối Kế hoạch, chạy
            Simulation và ra quyết định vận hành.
          </p>
        </div>
        <button className="outline-button" onClick={() => void loadLogs()} disabled={loading}>
          <IconRefresh size={14} className={loading ? "spin-icon" : ""} />
          <span>Làm mới ({logs.length})</span>
        </button>
      </div>

      {error && <div className="p4-banner danger">{error}</div>}

      <div className="content-panel p4-filter-bar">
        <div className="p4-filter-group">
          <label>LOẠI ĐỐI TƯỢNG</label>
          <select value={entityType} onChange={(e) => setEntityType(e.target.value)}>
            <option value="ALL">Tất cả Entity</option>
            <option value="INCIDENT">INCIDENT</option>
            <option value="REDISTRIBUTION_PLAN">REDISTRIBUTION_PLAN</option>
            <option value="TRANSFER_ITEM">TRANSFER_ITEM</option>
            <option value="SIMULATION_RUN">SIMULATION_RUN</option>
            <option value="SIMULATION_RECOMMENDATION">SIMULATION_RECOMMENDATION</option>
          </select>
        </div>
        <div className="p4-filter-group">
          <label>MÃ ENTITY</label>
          <input
            type="text"
            placeholder="INC-..., RDP-..., SIM-..."
            value={entityId}
            onChange={(e) => setEntityId(e.target.value)}
          />
        </div>
        <div className="p4-filter-group">
          <label>ACTOR ID</label>
          <input
            type="text"
            placeholder="OP-01, SUP-01..."
            value={actorId}
            onChange={(e) => setActorId(e.target.value)}
          />
        </div>
        <div className="p4-filter-group p4-grow">
          <label>ACTION CODE</label>
          <input
            type="text"
            placeholder="Ví dụ: PLAN_APPROVED, INCIDENT_CREATED..."
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
          />
        </div>
      </div>

      <section className="content-panel p4-panel">
        {loading ? (
          <div className="loading-state">
            <span className="spinner" /> Đang tải nhật ký kiểm toán…
          </div>
        ) : !logs.length ? (
          <div className="empty-state">
            <span>⌕</span>
            <strong>Chưa có bản ghi Audit phù hợp</strong>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="data-table p4-table">
              <thead>
                <tr>
                  <th>THỜI GIAN</th>
                  <th>ACTOR / ROLE</th>
                  <th>ACTION</th>
                  <th>ENTITY</th>
                  <th>LÝ DO / GHI CHÚ</th>
                  <th>CHI TIẾT</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((row) => {
                  const isOpen = expandedId === row.audit_id;
                  return (
                    <React.Fragment key={row.audit_id}>
                      <tr
                        className="p4-clickable-row"
                        onClick={() => setExpandedId(isOpen ? null : row.audit_id)}
                      >
                        <td className="p4-mono">{formatDateTime(row.created_at)}</td>
                        <td>
                          <strong>{row.actor_name}</strong>{" "}
                          <small>
                            ({row.actor_id} · {row.actor_role})
                          </small>
                        </td>
                        <td>
                          <span className="p4-occ-pill">{row.action}</span>
                        </td>
                        <td className="p4-mono">
                          {row.entity_type}: <b>{row.entity_id}</b>
                        </td>
                        <td className="p4-wrap-cell">{row.reason ?? "—"}</td>
                        <td>
                          <button className="p4-link-btn">
                            {isOpen ? "Ẩn JSON ▲" : "Xem Diff ▼"}
                          </button>
                        </td>
                      </tr>
                      {isOpen && (
                        <tr key={`${row.audit_id}-diff`} className="p4-diff-row">
                          <td colSpan={6}>
                            <div className="p4-two-col">
                              <div className="p4-subbox">
                                <strong>Giá trị trước (old_value):</strong>
                                <pre className="p4-json-pre">
                                  {JSON.stringify(row.old_value, null, 2)}
                                </pre>
                              </div>
                              <div className="p4-subbox">
                                <strong>Giá trị mới (new_value):</strong>
                                <pre className="p4-json-pre">
                                  {JSON.stringify(row.new_value, null, 2)}
                                </pre>
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </React.Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
