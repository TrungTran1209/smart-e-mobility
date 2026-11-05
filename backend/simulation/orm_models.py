"""SQLAlchemy ORM models for P4 What-if Simulation domain."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.shared.contracts import utc_now
from backend.shared.database import Base


class ScenarioType(str, Enum):
    DEMAND_SURGE = "DEMAND_SURGE"
    HUB_CAPACITY_STRESS = "HUB_CAPACITY_STRESS"
    CHARGING_DEMAND_SURGE = "CHARGING_DEMAND_SURGE"
    CHARGER_FAILURE = "CHARGER_FAILURE"
    VEHICLE_CLUSTERING = "VEHICLE_CLUSTERING"
    CUSTOM = "CUSTOM"


class SimulationRunStatus(str, Enum):
    DRAFT = "DRAFT"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class RecommendationType(str, Enum):
    REDISTRIBUTION = "REDISTRIBUTION"
    CHARGING_POLICY = "CHARGING_POLICY"
    CAPACITY_MITIGATION = "CAPACITY_MITIGATION"
    MAINTENANCE_DISPATCH = "MAINTENANCE_DISPATCH"


class SimulationScenarioORM(Base):
    __tablename__ = "p4_simulation_scenarios"

    scenario_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    scenario_type: Mapped[str] = mapped_column(String(48), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    target_hub_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    parameters: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    start_offset_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    horizon_minutes: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    step_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    is_template: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class SimulationRunORM(Base):
    __tablename__ = "p4_simulation_runs"

    run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    scenario_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("p4_simulation_scenarios.scenario_id"), nullable=False
    )
    snapshot_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("p4_operational_snapshots.snapshot_id"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(24), default=SimulationRunStatus.QUEUED.value, nullable=False
    )
    engine_version: Mapped[str] = mapped_column(String(32), nullable=False)
    scenario_snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    pre_run_source_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    post_run_source_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    isolation_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    execution_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cancel_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    result: Mapped[Optional[SimulationResultORM]] = relationship(
        "SimulationResultORM",
        back_populates="run",
        uselist=False,
        cascade="all, delete-orphan",
    )
    recommendations: Mapped[list[SimulationRecommendationORM]] = relationship(
        "SimulationRecommendationORM",
        back_populates="run",
        order_by="SimulationRecommendationORM.priority.asc()",
        cascade="all, delete-orphan",
    )
    decisions: Mapped[list[SimulationDecisionORM]] = relationship(
        "SimulationDecisionORM",
        back_populates="run",
        order_by="SimulationDecisionORM.created_at.desc()",
        cascade="all, delete-orphan",
    )


class SimulationResultORM(Base):
    __tablename__ = "p4_simulation_results"

    result_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("p4_simulation_runs.run_id"), unique=True, nullable=False
    )
    baseline_kpis: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    scenario_kpis: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    deltas: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    hub_impacts: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    timeline_series: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    execution_log: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    run: Mapped[SimulationRunORM] = relationship("SimulationRunORM", back_populates="result")


class SimulationRecommendationORM(Base):
    __tablename__ = "p4_simulation_recommendations"

    recommendation_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    result_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("p4_simulation_results.result_id"), nullable=False
    )
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("p4_simulation_runs.run_id"), nullable=False
    )
    recommendation_type: Mapped[str] = mapped_column(String(48), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False)
    priority_label: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    input_metrics: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    constraint_checks: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    expected_impact: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    action_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    linked_plan_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="PROPOSED", nullable=False)

    run: Mapped[SimulationRunORM] = relationship("SimulationRunORM", back_populates="recommendations")


class SimulationDecisionORM(Base):
    __tablename__ = "p4_simulation_decisions"

    decision_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("p4_simulation_runs.run_id"), nullable=False
    )
    decision_type: Mapped[str] = mapped_column(String(48), nullable=False)
    decision_note: Mapped[str] = mapped_column(Text, nullable=False)
    selected_recommendation_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_name: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    run: Mapped[SimulationRunORM] = relationship("SimulationRunORM", back_populates="decisions")

