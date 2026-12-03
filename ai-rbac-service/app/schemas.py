from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class EvaluateRequest(BaseModel):
    request_id: str = "REQ-WEB-001"
    user_id: str
    full_name: Optional[str] = None
    role: str
    department: Optional[str] = None
    assigned_permissions: list[str]
    resource: str
    action: str
    hour: int = Field(ge=0, le=23, default=10)
    minute: int = Field(ge=0, le=59, default=0)
    day_of_week: int = Field(ge=0, le=6, default=2)  # 0=Mon..6=Sun
    device_trusted: bool = True
    ip_location: str = "VN-Office-HQ"
    ip_risk_score: float = Field(ge=0.0, le=1.0, default=0.08)
    records_requested: int = Field(ge=1, default=5)
    mfa_verified: bool = True


class EvaluateResponse(BaseModel):
    decision: str
    static_decision: str
    static_rbac_allowed: bool
    risk_score: float
    ml_anomaly_score: float
    contextual_risk_score: float
    compliance_tags: list[str]
    xai_reasons: list[str]
    static_reasons: list[str]


class PrivilegeCreepFindingDTO(BaseModel):
    user_id: str
    full_name: str
    role: str
    department: str
    assigned_count: int
    used_count: int
    unused_permissions: list[str]
    peer_unexpected_permissions: list[str]
    excess_ratio: float
    compliance_risks: list[str]
    recommendation: str


class ScanResponse(BaseModel):
    total_users: int
    over_privileged_users: int
    total_assigned_permissions: int
    total_excess_permissions: int
    least_privilege_compliance_pct: float
    findings: list[PrivilegeCreepFindingDTO]


class AutoRevokeRequest(BaseModel):
    user_id: Optional[str] = None


class AutoRevokeItem(BaseModel):
    user_id: str
    full_name: str
    role: str
    revoked_permissions: list[str]
    compliance_risks: list[str]
    backend_status: int
    token_version_after: Optional[int] = None


class AutoRevokeResponse(BaseModel):
    revoked_users_count: int
    total_revoked_permissions: int
    post_least_privilege_compliance_pct: float
    results: list[AutoRevokeItem]
    raw_backend_responses: list[dict[str, Any]] = Field(default_factory=list)
