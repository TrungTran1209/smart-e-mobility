import React from "react";
import { SourceFreshness } from "../src/api";
import {
  IconAlertTriangle,
  IconCheck,
  IconRefresh,
  IconShield,
  IconX,
} from "./Icons";

export function formatDateTime(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export function SeverityBadge({ severity }: { severity: string }) {
  const sev = severity.toUpperCase();
  const cls =
    sev === "CRITICAL"
      ? "sev-critical"
      : sev === "HIGH"
        ? "sev-high"
        : sev === "MEDIUM"
          ? "sev-medium"
          : "sev-low";

  return (
    <span className={`p4-badge ${cls}`}>
      {sev === "CRITICAL" && <IconAlertTriangle size={12} className="p4-badge-icon" />}
      {sev}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const s = status.toUpperCase();
  let tone = "neutral";
  if (
    ["AVAILABLE", "ACTIVE", "FRESH", "NORMAL", "COMPLETED", "APPROVED", "SYNCED", "ARRIVED"].includes(
      s,
    )
  ) {
    tone = "good";
  } else if (
    ["WARNING", "PROPOSED", "IN_PROGRESS", "DISPATCHED", "MITIGATED", "QUEUED", "RUNNING", "PENDING", "STALE"].includes(
      s,
    )
  ) {
    tone = "warn";
  } else if (
    ["CRITICAL", "FAILED", "FAULTY", "BLOCKED", "CONFLICT", "UNAVAILABLE", "NEW"].includes(s)
  ) {
    tone = "danger";
  } else if (["CLOSED", "CANCELLED", "INACTIVE", "DRAFT"].includes(s)) {
    tone = "muted";
  }
  return (
    <span className={`status-pill p4-status ${tone}`}>
      <i />
      {status}
    </span>
  );
}

export function SourceFreshnessBar({
  freshness,
  generatedAt,
  onRefresh,
  loading = false,
}: {
  freshness: {
    P1: SourceFreshness;
    P2: SourceFreshness;
    P3: SourceFreshness;
  } | null;
  generatedAt?: string | null;
  onRefresh: () => void;
  loading?: boolean;
}) {
  const entries = freshness
    ? [freshness.P1, freshness.P2, freshness.P3].filter(Boolean)
    : [];

  return (
    <div className="freshness-bar">
      <div className="freshness-sources">
        <span className="freshness-title">
          <IconShield size={14} style={{ display: "inline-block", verticalAlign: "-2px", marginRight: "5px" }} />
          NGUỒN DỮ LIỆU
        </span>
        {entries.map((src, idx) => {
          if (!src) return null;
          const srcName = src.source ? src.source.split("_")[0] : `P${idx + 1}`;
          const statusLower = (src.status ?? "unknown").toLowerCase();
          return (
            <div
              key={src.source ?? idx}
              className={`freshness-chip ${statusLower}`}
              title={src.note ?? `${src.source ?? "Source"} (${src.version ?? "1.0"})`}
            >
              <i />
              <strong>{srcName}</strong>
              <span>{src.status ?? "UNKNOWN"}</span>
              <small>
                {src.integration_mode === "LIVE_MODULE" ? "LIVE" : "SEED ADAPTER"}
              </small>
            </div>
          );
        })}
      </div>
      <div className="freshness-actions">
        {generatedAt && (
          <span className="freshness-time">
            Cập nhật: <b>{formatDateTime(generatedAt)}</b>
          </span>
        )}
        <button className="outline-button" onClick={onRefresh} disabled={loading}>
          <IconRefresh size={13} className={loading ? "spin-icon" : ""} />
          <span>{loading ? "Đang tải…" : "Làm mới"}</span>
        </button>
      </div>
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "Xác nhận",
  danger = false,
  busy = false,
  children,
  onConfirm,
  onCancel,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  danger?: boolean;
  busy?: boolean;
  children?: React.ReactNode;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  if (!open) return null;
  return (
    <div className="p4-modal-backdrop" role="dialog" aria-modal="true" onClick={onCancel}>
      <div className="p4-modal" onClick={(e) => e.stopPropagation()}>
        <div className="p4-modal-header">
          <div>
            <span className="section-kicker">XÁC NHẬN HÀNH ĐỘNG VẬN HÀNH</span>
            <h3>{title}</h3>
          </div>
          <button className="p4-close-btn" onClick={onCancel} aria-label="Đóng">
            <IconX size={16} />
          </button>
        </div>
        <p className="p4-modal-desc">{description}</p>
        {children && <div className="p4-modal-body">{children}</div>}
        <div className="p4-modal-footer">
          <button className="outline-button" onClick={onCancel} disabled={busy}>
            Hủy bỏ
          </button>
          <button
            className={`p4-primary-btn ${danger ? "danger" : ""}`}
            onClick={onConfirm}
            disabled={busy}
          >
            {busy ? (
              <>
                <span className="spinner" /> Đang xử lý…
              </>
            ) : (
              confirmLabel
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

export function ToastAlert({
  message,
  onClose,
}: {
  message: string;
  onClose: () => void;
}) {
  if (!message) return null;
  return (
    <div className="p4-toast">
      <div className="p4-toast-content">
        <span className="p4-toast-icon">
          <IconCheck size={16} />
        </span>
        <span className="p4-toast-text">{message}</span>
      </div>
      <button className="p4-toast-close" onClick={onClose} aria-label="Đóng">
        <IconX size={14} />
      </button>
    </div>
  );
}
