from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class ComplianceStandard(str, Enum):
    HIPAA = "HIPAA"
    GDPR = "GDPR"
    SOX = "SOX"
    PCI_DSS = "PCI_DSS"
    SOC2 = "SOC2"


class Decision(str, Enum):
    ALLOW = "ALLOW"
    STEP_UP_MFA = "STEP_UP_MFA"
    DENY_AND_ALERT = "DENY_AND_ALERT"


ROLE_PERMISSIONS: dict[str, list[str]] = {
    "Doctor": [
        "patient_records:read",
        "patient_records:write",
        "patient_records:export",
        "non_sensitive_patient_info:read",
    ],
    "Nurse": [
        "patient_records:read",
        "non_sensitive_patient_info:read",
        "non_sensitive_patient_info:write",
    ],
    "HR_Staff": [
        "employee_hr_data:read",
        "employee_hr_data:write",
        "employee_hr_data:export",
        "non_sensitive_patient_info:read",
    ],
    "Financial_Analyst": [
        "financial_reports:read",
        "financial_reports:write",
        "financial_reports:export",
        "client_transactions:read",
        "client_transactions:export",
    ],
    "IT_Admin": [
        "system_configs:read",
        "system_configs:write",
        "system_configs:export",
        "non_sensitive_patient_info:read",
    ],
    "Intern": [
        "non_sensitive_patient_info:read",
    ],
}

RESOURCE_COMPLIANCE: dict[str, list[str]] = {
    "patient_records": [ComplianceStandard.HIPAA.value],
    "non_sensitive_patient_info": [ComplianceStandard.HIPAA.value],
    "employee_hr_data": [ComplianceStandard.GDPR.value],
    "financial_reports": [ComplianceStandard.SOX.value],
    "client_transactions": [ComplianceStandard.SOX.value, ComplianceStandard.PCI_DSS.value],
    "system_configs": [ComplianceStandard.SOC2.value],
}

RESOURCE_SENSITIVITY: dict[str, float] = {
    "patient_records": 0.95,
    "non_sensitive_patient_info": 0.40,
    "employee_hr_data": 0.75,
    "financial_reports": 0.85,
    "client_transactions": 0.95,
    "system_configs": 0.80,
}

ACTION_SEVERITY: dict[str, float] = {
    "read": 0.20,
    "write": 0.50,
    "export": 0.85,
    "delete": 1.00,
}

# Separation of Duties (SoD) pairs that should never be held simultaneously.
SOD_CONFLICTS: list[tuple[str, str, str]] = [
    (
        "employee_hr_data:write",
        "financial_reports:export",
        "SoD Conflict: HR payroll modification combined with Financial export",
    ),
    (
        "employee_hr_data:write",
        "client_transactions:read",
        "SoD Conflict: HR write access combined with Client Transaction read",
    ),
    (
        "system_configs:write",
        "patient_records:read",
        "SoD Conflict: Infrastructure config write combined with clinical PHI access",
    ),
]


@dataclass
class User:
    user_id: str
    full_name: str
    role: str
    department: str
    assigned_permissions: list[str]
    tenure_months: int
    previous_department: Optional[str] = None


@dataclass
class AccessRequest:
    request_id: str
    timestamp: datetime
    user_id: str
    role: str
    resource: str
    action: str  # read | write | export | delete
    device_trusted: bool
    ip_location: str
    ip_risk_score: float  # 0.0 to 1.0
    records_requested: int
    mfa_verified: bool

    @property
    def permission_key(self) -> str:
        return f"{self.resource}:{self.action}"


@dataclass
class EnforcementResult:
    decision: Decision
    risk_score: float
    ml_anomaly_score: float
    contextual_risk_score: float
    static_rbac_allowed: bool
    compliance_tags: list[str] = field(default_factory=list)
    xai_reasons: list[str] = field(default_factory=list)
    engine_name: str = "AI-Powered RBAC"


@dataclass
class RoleRecommendation:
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
