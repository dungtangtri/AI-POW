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


class RoleRecommendationDTO(BaseModel):
    user_id: str
    full_name: str
    current_role: str
    recommended_role: str
    confidence: float
    department: str
    assigned_count: int
    canonical_count: int
    extra_permissions: list[str]
    missing_permissions: list[str]
    compliance_tags: list[str]
    top_features: list[str]
    role_aligned: bool
    recommendation: str


class RoleScanResponse(BaseModel):
    total_users: int
    misaligned_users: int
    total_assigned_permissions: int
    total_extra_permissions: int
    role_alignment_pct: float
    model_cv_accuracy: float
    model_macro_f1: float
    recommendations: list[RoleRecommendationDTO]


class RoleSyncRequest(BaseModel):
    user_id: Optional[str] = None


class RoleSyncItem(BaseModel):
    user_id: str
    full_name: str
    role: str
    revoked_permissions: list[str]
    compliance_risks: list[str]
    backend_status: int
    token_version_after: Optional[int] = None


class RoleSyncResponse(BaseModel):
    synced_users_count: int
    total_revoked_permissions: int
    post_role_alignment_pct: float
    results: list[RoleSyncItem]
    raw_backend_responses: list[dict[str, Any]] = Field(default_factory=list)
