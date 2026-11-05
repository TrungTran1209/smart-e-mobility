const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export type ActorProfile = {
  actorId: string;
  actorName: string;
  actorRole: "STUDENT" | "OPERATOR" | "SUPERVISOR" | "EXTERNAL_SYSTEM";
};

export const ACTOR_PROFILES: Record<"student" | "operator" | "supervisor", ActorProfile> = {
  student: {
    actorId: "STU-2026-01",
    actorName: "Lê Minh Anh",
    actorRole: "STUDENT",
  },
  operator: {
    actorId: "OP-01",
    actorName: "Trần Minh Khoa",
    actorRole: "OPERATOR",
  },
  supervisor: {
    actorId: "SUP-01",
    actorName: "Nguyễn Hoàng Nam",
    actorRole: "SUPERVISOR",
  },
};

let currentActor: ActorProfile = ACTOR_PROFILES.operator;

export function setCurrentActor(actor: ActorProfile): void {
  currentActor = actor;
}

export function getCurrentActor(): ActorProfile {
  return currentActor;
}

/* ---------------- P1 Mobility Contracts (Preserved) ---------------- */

export type Hub = {
  id: string;
  name: string;
  address: string;
  latitude: number;
  longitude: number;
  active: boolean;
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
  capacity_status: string;
};

export type Vehicle = {
  id: string;
  type: "BIKE" | "MOTORBIKE";
  hub_id: string;
  parking_space_id: string | null;
  battery_percent: number;
  battery_status: string;
  low_battery: boolean;
  status: "Available" | "Reserved" | "In Use" | "Charging" | "Maintenance";
};

export type ParkingSpace = {
  id: string;
  hub_id: string;
  kind: string;
  status: "Available" | "Reserved" | "Occupied" | "Unavailable";
  vehicle_id: string | null;
};

export type ParkingResponse = {
  hub_id: string;
  counts: Record<ParkingSpace["status"], number>;
  capacity: Pick<
    Hub,
    | "total_spaces"
    | "usable_capacity"
    | "occupied"
    | "reserved"
    | "available"
    | "unavailable"
    | "spaces_available_for_return"
    | "physical_occupancy_percent"
    | "effective_utilization_percent"
    | "capacity_warning"
    | "capacity_status"
  >;
  spaces: ParkingSpace[];
};

/* ---------------- P4 Shared & Operations Contracts ---------------- */

export type SourceFreshness = {
  source: string;
  status: "FRESH" | "STALE" | "UNAVAILABLE";
  integration_mode: "LIVE_MODULE" | "MVP_SEED_FIXTURE" | "SIMULATED";
  updated_at: string | null;
  age_seconds: number | null;
  version: string;
  note: string | null;
};

export type HubChargingSummary = {
  total: number;
  available: number;
  in_use: number;
  faulty: number;
  active_sessions: number;
  queued_count: number;
};

export type HubDemandSignal = {
  active_reservations: number;
  active_trips: number;
  forecast_demand: number;
  expected_returns: number;
  safety_reserve: number;
};

export type NetworkHubRow = {
  hub_id: string;
  name: string;
  address: string;
  zone: string;
  active: boolean;
  operational_state: "CRITICAL" | "WARNING" | "UNAVAILABLE" | "NORMAL" | "INACTIVE";
  usable_capacity: number;
  total_spaces: number;
  occupied: number;
  reserved: number;
  available_spaces: number;
  unavailable_spaces: number;
  spaces_available_for_return: number;
  physical_occupancy_pct: number | null;
  effective_utilization_pct: number | null;
  capacity_warning: boolean;
  capacity_status: string;
  available_vehicles: number;
  total_vehicles: number;
  low_battery_vehicles: number;
  vehicle_status_counts: Record<string, number>;
  charging: HubChargingSummary | null;
  demand: HubDemandSignal | null;
  open_incident_count: number;
};

export type PriorityAlert = {
  alert_id: string;
  kind: "INCIDENT" | "CAPACITY_WARNING";
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  hub_id: string | null;
  resource_id: string;
  incident_id: string | null;
  title: string;
  description: string;
  timestamp: string;
};

export type NetworkOverviewResponse = {
  generated_at: string;
  filters_applied: {
    hub_id: string | null;
    zone: string;
    status: string;
    severity: string;
  };
  source_freshness: {
    P1: SourceFreshness;
    P2: SourceFreshness;
    P3: SourceFreshness;
  };
  summary: {
    total_hubs: number | null;
    active_hubs: number | null;
    inactive_hubs: number | null;
    available_vehicles: number | null;
    total_vehicles: number | null;
    vehicles_by_status: Record<string, number> | null;
    low_battery_count: number | null;
    parking_spaces: {
      total: number;
      usable: number;
      occupied: number;
      reserved: number;
      available: number;
      unavailable: number;
      available_for_return: number;
    } | null;
    capacity_warnings: number | null;
    charging: {
      total_points: number;
      available: number;
      in_use: number;
      faulty: number;
      active_sessions: number;
      scheduled_sessions: number;
      priority_queue: {
        queued_count: number;
        booking_priority_count: number;
        low_battery_priority_count: number;
        max_estimated_wait_minutes: number;
      };
    } | null;
    demand: {
      active_reservations: number;
      active_trips: number;
      forecast_demand_60m: number;
      expected_returns_60m: number;
    } | null;
    open_incidents: number;
    open_incidents_by_severity: Record<string, number>;
  };
  hubs: NetworkHubRow[];
  low_battery_vehicles: Vehicle[];
  priority_alerts: PriorityAlert[];
  data_quality_warnings: string[];
  available_zones: string[];
};

export type HubOperationalDetailResponse = {
  generated_at: string;
  source_freshness: {
    P1: SourceFreshness;
    P2: SourceFreshness;
    P3: SourceFreshness;
  };
  hub: Hub & { zone?: string };
  vehicles: Vehicle[];
  parking_spaces: ParkingSpace[];
  charging: {
    points: Array<{
      id: string;
      hub_id: string;
      connector_type: string;
      max_kw: number;
      status: "Available" | "In Use" | "Faulty";
      vehicle_id: string | null;
      fault_code?: string | null;
    }>;
    sessions: Array<{
      session_id: string;
      point_id: string;
      hub_id: string;
      vehicle_id: string;
      state: string;
      current_soc_pct: number;
      target_soc_pct: number;
      allocated_kw: number;
    }>;
    priority_queue: Array<{
      queue_id: string;
      hub_id: string;
      vehicle_id: string;
      priority_score: number;
      battery_percent: number;
      has_upcoming_booking: boolean;
      estimated_wait_minutes: number;
      reason: string;
    }>;
    counts: Record<string, number>;
  } | null;
  demand: HubDemandSignal | null;
  incidents: Array<{
    incident_id: string;
    incident_type: string;
    severity: SeverityLevel;
    status: IncidentStatusType;
    title: string;
    resource_id: string | null;
    owner_name: string | null;
    opened_at: string;
  }>;
};

export type SeverityLevel = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";

export type IncidentStatusType =
  | "NEW"
  | "ACKNOWLEDGED"
  | "INVESTIGATING"
  | "MITIGATED"
  | "RESOLVED"
  | "CLOSED";

export type IncidentTypeEnum =
  | "VEHICLE_FAILURE"
  | "CHARGER_FAILURE"
  | "HUB_OVER_CAPACITY"
  | "VEHICLE_SHORTAGE"
  | "SENSOR_DATA_ISSUE"
  | "SERVICE_OUTAGE"
  | "OTHER";

export type IncidentEventItem = {
  event_id: string;
  incident_id: string;
  source: string;
  event_type: string;
  description: string;
  payload: Record<string, unknown>;
  occurred_at: string;
  received_at: string;
  actor_id: string | null;
};

export type IncidentItem = {
  incident_id: string;
  incident_type: IncidentTypeEnum;
  severity: SeverityLevel;
  status: IncidentStatusType;
  title: string;
  description: string;
  hub_id: string | null;
  resource_type: string | null;
  resource_id: string | null;
  unlinked: boolean;
  source: string;
  occurrence_count: number;
  opened_at: string;
  last_seen_at: string;
  acknowledged_at: string | null;
  resolved_at: string | null;
  closed_at: string | null;
  owner_id: string | null;
  owner_name: string | null;
  evidence_note: string | null;
  root_cause: string | null;
  resolution_summary: string | null;
  created_by: string;
  updated_by: string;
  version: number;
  allowed_actions: string[];
  events?: IncidentEventItem[];
  deduplicated?: boolean;
  escalated?: boolean;
};

export type ConstraintCheck = {
  code: string;
  passed: boolean;
  detail: string;
};

export type SnapshotMeta = {
  snapshot_id: string;
  captured_at: string;
  checksum: string;
  horizon_minutes: number;
  source_versions: Record<string, unknown>;
  source_hashes: Record<string, string>;
};

export type HubImbalanceRow = {
  hub_id: string;
  hub_name: string;
  zone: string;
  active: boolean;
  usable_capacity: number;
  occupied: number;
  reserved: number;
  destination_capacity: number;
  current_utilization_pct: number | null;
  available_vehicles: number;
  forecast_demand: number;
  demand_source: string;
  safety_reserve: number;
  target_fleet: number;
  surplus: number;
  shortage: number;
  excluded_vehicle_counts: Record<string, number>;
};

export type RedistributionCandidate = {
  candidate_id: string;
  source_hub_id: string;
  source_hub_name: string;
  target_hub_id: string;
  target_hub_name: string;
  recommended_quantity: number;
  eligible_vehicles: Array<{
    id: string;
    type: string;
    battery_percent: number;
  }>;
  excluded_at_source: Record<string, number>;
  estimated_duration_minutes: number;
  duration_is_estimated: boolean;
  current_target_utilization_pct: number | null;
  projected_target_utilization_pct: number | null;
  shortage_before: number;
  expected_shortage_reduction: number;
  shortage_after: number;
  remaining_source_vehicles: number;
  can_approve_snapshot: boolean;
  constraint_checks: ConstraintCheck[];
  rationale: string;
};

export type RedistributionRecommendationResponse = {
  generated_at: string;
  horizon_minutes: number;
  snapshot: SnapshotMeta;
  snapshot_fresh_for_approval: boolean;
  hub_imbalance_report: HubImbalanceRow[];
  recommendations: RedistributionCandidate[];
  diagnostics: string[];
};

export type PlanStatusType =
  | "DRAFT"
  | "PROPOSED"
  | "APPROVED"
  | "IN_PROGRESS"
  | "COMPLETED"
  | "CANCELLED";

export type TransferItemStatusType =
  | "PENDING"
  | "DISPATCHED"
  | "IN_PROGRESS"
  | "ARRIVED"
  | "BLOCKED"
  | "CANCELLED";

export type SyncStatusType = "NOT_APPLICABLE" | "NOT_STARTED" | "PENDING" | "SYNCED" | "CONFLICT";

export type TransferItemDTO = {
  item_id: string;
  plan_id: string;
  vehicle_id: string;
  vehicle_type: string;
  battery_percent: number;
  source_hub_id: string;
  target_hub_id: string;
  status: TransferItemStatusType;
  p1_sync_status: SyncStatusType;
  assigned_to: string | null;
  planned_departure: string | null;
  actual_departure: string | null;
  actual_arrival: string | null;
  note: string | null;
  exception_reason: string | null;
};

export type RedistributionPlanDTO = {
  plan_id: string;
  name: string;
  status: PlanStatusType;
  horizon_minutes: number;
  snapshot_id: string;
  source_hub_id: string;
  target_hub_id: string;
  recommended_quantity: number;
  estimated_duration_minutes: number;
  duration_is_estimated: boolean;
  projected_utilization_pct: number | null;
  expected_shortage_reduction: number;
  rationale: string;
  constraint_checks: ConstraintCheck[];
  reason: string | null;
  rejection_or_cancel_reason: string | null;
  dispatch_lead: string | null;
  sync_status: SyncStatusType;
  source_run_id: string | null;
  source_recommendation_id: string | null;
  created_by: string;
  updated_by: string;
  approved_by: string | null;
  created_at: string;
  updated_at: string;
  approved_at: string | null;
  completed_at: string | null;
  version: number;
  items: TransferItemDTO[];
};

/* ---------------- P4 Simulation Contracts ---------------- */

export type ScenarioTypeEnum =
  | "DEMAND_SURGE"
  | "HUB_CAPACITY_STRESS"
  | "CHARGING_DEMAND_SURGE"
  | "CHARGER_FAILURE"
  | "VEHICLE_CLUSTERING"
  | "CUSTOM";

export type SimulationParameters = {
  demand_increase_pct: number;
  charging_demand_increase_pct: number;
  vehicle_failures: number;
  charger_failures: number;
  unavailable_parking_spaces: number;
  clustering_inflow_vehicles: number;
};

export type ScenarioTemplate = {
  template_id: string;
  scenario_type: ScenarioTypeEnum;
  name: string;
  description: string;
  default_target_hub_ids: string[];
  start_offset_minutes: number;
  duration_minutes: number;
  horizon_minutes: number;
  step_minutes: number;
  parameters: SimulationParameters;
};

export type SimulationRunDTO = {
  run_id: string;
  scenario_id: string;
  snapshot_id: string;
  status: "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED" | "CANCELLED";
  engine_version: string;
  pre_run_source_hash: string;
  post_run_source_hash: string | null;
  isolation_verified: boolean;
  started_at: string | null;
  completed_at: string | null;
  execution_ms: number | null;
  error_summary: string | null;
  cancel_reason: string | null;
  created_by: string;
  created_at: string;
  message: string;
  scenario: {
    name: string;
    scenario_type: ScenarioTypeEnum;
    description: string | null;
    target_hub_ids: string[];
    start_offset_minutes: number;
    duration_minutes: number;
    horizon_minutes: number;
    step_minutes: number;
    parameters: SimulationParameters;
  };
};

export type SimulationRecommendationDTO = {
  recommendation_id: string;
  recommendation_type: string;
  priority: number;
  priority_label: SeverityLevel;
  title: string;
  rationale: string;
  input_metrics: Record<string, unknown>;
  constraint_checks: ConstraintCheck[];
  expected_impact: Record<string, unknown>;
  action_payload: Record<string, unknown>;
  linked_plan_id: string | null;
  status: string;
  requires_live_revalidation: boolean;
};

export type SimulationDecisionDTO = {
  decision_id: string;
  run_id?: string;
  decision_type: string;
  decision_note: string;
  selected_recommendation_id: string | null;
  actor_id: string;
  actor_name: string;
  created_at: string;
};

export type SimulationResultsResponse = {
  run: SimulationRunDTO;
  snapshot: SnapshotMeta | null;
  operational_state_diverged_since_snapshot: boolean;
  revalidation_notice: string;
  baseline_kpis: Record<string, number>;
  scenario_kpis: Record<string, number>;
  deltas: Record<string, number>;
  hub_impacts: Array<{
    hub_id: string;
    hub_name: string;
    active: boolean;
    baseline: Record<string, number>;
    scenario: Record<string, number>;
    delta: Record<string, number>;
  }>;
  timeline_series: Array<{
    minute: number;
    baseline: {
      minute: number;
      available_vehicles: number;
      unmet_demand_cumulative: number;
      peak_utilization_pct: number;
      available_chargers: number;
      charging_queue: number;
    };
    scenario: {
      minute: number;
      available_vehicles: number;
      unmet_demand_cumulative: number;
      peak_utilization_pct: number;
      available_chargers: number;
      charging_queue: number;
    };
  }>;
  execution_log: Array<Record<string, unknown>>;
  recommendations: SimulationRecommendationDTO[];
  decisions: SimulationDecisionDTO[];
};

export type AuditLogItem = {
  audit_id: string;
  actor_id: string;
  actor_name: string;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string;
  old_value: Record<string, unknown> | null;
  new_value: Record<string, unknown> | null;
  reason: string | null;
  correlation_id: string | null;
  created_at: string;
};

export type NotificationItem = {
  notification_id: string;
  severity: SeverityLevel;
  category: string;
  title: string;
  message: string;
  entity_type: string;
  entity_id: string;
  is_read: boolean;
  created_at: string;
};

/* ---------------- HTTP Helpers ---------------- */

async function request<T>(
  path: string,
  init?: RequestInit,
  overrideActor?: ActorProfile,
): Promise<T> {
  const actor = overrideActor ?? currentActor;
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      "X-Actor-Id": actor.actorId,
      "X-Actor-Name": encodeURIComponent(actor.actorName),
      "X-Actor-Role": actor.actorRole,
      ...init?.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = body?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((d: { msg?: string }) => d?.msg ?? JSON.stringify(d)).join("; ")
          : `Request failed (${response.status})`;
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

function buildQuery(params: Record<string, string | number | boolean | null | undefined>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "" && v !== "ALL") {
      sp.set(k, String(v));
    }
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

/* ---------------- API Clients ---------------- */

export const mobilityApi = {
  hubs: () => request<Hub[]>("/api/v1/mobility/hubs?sort_by_utilization=true"),
  hub: (id: string) => request<Hub>(`/api/v1/mobility/hubs/${id}`),
  vehicles: (id: string, availableOnly = false) =>
    request<Vehicle[]>(`/api/v1/mobility/hubs/${id}/vehicles?available_only=${availableOnly}`),
  parking: (id: string) => request<ParkingResponse>(`/api/v1/mobility/hubs/${id}/parking-spaces`),
  setVehicleStatus: (id: string, status: string, note: string) =>
    request(`/api/v1/mobility/vehicles/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status, note }),
    }),
  setSpaceStatus: (id: string, status: string, note: string) =>
    request(`/api/v1/mobility/parking-spaces/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status, note }),
    }),
};

export const operationsApi = {
  networkOverview: (filters?: {
    hub_id?: string;
    zone?: string;
    status?: string;
    severity?: string;
  }) =>
    request<NetworkOverviewResponse>(
      `/api/v1/operations/network/overview${buildQuery(filters ?? {})}`,
    ),

  hubStatus: (hubId: string) =>
    request<HubOperationalDetailResponse>(`/api/v1/operations/hubs/${hubId}/status`),

  listIncidents: (filters?: {
    status?: string;
    severity?: string;
    hub_id?: string;
    search?: string;
    open_only?: boolean;
  }) => {
    const q: Record<string, string | boolean | undefined> = {
      severity: filters?.severity,
      hub_id: filters?.hub_id,
      search: filters?.search,
    };
    if (filters?.status && filters.status !== "ALL") {
      q.status = filters.status;
    }
    if (filters?.open_only) {
      q.open_only = true;
    }
    return request<IncidentItem[]>(`/api/v1/operations/incidents${buildQuery(q)}`);
  },

  getIncident: (incidentId: string) =>
    request<IncidentItem>(`/api/v1/operations/incidents/${incidentId}`),

  createIncident: (payload: {
    incident_type: IncidentTypeEnum;
    severity?: SeverityLevel | null;
    title: string;
    description: string;
    hub_id?: string | null;
    resource_type?: string | null;
    resource_id?: string | null;
    source?: string;
  }) =>
    request<IncidentItem>("/api/v1/operations/incidents", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  ingestExternalEvent: (payload: {
    event_type: string;
    incident_type?: IncidentTypeEnum | null;
    severity_hint?: SeverityLevel | null;
    hub_id?: string | null;
    resource_type?: string | null;
    resource_id?: string | null;
    source: string;
    description: string;
    payload?: Record<string, unknown>;
  }) =>
    request<IncidentItem>(
      "/api/v1/operations/incidents/events",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      {
        actorId: "IOT-GW-01",
        actorName: "Campus IoT Event Bus",
        actorRole: "EXTERNAL_SYSTEM",
      },
    ),

  updateIncident: (
    incidentId: string,
    payload: {
      action: string;
      owner_id?: string;
      owner_name?: string;
      note?: string;
      evidence_note?: string;
      root_cause?: string;
      resolution_summary?: string;
      target_severity?: SeverityLevel;
    },
  ) =>
    request<IncidentItem>(`/api/v1/operations/incidents/${incidentId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  generateRedistribution: (payload: {
    horizon_minutes: number;
    hub_ids?: string[];
    safety_reserve_override?: number | null;
    dispatch_capacity_override?: number | null;
    demand_overrides?: Record<string, number>;
  }) =>
    request<RedistributionRecommendationResponse>(
      "/api/v1/operations/redistribution/recommendations",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    ),

  listPlans: (statusFilter?: string) =>
    request<RedistributionPlanDTO[]>(
      `/api/v1/operations/redistribution-plans${buildQuery({ status: statusFilter })}`,
    ),

  getPlan: (planId: string) =>
    request<RedistributionPlanDTO>(`/api/v1/operations/redistribution-plans/${planId}`),

  createPlan: (payload: {
    name: string;
    source_hub_id: string;
    target_hub_id: string;
    quantity: number;
    vehicle_ids?: string[];
    horizon_minutes?: number;
    reason?: string;
    submit_immediately?: boolean;
    snapshot_id?: string;
  }) =>
    request<RedistributionPlanDTO>("/api/v1/operations/redistribution-plans", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  editPlan: (
    planId: string,
    payload: {
      name?: string;
      source_hub_id?: string;
      target_hub_id?: string;
      quantity?: number;
      vehicle_ids?: string[];
      reason: string;
    },
  ) =>
    request<RedistributionPlanDTO>(`/api/v1/operations/redistribution-plans/${planId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  transitionPlanStatus: (
    planId: string,
    payload: {
      action: "submit" | "request_changes" | "approve" | "reject" | "dispatch" | "complete" | "cancel";
      reason?: string;
      dispatch_lead?: string;
    },
  ) =>
    request<RedistributionPlanDTO>(`/api/v1/operations/redistribution-plans/${planId}/status`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  updateTransferItem: (
    planId: string,
    itemId: string,
    payload: {
      status: TransferItemStatusType;
      assigned_to?: string;
      note?: string;
      exception_reason?: string;
    },
  ) =>
    request<RedistributionPlanDTO>(
      `/api/v1/operations/redistribution-plans/${planId}/items/${itemId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
    ),

  listAuditLogs: (filters?: {
    entity_type?: string;
    entity_id?: string;
    actor_id?: string;
    action?: string;
    limit?: number;
  }) =>
    request<AuditLogItem[]>(`/api/v1/operations/audit-logs${buildQuery(filters ?? {})}`),

  listNotifications: (unreadOnly = false) =>
    request<NotificationItem[]>(
      `/api/v1/operations/notifications${buildQuery({ unread_only: unreadOnly ? true : undefined })}`,
    ),

  markNotificationRead: (notificationId: string) =>
    request<{ notification_id: string; is_read: boolean }>(
      `/api/v1/operations/notifications/${notificationId}/read`,
      { method: "PATCH" },
    ),
};

export const simulationApi = {
  templates: () => request<ScenarioTemplate[]>("/api/v1/simulations/templates"),

  listRuns: (limit = 30) =>
    request<SimulationRunDTO[]>(`/api/v1/simulations?limit=${limit}`),

  createAndRun: (payload: {
    name: string;
    scenario_type: ScenarioTypeEnum;
    description?: string;
    target_hub_ids: string[];
    start_offset_minutes: number;
    duration_minutes: number;
    horizon_minutes: number;
    step_minutes: number;
    parameters: SimulationParameters;
    snapshot_id?: string;
    defer_execution?: boolean;
  }) =>
    request<SimulationRunDTO>("/api/v1/simulations", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getRun: (runId: string) => request<SimulationRunDTO>(`/api/v1/simulations/${runId}`),

  getResults: (runId: string) =>
    request<SimulationResultsResponse>(`/api/v1/simulations/${runId}/results`),

  cancelRun: (runId: string, reason: string) =>
    request<SimulationRunDTO>(`/api/v1/simulations/${runId}/cancel`, {
      method: "POST",
      body: JSON.stringify({ reason }),
    }),

  saveDecision: (
    runId: string,
    payload: {
      decision_type: string;
      decision_note: string;
      selected_recommendation_id?: string | null;
    },
  ) =>
    request<SimulationDecisionDTO>(`/api/v1/simulations/${runId}/decisions`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createPlanDraft: (
    runId: string,
    recommendationId: string,
    payload: { name?: string; reason: string },
  ) =>
    request<RedistributionPlanDTO>(
      `/api/v1/simulations/${runId}/recommendations/${recommendationId}/create-plan-draft`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    ),

  downloadExport: async (runId: string, format: "json" | "csv" | "markdown"): Promise<void> => {
    const actor = currentActor;
    const response = await fetch(`${API_BASE}/api/v1/simulations/${runId}/export?format=${format}`, {
      headers: {
        "X-Actor-Id": actor.actorId,
        "X-Actor-Name": encodeURIComponent(actor.actorName),
        "X-Actor-Role": actor.actorRole,
      },
    });
    if (!response.ok) {
      const body = await response.json().catch(() => null);
      throw new Error(body?.detail ?? `Export failed (${response.status})`);
    }
    const blob = await response.blob();
    const ext = format === "markdown" ? "md" : format;
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${runId}_report.${ext}`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
};
