/** P1/shared: server authorization is authoritative; never send actor headers. */
export class ApiError extends Error {
  constructor(
    public code: string,
    message: string,
    public status: number,
    public details: Record<string, unknown> = {},
  ) {
    super(message);
  }
}
export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(`/api/v1${path}`, {
    method,
    credentials: "include",
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith("/auth/login"))
      window.dispatchEvent(new Event("campus-session-expired"));
    const err = payload.error ?? {};
    throw new ApiError(
      err.code ?? "HTTP_ERROR",
      err.message ?? "Chưa gửi được yêu cầu. Vui lòng thử lại.",
      response.status,
      err.details,
    );
  }
  return payload.data as T;
}
export function query(values: Record<string, string | number | undefined | null>) {
  const params = new URLSearchParams();
  Object.entries(values).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") params.set(key, String(value));
  });
  return `?${params}`;
}
export type Role = "STUDENT" | "OPERATOR" | "SUPERVISOR";
export interface User {
  id: string;
  email: string;
  student_number: string;
  name: string;
  role: Role;
}
export interface Capacity {
  total_spaces: number;
  usable_capacity: number;
  occupied: number;
  reserved: number;
  available: number;
  unavailable: number;
  spaces_available_for_return: number;
  physical_occupancy_percent: number | null;
  effective_utilization_percent: number | null;
  capacity_warning: boolean;
}
export interface Hub {
  id: string;
  name: string;
  address: string;
  latitude: number;
  longitude: number;
  active: boolean;
  new_requests_per_hour: number;
  returns_per_hour: number;
  capacity: Capacity;
}
export interface Vehicle {
  id: string;
  type: string;
  hub_id: string | null;
  parking_space_id: string | null;
  battery_percent: number;
  status: string;
  version: number;
  low_battery: boolean;
  rentable: boolean;
}
export interface Space {
  id: string;
  hub_id: string;
  status: string;
  vehicle_kind: string | null;
  vehicle_id: string | null;
}
export interface Booking {
  id: string;
  student_id: string;
  vehicle_id: string;
  hub_id: string;
  start_time: string;
  end_time: string;
  pickup_deadline: string;
  status: string;
  rental_session_id: string | null;
}
export interface Rental {
  id: string;
  student_id: string;
  vehicle_id: string;
  status: string;
  reservation_id: string;
  started_at: string;
  ended_at: string | null;
  duration_minutes: number | null;
  start_hub_id: string;
  end_hub_id: string | null;
}
export interface ParkingBooking {
  id: string;
  student_id: string;
  private_vehicle_id: string;
  hub_id: string;
  parking_space_id: string;
  start_time: string;
  end_time: string;
  pickup_deadline: string;
  status: string;
}
export interface PrivateVehicle {
  id: string;
  student_id: string;
  plate_or_label: string;
  battery_percent: number;
}
export interface Point {
  id: string;
  hub_id: string;
  status: string;
}
export interface ChargeRequest {
  id: string;
  hub_id: string;
  vehicle_id: string;
  vehicle_type: string;
  context: string;
  status: string;
  student_id: string | null;
  parking_reservation_id: string | null;
  rental_session_id: string | null;
  charging_point_id: string | null;
  start_time: string | null;
  end_time: string | null;
  pickup_deadline: string | null;
  operator_override: boolean;
  is_interrupted: boolean;
  queued_at: string | null;
  message: string | null;
  current_battery_percent: number;
  estimated_wait_minutes?: number | null;
  queue_position?: number | null;
  priority?: { reason: string; waited_minutes: number; is_critical: boolean } | null;
}
export interface ChargeSession {
  id: string;
  request_id: string;
  charging_point_id: string;
  vehicle_id: string;
  status: string;
  initial_battery_percent: number;
  current_battery_percent: number;
  started_at: string;
  estimated_end_time: string;
  stop_reason: string | null;
}
export interface Redirect {
  origin_hub_id: string;
  intent: string;
  should_redirect: boolean;
  empty_reason: string | null;
  alternatives: Array<{
    hub_id: string;
    name: string;
    distance_meters: number;
    walk_minutes: number;
    redirect_score: number;
    reason: string;
    score_components: Record<string, number>;
  }>;
}
export interface Incident {
  id: string;
  title: string;
  description: string;
  type: string;
  severity: string;
  status: string;
  hub_id: string | null;
  owner_id: string | null;
  occurrence_count: number;
  resolution_summary: string | null;
  first_seen_at: string;
  last_seen_at: string;
  escalation_at: string;
  timeline: Array<{ at: string; actor_id: string; action: string; note: string }>;
}
export interface TransferItem {
  id: string;
  plan_id: string;
  vehicle_id: string;
  target_parking_space_id: string;
  status: string;
  note: string | null;
}
export interface Plan {
  id: string;
  source_hub_id: string;
  target_hub_id: string;
  vehicle_ids: string[];
  requested_quantity: number;
  status: string;
  created_at: string;
  simulation_origin: Record<string, unknown> | null;
  items: TransferItem[];
}
export interface Clock {
  current_time: string;
  offset_minutes: number;
  demo_enabled: boolean;
}
export type JsonRecord = Record<string, any>;
export const errorMessage = (error: unknown) =>
  error instanceof Error ? error.message : "Có lỗi xảy ra. Vui lòng thử lại.";
export const formatTime = (value: string | null | undefined) =>
  value
    ? new Intl.DateTimeFormat("vi-VN", { dateStyle: "short", timeStyle: "short" }).format(
        new Date(value),
      )
    : "—";
export const number = (value: number | null | undefined, digits = 0) =>
  value === null || value === undefined
    ? "—"
    : new Intl.NumberFormat("vi-VN", { maximumFractionDigits: digits }).format(value);
export const localInput = (value: Date) =>
  new Date(value.getTime() - value.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
export const utcInput = (value: string) => new Date(value).toISOString();
