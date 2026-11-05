-- =============================================================================
-- Migration 001: Subsystem P4 — Operations & What-if Simulation
-- Target Database: PostgreSQL 15+ (also mirrored via SQLAlchemy 2.0 ORM)
-- Ownership Boundary: Strictly P4-owned entities. Does NOT duplicate P1/P2/P3
-- master tables (Hub, Vehicle, ParkingSpace, Reservation, ChargingPoint, etc.).
-- =============================================================================

CREATE TABLE IF NOT EXISTS p4_operational_snapshots (
    snapshot_id         VARCHAR(64) PRIMARY KEY,
    captured_at         TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    source_versions     JSONB NOT NULL,
    source_freshness    JSONB NOT NULL,
    source_hashes       JSONB NOT NULL,
    payload             JSONB NOT NULL,
    checksum            VARCHAR(128) NOT NULL,
    is_immutable        BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS p4_incidents (
    incident_id         VARCHAR(64) PRIMARY KEY,
    incident_type       VARCHAR(48) NOT NULL,
    severity            VARCHAR(16) NOT NULL CHECK (severity IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    status              VARCHAR(24) NOT NULL CHECK (status IN ('NEW', 'ACKNOWLEDGED', 'INVESTIGATING', 'MITIGATED', 'RESOLVED', 'CLOSED')),
    title               VARCHAR(255) NOT NULL,
    description         TEXT NOT NULL,
    hub_id              VARCHAR(64),
    resource_type       VARCHAR(48),
    resource_id         VARCHAR(64),
    unlinked            BOOLEAN NOT NULL DEFAULT FALSE,
    source              VARCHAR(64) NOT NULL,
    occurrence_count    INTEGER NOT NULL DEFAULT 1,
    opened_at           TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at        TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    acknowledged_at     TIMESTAMPTZ,
    resolved_at         TIMESTAMPTZ,
    closed_at           TIMESTAMPTZ,
    owner_id            VARCHAR(64),
    owner_name          VARCHAR(128),
    evidence_note       TEXT,
    root_cause          TEXT,
    resolution_summary  TEXT,
    created_by          VARCHAR(64) NOT NULL,
    updated_by          VARCHAR(64),
    version             INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_p4_incidents_status_severity
    ON p4_incidents (status, severity, opened_at DESC);
CREATE INDEX IF NOT EXISTS idx_p4_incidents_resource_dedup
    ON p4_incidents (hub_id, resource_type, resource_id, incident_type, status);

CREATE TABLE IF NOT EXISTS p4_incident_events (
    event_id            VARCHAR(64) PRIMARY KEY,
    incident_id         VARCHAR(64) NOT NULL REFERENCES p4_incidents(incident_id) ON DELETE RESTRICT,
    source              VARCHAR(64) NOT NULL,
    event_type          VARCHAR(64) NOT NULL,
    description         TEXT NOT NULL,
    payload             JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at         TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    received_at         TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    actor_id            VARCHAR(64)
);

CREATE INDEX IF NOT EXISTS idx_p4_incident_events_timeline
    ON p4_incident_events (incident_id, occurred_at ASC);

CREATE TABLE IF NOT EXISTS p4_redistribution_plans (
    plan_id                     VARCHAR(64) PRIMARY KEY,
    name                        VARCHAR(255) NOT NULL,
    status                      VARCHAR(24) NOT NULL CHECK (status IN ('DRAFT', 'PROPOSED', 'APPROVED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')),
    horizon_minutes             INTEGER NOT NULL,
    snapshot_id                 VARCHAR(64) REFERENCES p4_operational_snapshots(snapshot_id),
    source_hub_id               VARCHAR(64) NOT NULL,
    target_hub_id               VARCHAR(64) NOT NULL,
    recommended_quantity        INTEGER NOT NULL,
    estimated_duration_minutes  INTEGER NOT NULL,
    projected_utilization_pct   DOUBLE PRECISION,
    expected_shortage_reduction INTEGER NOT NULL DEFAULT 0,
    rationale                   TEXT NOT NULL,
    constraint_checks           JSONB NOT NULL DEFAULT '[]'::jsonb,
    reason                      TEXT,
    rejection_or_cancel_reason  TEXT,
    dispatch_Lead               VARCHAR(128),
    sync_status                 VARCHAR(32) NOT NULL DEFAULT 'NOT_APPLICABLE',
    source_run_id               VARCHAR(64),
    source_recommendation_id    VARCHAR(64),
    created_by                  VARCHAR(64) NOT NULL,
    updated_by                  VARCHAR(64),
    approved_by                 VARCHAR(64),
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    approved_at                 TIMESTAMPTZ,
    completed_at                TIMESTAMPTZ,
    version                     INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_p4_redistribution_plans_status
    ON p4_redistribution_plans (status, created_at DESC);

CREATE TABLE IF NOT EXISTS p4_transfer_items (
    item_id             VARCHAR(64) PRIMARY KEY,
    plan_id             VARCHAR(64) NOT NULL REFERENCES p4_redistribution_plans(plan_id) ON DELETE CASCADE,
    vehicle_id          VARCHAR(64) NOT NULL,
    vehicle_type        VARCHAR(32),
    battery_percent     INTEGER,
    source_hub_id       VARCHAR(64) NOT NULL,
    target_hub_id       VARCHAR(64) NOT NULL,
    status              VARCHAR(24) NOT NULL CHECK (status IN ('PENDING', 'DISPATCHED', 'IN_PROGRESS', 'ARRIVED', 'BLOCKED', 'CANCELLED')),
    p1_sync_status      VARCHAR(32) NOT NULL DEFAULT 'NOT_STARTED',
    assigned_to         VARCHAR(128),
    planned_departure   TIMESTAMPTZ,
    actual_departure    TIMESTAMPTZ,
    actual_arrival      TIMESTAMPTZ,
    note                TEXT,
    exception_reason    TEXT
);

CREATE INDEX IF NOT EXISTS idx_p4_transfer_items_plan
    ON p4_transfer_items (plan_id, status);

CREATE TABLE IF NOT EXISTS p4_simulation_scenarios (
    scenario_id         VARCHAR(64) PRIMARY KEY,
    name                VARCHAR(255) NOT NULL,
    scenario_type       VARCHAR(48) NOT NULL CHECK (scenario_type IN ('DEMAND_SURGE', 'HUB_CAPACITY_STRESS', 'CHARGING_DEMAND_SURGE', 'CHARGER_FAILURE', 'VEHICLE_CLUSTERING', 'CUSTOM')),
    description         TEXT,
    target_hub_ids      JSONB NOT NULL DEFAULT '[]'::jsonb,
    parameters          JSONB NOT NULL DEFAULT '{}'::jsonb,
    start_offset_minutes INTEGER NOT NULL DEFAULT 0,
    duration_minutes    INTEGER NOT NULL DEFAULT 60,
    horizon_minutes     INTEGER NOT NULL DEFAULT 120,
    step_minutes        INTEGER NOT NULL DEFAULT 5,
    is_template         BOOLEAN NOT NULL DEFAULT FALSE,
    created_by          VARCHAR(64) NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS p4_simulation_runs (
    run_id                  VARCHAR(64) PRIMARY KEY,
    scenario_id             VARCHAR(64) NOT NULL REFERENCES p4_simulation_scenarios(scenario_id) ON DELETE RESTRICT,
    snapshot_id             VARCHAR(64) NOT NULL REFERENCES p4_operational_snapshots(snapshot_id) ON DELETE RESTRICT,
    status                  VARCHAR(24) NOT NULL CHECK (status IN ('DRAFT', 'QUEUED', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED')),
    engine_version          VARCHAR(32) NOT NULL,
    scenario_snapshot_json  JSONB NOT NULL,
    pre_run_source_hash     VARCHAR(128) NOT NULL,
    post_run_source_hash    VARCHAR(128),
    isolation_verified      BOOLEAN NOT NULL DEFAULT FALSE,
    started_at              TIMESTAMPTZ,
    completed_at            TIMESTAMPTZ,
    execution_ms            INTEGER,
    error_summary           TEXT,
    cancel_reason           TEXT,
    created_by              VARCHAR(64) NOT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_p4_simulation_runs_status
    ON p4_simulation_runs (status, created_at DESC);

CREATE TABLE IF NOT EXISTS p4_simulation_results (
    result_id           VARCHAR(64) PRIMARY KEY,
    run_id              VARCHAR(64) NOT NULL UNIQUE REFERENCES p4_simulation_runs(run_id) ON DELETE CASCADE,
    baseline_kpis       JSONB NOT NULL,
    scenario_kpis       JSONB NOT NULL,
    deltas              JSONB NOT NULL,
    hub_impacts         JSONB NOT NULL,
    timeline_series     JSONB NOT NULL,
    execution_log       JSONB NOT NULL,
    generated_at        TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS p4_simulation_recommendations (
    recommendation_id   VARCHAR(64) PRIMARY KEY,
    result_id           VARCHAR(64) NOT NULL REFERENCES p4_simulation_results(result_id) ON DELETE CASCADE,
    run_id              VARCHAR(64) NOT NULL REFERENCES p4_simulation_runs(run_id) ON DELETE CASCADE,
    recommendation_type VARCHAR(48) NOT NULL,
    priority            INTEGER NOT NULL,
    priority_label      VARCHAR(16) NOT NULL,
    title               VARCHAR(255) NOT NULL,
    rationale           TEXT NOT NULL,
    input_metrics       JSONB NOT NULL,
    constraint_checks   JSONB NOT NULL,
    expected_impact     JSONB NOT NULL,
    action_payload      JSONB NOT NULL,
    linked_plan_id      VARCHAR(64),
    status              VARCHAR(24) NOT NULL DEFAULT 'PROPOSED'
);

CREATE TABLE IF NOT EXISTS p4_simulation_decisions (
    decision_id         VARCHAR(64) PRIMARY KEY,
    run_id              VARCHAR(64) NOT NULL REFERENCES p4_simulation_runs(run_id) ON DELETE CASCADE,
    decision_type       VARCHAR(48) NOT NULL,
    decision_note       TEXT NOT NULL,
    selected_recommendation_id VARCHAR(64),
    actor_id            VARCHAR(64) NOT NULL,
    actor_name          VARCHAR(128) NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS p4_notifications (
    notification_id     VARCHAR(64) PRIMARY KEY,
    severity            VARCHAR(16) NOT NULL,
    category            VARCHAR(48) NOT NULL,
    title               VARCHAR(255) NOT NULL,
    message             TEXT NOT NULL,
    entity_type         VARCHAR(48) NOT NULL,
    entity_id           VARCHAR(64) NOT NULL,
    is_read             BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS p4_audit_logs (
    audit_id            VARCHAR(64) PRIMARY KEY,
    actor_id            VARCHAR(64) NOT NULL,
    actor_name          VARCHAR(128) NOT NULL,
    actor_role          VARCHAR(32) NOT NULL,
    action              VARCHAR(64) NOT NULL,
    entity_type         VARCHAR(48) NOT NULL,
    entity_id           VARCHAR(64) NOT NULL,
    old_value           JSONB,
    new_value           JSONB,
    reason              TEXT,
    correlation_id      VARCHAR(64),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_p4_audit_logs_lookup
    ON p4_audit_logs (entity_type, entity_id, created_at DESC);

