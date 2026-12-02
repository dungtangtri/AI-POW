from __future__ import annotations

import math
from typing import Any, Protocol

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from src.models import (
    ACTION_SEVERITY,
    RESOURCE_COMPLIANCE,
    RESOURCE_SENSITIVITY,
    ROLE_PERMISSIONS,
    AccessRequest,
    Decision,
    EnforcementResult,
    PrivilegeCreepFinding,
    User,
)


class PolicyEvaluator(Protocol):
    def evaluate_static_rbac(self, request: AccessRequest, user: User) -> EnforcementResult: ...
    def evaluate_ai_rbac(self, request: AccessRequest, user: User) -> EnforcementResult: ...


def _extract_feature_row(
    timestamp: pd.Timestamp | Any,
    device_trusted: bool,
    ip_risk_score: float,
    resource: str,
    action: str,
    records_requested: int,
) -> list[float]:
    hour = float(timestamp.hour) + float(timestamp.minute) / 60.0
    angle = 2.0 * math.pi * (hour / 24.0)
    hour_sin = math.sin(angle)
    hour_cos = math.cos(angle)
    is_off_hours = 1.0 if (timestamp.hour < 7 or timestamp.hour >= 20) else 0.0
    is_weekend = 1.0 if timestamp.weekday() >= 5 else 0.0
    trusted_val = 1.0 if device_trusted else 0.0
    sensitivity = RESOURCE_SENSITIVITY.get(resource, 0.5)
    action_sev = ACTION_SEVERITY.get(action, 0.5)
    log_records = math.log1p(max(0, int(records_requested)))
    return [
        hour_sin,
        hour_cos,
        is_off_hours,
        is_weekend,
        trusted_val,
        float(ip_risk_score),
        sensitivity,
        action_sev,
        log_records,
    ]


class UEBAAnomalyDetector:
    """User & Entity Behavior Analytics (UEBA) detector backed by Isolation Forest."""

    def __init__(self, contamination: float = 0.05, random_state: int = 42) -> None:
        self.model = IsolationForest(
            n_estimators=150,
            contamination=contamination,
            random_state=random_state,
        )
        self._is_fitted: bool = False
        self._low: float = -0.15
        self._high: float = 0.15

    def fit(self, historical_df: pd.DataFrame) -> UEBAAnomalyDetector:
        """Fit Isolation Forest on normal historical access logs."""
        features = [
            _extract_feature_row(
                timestamp=pd.Timestamp(row.timestamp),
                device_trusted=bool(row.device_trusted),
                ip_risk_score=float(row.ip_risk_score),
                resource=str(row.resource),
                action=str(row.action),
                records_requested=int(row.records_requested),
            )
            for row in historical_df.itertuples(index=False)
        ]
        X = np.asarray(features, dtype=float)
        self.model.fit(X)
        raw_scores = -self.model.decision_function(X)
        self._low = float(np.percentile(raw_scores, 10))
        self._high = float(np.percentile(raw_scores, 99)) + 0.12
        self._is_fitted = True
        return self

    def score_request(self, request: AccessRequest) -> float:
        """Return calibrated anomaly score in [0.0, 1.0] (higher = more anomalous)."""
        if not self._is_fitted:
            raise RuntimeError("UEBAAnomalyDetector must be fitted before scoring requests.")
        vec = np.asarray(
            [
                _extract_feature_row(
                    timestamp=request.timestamp,
                    device_trusted=request.device_trusted,
                    ip_risk_score=request.ip_risk_score,
                    resource=request.resource,
                    action=request.action,
                    records_requested=request.records_requested,
                )
            ],
            dtype=float,
        )
        raw = float(-self.model.decision_function(vec)[0])
        span = max(0.05, self._high - self._low)
        normalized = (raw - self._low) / span
        return float(np.clip(normalized, 0.0, 1.0))


class PrivilegeCreepAnalyzer:
    """Detects excess/unused permissions against usage logs and peer-group baselines."""

    def analyze(
        self,
        users: list[User],
        historical_logs_df: pd.DataFrame,
    ) -> list[PrivilegeCreepFinding]:
        # Build per-user actually used permission sets from historical logs
        used_by_user: dict[str, set[str]] = {}
        for user in users:
            user_logs = historical_logs_df[historical_logs_df["user_id"] == user.user_id]
            used_by_user[user.user_id] = set(user_logs["permission_key"].tolist())

        # Compute peer-group baseline per role (permissions used by >= 50% of peers in role)
        peer_baselines: dict[str, set[str]] = {}
        roles = sorted({u.role for u in users})
        for role in roles:
            role_users = [u for u in users if u.role == role]
            perm_counts: dict[str, int] = {}
            for ru in role_users:
                for p in used_by_user.get(ru.user_id, set()):
                    perm_counts[p] = perm_counts.get(p, 0) + 1
            threshold = max(1, math.ceil(0.5 * len(role_users)))
            baseline = {p for p, c in perm_counts.items() if c >= threshold}
            # Fallback to canonical role permissions if logs are sparse
            peer_baselines[role] = baseline or set(ROLE_PERMISSIONS.get(role, []))

        findings: list[PrivilegeCreepFinding] = []
        for user in users:
            assigned_set = set(user.assigned_permissions)
            used_set = used_by_user.get(user.user_id, set())
            baseline_set = peer_baselines.get(user.role, set())

            unused = sorted(assigned_set - used_set)
            peer_unexpected = sorted(assigned_set - baseline_set)
            excess_union = sorted(set(unused) | set(peer_unexpected))

            if excess_union:
                excess_ratio = round(len(excess_union) / max(1, len(assigned_set)), 3)
                compliance_risks = sorted(
                    {
                        std
                        for perm in excess_union
                        for std in RESOURCE_COMPLIANCE.get(perm.split(":")[0], [])
                    }
                )
                prev_note = (
                    f" (còn tồn dư quyền từ bộ phận cũ: {user.previous_department})"
                    if user.previous_department
                    else ""
                )
                findings.append(
                    PrivilegeCreepFinding(
                        user_id=user.user_id,
                        full_name=user.full_name,
                        role=user.role,
                        department=user.department,
                        assigned_count=len(assigned_set),
                        used_count=len(used_set),
                        unused_permissions=unused,
                        peer_unexpected_permissions=peer_unexpected,
                        excess_ratio=excess_ratio,
                        compliance_risks=compliance_risks,
                        recommendation=(
                            f"Thu hồi {len(excess_union)} quyền dư thừa để đưa về chuẩn Least Privilege"
                            f"{prev_note}."
                        ),
                    )
                )
        return findings

    def revoke_excess_permissions(
        self,
        users: list[User],
        user_id: str,
        findings: list[PrivilegeCreepFinding],
    ) -> tuple[list[User], list[str]]:
        """Remove detected unused/peer-unexpected permissions for a user."""
        target_finding = next((f for f in findings if f.user_id == user_id), None)
        if target_finding is None:
            return users, []

        to_revoke = sorted(
            set(target_finding.unused_permissions) | set(target_finding.peer_unexpected_permissions)
        )
        revoke_set = set(to_revoke)
        updated_users: list[User] = []
        for u in users:
            if u.user_id == user_id:
                new_perms = [p for p in u.assigned_permissions if p not in revoke_set]
                updated_users.append(
                    User(
                        user_id=u.user_id,
                        full_name=u.full_name,
                        role=u.role,
                        department=u.department,
                        assigned_permissions=new_perms,
                        tenure_months=u.tenure_months,
                        previous_department=u.previous_department,
                    )
                )
            else:
                updated_users.append(u)
        return updated_users, to_revoke


def _compute_metrics(y_true: list[bool], y_pred: list[bool], labels: list[dict[str, Any]]) -> dict[str, Any]:
    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt and yp)
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if not yt and yp)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt and not yp)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if not yt and not yp)

    total = len(y_true)
    accuracy = (tp + tn) / total if total else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0

    insider_indices = [i for i, lbl in enumerate(labels) if lbl["label"] == "insider_anomaly"]
    rbac_indices = [i for i, lbl in enumerate(labels) if lbl["label"] == "rbac_violation"]

    insider_caught = sum(1 for i in insider_indices if y_pred[i])
    rbac_caught = sum(1 for i in rbac_indices if y_pred[i])

    return {
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "fpr": round(fpr, 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "insider_caught": insider_caught,
        "insider_total": len(insider_indices),
        "insider_recall": round(insider_caught / len(insider_indices), 4) if insider_indices else 0.0,
        "rbac_caught": rbac_caught,
        "rbac_total": len(rbac_indices),
        "rbac_recall": round(rbac_caught / len(rbac_indices), 4) if rbac_indices else 0.0,
    }


def evaluate_benchmark(
    policy_engine: PolicyEvaluator,
    users_map: dict[str, User],
    benchmark_requests: list[AccessRequest],
    benchmark_labels: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare Static RBAC vs AI-Powered RBAC across 300 labeled benchmark requests."""
    y_true = [bool(lbl["is_attack"]) for lbl in benchmark_labels]
    static_pred: list[bool] = []
    ai_pred: list[bool] = []
    ai_hard_block: list[bool] = []

    for req in benchmark_requests:
        user = users_map[req.user_id]
        s_res = policy_engine.evaluate_static_rbac(req, user)
        a_res = policy_engine.evaluate_ai_rbac(req, user)
        static_pred.append(s_res.decision != Decision.ALLOW)
        ai_pred.append(a_res.decision != Decision.ALLOW)
        ai_hard_block.append(a_res.decision == Decision.DENY_AND_ALERT)

    return {
        "total_requests": len(benchmark_requests),
        "static_rbac": _compute_metrics(y_true, static_pred, benchmark_labels),
        "ai_rbac": _compute_metrics(y_true, ai_pred, benchmark_labels),
        "ai_hard_block_only": _compute_metrics(y_true, ai_hard_block, benchmark_labels),
    }
