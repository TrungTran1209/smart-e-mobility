import { cloneElement, isValidElement, useEffect, useId, useRef } from "react";
import type { ReactElement, ReactNode, ButtonHTMLAttributes } from "react";
import { number } from "./api";
export function Icon({ name, size = 20 }: { name: string; size?: number }) {
  const paths: Record<string, ReactNode> = {
    bolt: <path d="m13 2-9 12h7l-1 8 10-13h-7l1-7Z" />,
    home: (
      <>
        <path d="m3 10 9-7 9 7v10H3Z" />
        <path d="M9 20v-7h6v7" />
      </>
    ),
    bike: (
      <>
        <circle cx="5" cy="17" r="4" />
        <circle cx="19" cy="17" r="4" />
        <path d="m5 17 5-10 5 10H5l7-7h5l2 7M8 7h4m3-3h3l1 5" />
      </>
    ),
    pin: (
      <>
        <path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z" />
        <circle cx="12" cy="10" r="2.5" />
      </>
    ),
    clock: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 6v6l4 2" />
      </>
    ),
    chart: (
      <>
        <path d="M4 3v17h17M8 16v-5m5 5V7m5 9V4" />
      </>
    ),
    shield: (
      <>
        <path d="m12 2 9 4v6c0 6-9 10-9 10S3 18 3 12V6Z" />
        <path d="m8 12 3 3 5-6" />
      </>
    ),
    lab: (
      <>
        <path d="M9 3h6m-5 0v7L4 20h16l-6-10V3M7 15h10" />
      </>
    ),
    arrows: (
      <>
        <path d="M3 7h17l-4-4m5 14H4l4 4M20 7l-4 4M4 17l4-4" />
      </>
    ),
    alert: (
      <>
        <path d="m12 3 10 18H2Z" />
        <path d="M12 9v5m0 3v1" />
      </>
    ),
    check: <path d="m5 12 4 4L20 5" />,
    close: <path d="m5 5 14 14M19 5 5 19" />,
    menu: <path d="M3 6h18M3 12h18M3 18h18" />,
    out: (
      <>
        <path d="M9 4H3v16h6m5-14 6 6-6 6m-6-6h12" />
      </>
    ),
    search: (
      <>
        <circle cx="10" cy="10" r="6" />
        <path d="m15 15 6 6" />
      </>
    ),
    arrow: <path d="M4 12h16m-6-6 6 6-6 6" />,
    file: (
      <>
        <path d="M5 2h9l5 5v15H5ZM14 2v6h5M8 12h8m-8 4h8" />
      </>
    ),
    sun: (
      <>
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" />
      </>
    ),
    moon: <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" />,
    download: (
      <>
        <path d="M12 3v12m0 0-4-4m4 4 4-4M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" />
      </>
    ),
    sparkles: (
      <>
        <path d="m12 3 1.8 4.2L18 9l-4.2 1.8L12 15l-1.8-4.2L6 9l4.2-1.8L12 3Z" />
        <path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z" />
      </>
    ),
    refresh: (
      <>
        <path d="M21 12a9 9 0 1 1-2.64-6.36L21 8" />
        <path d="M21 3v5h-5" />
      </>
    ),
  };
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name] ?? paths.bolt}
    </svg>
  );
}
const labels: Record<string, string> = {
  Available: "Sẵn sàng",
  Reserved: "Đã giữ",
  "In Use": "Đang đi",
  Charging: "Đang sạc",
  Maintenance: "Bảo trì",
  Unavailable: "Tạm ngưng",
  Occupied: "Có xe",
  Faulty: "Có lỗi",
  RESERVED: "Chờ nhận",
  PICKED_UP: "Đã nhận xe",
  ACTIVE: "Đang hoạt động",
  COMPLETED: "Hoàn tất",
  CANCELLED: "Đã hủy",
  EXPIRED: "Quá hạn",
  CHECKED_IN: "Đang đỗ",
  CHECKED_OUT: "Đã rời bãi",
  SCHEDULED: "Đã đặt lịch",
  QUEUED: "Đang xếp hàng",
  CHARGING: "Đang sạc",
  STOPPED: "Đã dừng",
  INTERRUPTED: "Gián đoạn",
  NEW: "Mới",
  ACKNOWLEDGED: "Đã tiếp nhận",
  INVESTIGATING: "Đang xử lý",
  RESOLVED: "Đã xử lý",
  CLOSED: "Đã đóng",
  LOW: "Thấp",
  MEDIUM: "Vừa",
  HIGH: "Cao",
  CRITICAL: "Khẩn cấp",
  DRAFT: "Bản nháp",
  PROPOSED: "Chờ duyệt",
  APPROVED: "Đã duyệt",
  IN_PROGRESS: "Đang chuyển",
  PENDING: "Chờ xuất phát",
  DISPATCHED: "Đang di chuyển",
  BLOCKED: "Tạm vướng",
  ARRIVED: "Đã đến",
  FAILED: "Thất bại",
  FLEET: "Xe của Hub",
  RENTAL: "Sạc trong chuyến",
  PRIVATE: "Xe cá nhân",
  BIKE: "Xe đạp điện",
  MOTORBIKE: "Xe máy điện",
};
export const label = (value: string) => labels[value] ?? value;
export function Status({ value }: { value: string }) {
  const tone = [
    "Available",
    "COMPLETED",
    "ARRIVED",
    "RESOLVED",
    "CLOSED",
    "APPROVED",
    "CHECKED_OUT",
  ].includes(value)
    ? "good"
    : ["Faulty", "CRITICAL", "FAILED", "Maintenance", "EXPIRED", "BLOCKED"].includes(value)
      ? "bad"
      : [
            "Charging",
            "CHARGING",
            "QUEUED",
            "SCHEDULED",
            "Reserved",
            "RESERVED",
            "PROPOSED",
            "HIGH",
          ].includes(value)
        ? "warm"
        : "neutral";
  return (
    <span className={`badge ${tone}`}>
      <i />
      {label(value)}
    </span>
  );
}
export function Button({
  children,
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "ghost" | "danger";
}) {
  return (
    <button className={`button ${variant} ${className}`} {...props}>
      {children}
    </button>
  );
}
export function Field({
  label: title,
  children,
  hint,
}: {
  label: string;
  children: ReactNode;
  hint?: string;
}) {
  const id = useId();
  const input = isValidElement(children)
    ? cloneElement(
        children as ReactElement<{ "aria-labelledby"?: string; "aria-describedby"?: string }>,
        { "aria-labelledby": `${id}-label`, "aria-describedby": hint ? `${id}-hint` : undefined },
      )
    : children;
  return (
    <label className="field">
      <span id={`${id}-label`}>{title}</span>
      {input}
      {hint && <small id={`${id}-hint`}>{hint}</small>}
    </label>
  );
}
export function PageTitle({
  eyebrow,
  title,
  description,
  children,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  children?: ReactNode;
}) {
  return (
    <header className="page-title">
      <div>
        {eyebrow && <p className="eyebrow">{eyebrow}</p>}
        <h1>{title}</h1>
        {description && <p className="muted">{description}</p>}
      </div>
      <div className="actions">{children}</div>
    </header>
  );
}
export function Panel({
  title,
  description,
  children,
  action,
  className = "",
}: {
  title?: string;
  description?: string;
  children: ReactNode;
  action?: ReactNode;
  className?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      {(title || action) && (
        <div className="panel-heading">
          <div>
            {title && <h2>{title}</h2>}
            {description && <p className="muted small">{description}</p>}
          </div>
          {action}
        </div>
      )}
      {children}
    </section>
  );
}
export function Kpi({
  title,
  value,
  detail,
  icon = "chart",
}: {
  title: string;
  value: ReactNode;
  detail?: ReactNode;
  icon?: string;
}) {
  return (
    <div className="kpi">
      <span className="kpi-icon">
        <Icon name={icon} />
      </span>
      <span className="muted small">{title}</span>
      <strong>{value}</strong>
      {detail && <span className="small muted">{detail}</span>}
    </div>
  );
}
export function Empty({
  title = "Chưa có dữ liệu",
  description,
  children,
}: {
  title?: string;
  description?: string;
  children?: ReactNode;
}) {
  return (
    <div className="empty">
      <span className="empty-icon">
        <Icon name="bike" size={32} />
      </span>
      <h3>{title}</h3>
      {description && <p className="muted">{description}</p>}
      {children}
    </div>
  );
}
export function Loading() {
  return (
    <div className="loading" role="status">
      <span className="spinner" />
      Đang lấy dữ liệu…
    </div>
  );
}
export function ErrorState({ error, retry }: { error: string; retry?: () => void }) {
  return (
    <div className="notice error" role="alert">
      <Icon name="alert" />
      <div>
        <strong>Chưa tải được dữ liệu</strong>
        <p>{error}</p>
        {retry && (
          <Button variant="secondary" onClick={retry}>
            Thử lại
          </Button>
        )}
      </div>
    </div>
  );
}
export function Notice({
  children,
  tone = "info",
}: {
  children: ReactNode;
  tone?: "info" | "warning" | "error" | "success";
}) {
  return (
    <div className={`notice ${tone}`}>
      <Icon name={tone === "success" ? "check" : "alert"} />
      <div>{children}</div>
    </div>
  );
}
export function Battery({ value }: { value: number }) {
  return (
    <span className={`battery ${value <= 25 ? "low" : ""}`}>
      <span>
        <i style={{ width: `${Math.max(0, Math.min(100, value))}%` }} />
      </span>
      {number(value, 1)}%
    </span>
  );
}
export function Modal({
  title,
  children,
  close,
  wide = false,
}: {
  title: string;
  children: ReactNode;
  close: () => void;
  wide?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return (
    <dialog
      ref={ref}
      className={`modal ${wide ? "wide" : ""}`}
      aria-labelledby={id}
      onCancel={(event) => {
        event.preventDefault();
        close();
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) close();
      }}
    >
      <div className="modal-heading">
        <h2 id={id}>{title}</h2>
        <button className="icon-button" aria-label="Đóng" onClick={close}>
          <Icon name="close" />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function JsonDetails({
  value,
  title = "Xem dữ liệu chi tiết",
}: {
  value: unknown;
  title?: string;
}) {
  return (
    <details className="json-details">
      <summary>{title}</summary>
      <pre>{JSON.stringify(value, null, 2)}</pre>
    </details>
  );
}
export function LineChart({
  lines,
  unit = "xe",
}: {
  lines: Array<{ name: string; color: string; values: Array<[number, number | null]> }>;
  unit?: string;
}) {
  const maxX = Math.max(1, ...lines.flatMap((l) => l.values.map((p) => p[0])));
  const maxY = Math.max(1, ...lines.flatMap((l) => l.values.map((p) => p[1] ?? 0)));
  const segments = (values: Array<[number, number | null]>) => {
    const result: Array<Array<[number, number]>> = [];
    let current: Array<[number, number]> = [];
    for (const [x, y] of values) {
      if (y === null) {
        if (current.length) result.push(current);
        current = [];
      } else current.push([x, y]);
    }
    if (current.length) result.push(current);
    return result;
  };
  return (
    <div className="chart">
      <div className="chart-legend">
        {lines.map((l) => (
          <span key={l.name}>
            <i style={{ background: l.color }} />
            {l.name}
          </span>
        ))}
      </div>
      <svg viewBox="0 0 640 225" role="img" aria-label={`Diễn biến theo phút, đơn vị ${unit}`}>
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <g key={f}>
            <line x1="45" x2="620" y1={185 - f * 160} y2={185 - f * 160} stroke="#e5eceb" />
            <text x="36" y={189 - f * 160} textAnchor="end">
              {number(maxY * f, 1)}
            </text>
          </g>
        ))}
        {lines.flatMap((l) =>
          segments(l.values).map((part, index) =>
            part.length === 1 ? (
              <circle
                key={`${l.name}-${index}`}
                cx={45 + (part[0][0] / maxX) * 575}
                cy={185 - (part[0][1] / maxY) * 160}
                r="3"
                fill={l.color}
              />
            ) : (
              <polyline
                key={`${l.name}-${index}`}
                fill="none"
                stroke={l.color}
                strokeWidth="3"
                points={part
                  .map(([x, y]) => `${45 + (x / maxX) * 575},${185 - (y / maxY) * 160}`)
                  .join(" ")}
              />
            ),
          ),
        )}
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <text key={f} x={45 + f * 575} y="208" textAnchor="middle">
            {number(maxX * f)}
          </text>
        ))}
        <text x="620" y="224" textAnchor="end">
          phút
        </text>
      </svg>
    </div>
  );
}
