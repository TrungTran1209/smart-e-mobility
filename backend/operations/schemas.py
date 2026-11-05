"""Pydantic v2 request and response schemas for P4 Operations."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field

from backend.operations.orm_models import (
    IncidentType,
    PlanStatus,
    Severity,
    SyncStatus,
    TransferItemStatus,
)


class IncidentCreateRequest(BaseModel):
    incident_type: IncidentType
    severity: Optional[Severity] = None
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=3, max_length=2000)
    hub_id: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    source: str = Field(default="OPERATOR_MANUAL", min_length=2, max_length=64)


class ExternalIncidentEventRequest(BaseModel):
    event_id: Optional[str] = None
    event_type: str = Field(min_length=3, max_length=64)
    incident_type: Optional[IncidentType] = None
    severity_hint: Optional[Severity] = None
    hub_id: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    source: str = Field(default="IOT_SIMULATOR", min_length=2, max_length=64)
    description: str = Field(min_length=3, max_length=2000)
    payload: dict[str, Any] = Field(default_factory=dict)


class IncidentUpdateRequest(BaseModel):
    action: str = Field(
        description="acknowledge | assign | start_investigation | mitigate | resolve | close | reopen | add_note | escalate"
    )
    owner_id: Optional[str] = None
    owner_name: Optional[str] = None
    note: Optional[str] = Field(default=None, max_length=2000)
    evidence_note: Optional[str] = Field(default=None, max_length=2000)
    root_cause: Optional[str] = Field(default=None, max_length=2000)
    resolution_summary: Optional[str] = Field(default=None, max_length=2000)
    target_severity: Optional[Severity] = None


class RedistributionGenerateRequest(BaseModel):
    horizon_minutes: int = Field(default=60, ge=15, le=240)
    hub_ids: Optional[list[str]] = None
    safety_reserve_override: Optional[int] = Field(default=None, ge=0, le=50)
    dispatch_capacity_override: Optional[int] = Field(default=None, ge=1, le=50)
    demand_overrides: Optional[dict[str, int]] = None


class RedistributionPlanCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=255)
    source_hub_id: str = Field(min_length=2, max_length=64)
    target_hub_id: str = Field(min_length=2, max_length=64)
    quantity: int = Field(ge=1, le=50)
    vehicle_ids: Optional[list[str]] = None
    horizon_minutes: int = Field(default=60, ge=15, le=240)
    reason: Optional[str] = Field(default=None, max_length=1000)
    submit_immediately: bool = False
    snapshot_id: Optional[str] = None


class RedistributionPlanEditRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=3, max_length=255)
    source_hub_id: Optional[str] = Field(default=None, min_length=2, max_length=64)
    target_hub_id: Optional[str] = Field(default=None, min_length=2, max_length=64)
    quantity: Optional[int] = Field(default=None, ge=1, le=50)
    vehicle_ids: Optional[list[str]] = None
    reason: str = Field(min_length=3, max_length=1000)


class RedistributionPlanStatusRequest(BaseModel):
    action: str = Field(
        description="submit | request_changes | approve | reject | dispatch | complete | cancel"
    )
    reason: Optional[str] = Field(default=None, max_length=1000)
    dispatch_lead: Optional[str] = Field(default=None, max_length=128)


class TransferItemUpdateRequest(BaseModel):
    status: TransferItemStatus
    assigned_to: Optional[str] = Field(default=None, max_length=128)
    note: Optional[str] = Field(default=None, max_length=1000)
    exception_reason: Optional[str] = Field(default=None, max_length=1000)


class ConstraintCheckDTO(BaseModel):
    code: str
    passed: bool
    detail: str


class PlanSummaryDTO(BaseModel):
    plan_id: str
    name: str
    status: PlanStatus
    sync_status: SyncStatus
    version: int
