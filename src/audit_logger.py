from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from src.models import AccessRequest, Decision, EnforcementResult, User


class AuditLogger:
    """Automated Compliance Audit Trail logger (HIPAA, GDPR, SOX, PCI-DSS, SOC2)."""

    COLUMNS = [
        "timestamp",
        "event_type",
        "request_id",
        "user_id",
        "full_name",
        "role",
        "resource",
        "action",
        "compliance_tags",
        "static_decision",
        "ai_decision",
        "risk_score",
        "ml_anomaly_score",
        "ip_location",
        "device_trusted",
        "summary",
    ]

    def __init__(self, log_path: Optional[str] = "data/audit_trail.jsonl", persist: bool = True) -> None:
        self.log_path = Path(log_path) if log_path else None
        self.persist = persist and (self.log_path is not None)
        self._records: list[dict[str, Any]] = []

    def _append_record(self, record: dict[str, Any]) -> None:
        self._records.append(record)
        if self.persist and self.log_path is not None:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def log_decision(
        self,
        request: AccessRequest,
        user: User,
        static_res: EnforcementResult,
        ai_res: EnforcementResult,
    ) -> dict[str, Any]:
        """Record an access evaluation comparing Static RBAC and AI-RBAC."""
        record = {
            "timestamp": request.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": "ACCESS_EVALUATION",
            "request_id": request.request_id,
            "user_id": user.user_id,
            "full_name": user.full_name,
            "role": user.role,
            "resource": request.resource,
            "action": request.action,
            "compliance_tags": list(ai_res.compliance_tags),
            "static_decision": static_res.decision.value,
            "ai_decision": ai_res.decision.value,
            "risk_score": round(ai_res.risk_score, 4),
            "ml_anomaly_score": round(ai_res.ml_anomaly_score, 4),
            "ip_location": request.ip_location,
            "device_trusted": request.device_trusted,
            "summary": ai_res.xai_reasons[0] if ai_res.xai_reasons else "",
        }
        self._append_record(record)
        return record

    def log_remediation(
        self,
        user_id: str,
        full_name: str,
        role: str,
        revoked_permissions: list[str],
        compliance_tags: list[str],
    ) -> dict[str, Any]:
        """Record an automated Privilege Creep remediation event."""
        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": "PRIVILEGE_REMEDIATION",
            "request_id": f"REM-{len(self._records) + 1:04d}",
            "user_id": user_id,
            "full_name": full_name,
            "role": role,
            "resource": ", ".join(revoked_permissions) if revoked_permissions else "none",
            "action": "auto_revoke",
            "compliance_tags": list(compliance_tags),
            "static_decision": "N/A",
            "ai_decision": "REMEDIATED",
            "risk_score": 0.0,
            "ml_anomaly_score": 0.0,
            "ip_location": "IAM-Control-Plane",
            "device_trusted": True,
            "summary": f"Thu hồi tự động {len(revoked_permissions)} quyền dư thừa: {', '.join(revoked_permissions)}",
        }
        self._append_record(record)
        return record

    def to_dataframe(self) -> pd.DataFrame:
        if not self._records:
            return pd.DataFrame(columns=self.COLUMNS)
        df = pd.DataFrame(self._records)
        df["compliance_tags_str"] = df["compliance_tags"].apply(
            lambda tags: ", ".join(tags) if isinstance(tags, list) else str(tags)
        )
        return df.iloc[::-1].reset_index(drop=True)

    def filter_logs(
        self,
        compliance: Optional[str] = None,
        decision: Optional[str] = None,
    ) -> pd.DataFrame:
        df = self.to_dataframe()
        if df.empty:
            return df
        if compliance and compliance != "ALL":
            df = df[df["compliance_tags"].apply(lambda tags: compliance in tags)]
        if decision and decision != "ALL":
            df = df[df["ai_decision"] == decision]
        return df.reset_index(drop=True)

    def get_compliance_kpis(self) -> dict[str, Any]:
        total = len(self._records)
        blocked = sum(1 for r in self._records if r["ai_decision"] == Decision.DENY_AND_ALERT.value)
        mfa = sum(1 for r in self._records if r["ai_decision"] == Decision.STEP_UP_MFA.value)
        remediations = sum(1 for r in self._records if r["event_type"] == "PRIVILEGE_REMEDIATION")
        static_missed = sum(
            1
            for r in self._records
            if r["event_type"] == "ACCESS_EVALUATION"
            and r["static_decision"] == Decision.ALLOW.value
            and r["ai_decision"] != Decision.ALLOW.value
        )
        return {
            "total_events": total,
            "blocked_violations": blocked,
            "step_up_mfa": mfa,
            "remediations": remediations,
            "caught_beyond_static_rbac": static_missed,
        }

    def clear(self) -> None:
        self._records.clear()
        if self.persist and self.log_path is not None and self.log_path.exists():
            self.log_path.unlink()
