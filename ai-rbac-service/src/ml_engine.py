from __future__ import annotations

import math
from typing import Any, Protocol

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold

from src.models import (
    ACTION_SEVERITY,
    RESOURCE_COMPLIANCE,
    RESOURCE_SENSITIVITY,
    ROLE_PERMISSIONS,
    AccessRequest,
    Decision,
    EnforcementResult,
    RoleRecommendation,
    User,
)

BEHAVIOR_RESOURCES: list[str] = [
    "patient_records",
    "non_sensitive_patient_info",
    "employee_hr_data",
    "financial_reports",
    "client_transactions",
    "system_configs",
]
BEHAVIOR_ACTIONS: list[str] = ["read", "write", "export", "delete"]
ROLE_FEATURE_NAMES: list[str] = [f"res:{r}" for r in BEHAVIOR_RESOURCES] + [
    f"act:{a}" for a in BEHAVIOR_ACTIONS
]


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


def _extract_role_behavior_vector(permission_keys: list[str]) -> list[float]:
    """Build a 10-dim normalized behavioral profile over 6 resources and 4 actions."""
    res_counts = {r: 0.0 for r in BEHAVIOR_RESOURCES}
    act_counts = {a: 0.0 for a in BEHAVIOR_ACTIONS}
    for key in permission_keys:
        if ":" not in key:
            continue
        res, act = key.split(":", 1)
        if res in res_counts:
            res_counts[res] += 1.0
        if act in act_counts:
            act_counts[act] += 1.0

    total_res = sum(res_counts.values()) or 1.0
    total_act = sum(act_counts.values()) or 1.0
    return [res_counts[r] / total_res for r in BEHAVIOR_RESOURCES] + [
        act_counts[a] / total_act for a in BEHAVIOR_ACTIONS
    ]


class RoleRecommender:
    """Phase 1 (Defining Roles & Access Policies): Random Forest Classifier for role recommendation."""

    def __init__(self, n_estimators: int = 100, random_state: int = 42, windows_per_user: int = 6) -> None:
        self.model = RandomForestClassifier(
            n_estimators=n_estimators,
            random_state=random_state,
        )
        self.windows_per_user = windows_per_user
        self._random_state = random_state
        self._is_fitted: bool = False
        self.cv_accuracy_: float = 0.0
        self.cv_macro_f1_: float = 0.0

    def fit(self, users: list[User], historical_logs_df: pd.DataFrame) -> RoleRecommender:
        """Train Random Forest on behavioral log windows of enterprise users across roles."""
        X_rows: list[list[float]] = []
        y_rows: list[str] = []

        for user in users:
            user_logs = historical_logs_df[historical_logs_df["user_id"] == user.user_id]
            if "timestamp" in user_logs.columns and len(user_logs) > 0:
                user_logs = user_logs.sort_values("timestamp")
            perm_keys = user_logs["permission_key"].astype(str).tolist() if len(user_logs) > 0 else []

            if len(perm_keys) >= self.windows_per_user:
                chunks = np.array_split(np.array(perm_keys, dtype=object), self.windows_per_user)
                for chunk in chunks:
                    X_rows.append(_extract_role_behavior_vector(chunk.tolist()))
                    y_rows.append(user.role)
            else:
                seed_perms = perm_keys or list(ROLE_PERMISSIONS.get(user.role, user.assigned_permissions))
                X_rows.append(_extract_role_behavior_vector(seed_perms))
                y_rows.append(user.role)

        X = np.asarray(X_rows, dtype=float)
        y = np.asarray(y_rows)

        # Evaluate 5-fold stratified cross-validation when enough samples per class exist
        unique_classes, counts = np.unique(y, return_counts=True)
        n_splits = min(5, int(counts.min())) if len(unique_classes) > 1 else 0
        if n_splits >= 2:
            skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=self._random_state)
            oof_preds = np.empty_like(y)
            for train_idx, val_idx in skf.split(X, y):
                fold_clf = RandomForestClassifier(
                    n_estimators=self.model.n_estimators,
                    random_state=self._random_state,
                )
                fold_clf.fit(X[train_idx], y[train_idx])
                oof_preds[val_idx] = fold_clf.predict(X[val_idx])
            self.cv_accuracy_ = round(float(accuracy_score(y, oof_preds)), 4)
            self.cv_macro_f1_ = round(float(f1_score(y, oof_preds, average="macro")), 4)

        self.model.fit(X, y)
        self._is_fitted = True
        return self

    def recommend_all(
        self,
        users: list[User],
        historical_logs_df: pd.DataFrame,
    ) -> list[RoleRecommendation]:
        """Recommend optimal role & highlight out-of-role permissions per user (Phase 1 -> Phase 2)."""
        if not self._is_fitted:
            raise RuntimeError("RoleRecommender must be fitted before calling recommend_all().")

        classes = list(self.model.classes_)
        recommendations: list[RoleRecommendation] = []

        for user in users:
            if len(historical_logs_df) > 0:
                user_logs = historical_logs_df[historical_logs_df["user_id"] == user.user_id]
                perm_keys = user_logs["permission_key"].astype(str).tolist()
            else:
                perm_keys = []

            profile_source = perm_keys or list(user.assigned_permissions)
            vec = np.asarray([_extract_role_behavior_vector(profile_source)], dtype=float)
            probs = self.model.predict_proba(vec)[0]
            best_idx = int(np.argmax(probs))
            rec_role = str(classes[best_idx])
            confidence = round(float(probs[best_idx]), 4)

            canonical_set = set(ROLE_PERMISSIONS.get(rec_role, []))
            assigned_set = set(user.assigned_permissions)
            extra_perms = sorted(assigned_set - canonical_set)
            missing_perms = sorted(canonical_set - assigned_set)

            # Top contributing resources/actions in user's observed profile
            res_counts: dict[str, int] = {}
            for key in profile_source:
                if ":" in key:
                    res = key.split(":", 1)[0]
                    res_counts[res] = res_counts.get(res, 0) + 1
            top_features = [
                f"{res} ({cnt})"
                for res, cnt in sorted(res_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:2]
            ]

            compliance_tags = sorted(
                {
                    std
                    for perm in (extra_perms or list(canonical_set))
                    for std in RESOURCE_COMPLIANCE.get(perm.split(":")[0], [])
                }
            )
            aligned = len(extra_perms) == 0 and user.role == rec_role

            if aligned:
                summary = (
                    f"Phù hợp chuẩn vai trò {rec_role} (độ tin cậy {confidence*100:.1f}%), "
                    "duy trì nguyên tắc Least Privilege."
                )
            else:
                summary = (
                    f"Random Forest đề xuất vai trò {rec_role} ({confidence*100:.1f}%): "
                    f"cần thu hồi {len(extra_perms)} quyền ngoài phạm vi vai trò."
                )

            recommendations.append(
                RoleRecommendation(
                    user_id=user.user_id,
                    full_name=user.full_name,
                    current_role=user.role,
                    recommended_role=rec_role,
                    confidence=confidence,
                    department=user.department,
                    assigned_count=len(assigned_set),
                    canonical_count=len(canonical_set),
                    extra_permissions=extra_perms,
                    missing_permissions=missing_perms,
                    compliance_tags=compliance_tags,
                    top_features=top_features,
                    role_aligned=aligned,
                    recommendation=summary,
                )
            )

        return recommendations

    def align_user_permissions(
        self,
        users: list[User],
        user_id: str,
        recommendations: list[RoleRecommendation],
    ) -> tuple[list[User], list[str]]:
        """Synchronize user's permissions to match AI-recommended role (Phase 2 Dynamic Adjustment)."""
        target = next((r for r in recommendations if r.user_id == user_id), None)
        if target is None or not target.extra_permissions:
            return users, []

        revoke_set = set(target.extra_permissions)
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
        return updated_users, sorted(revoke_set)


class UEBAAnomalyDetector:
    """Phase 2 (AI-Driven Policy Enforcement): Isolation Forest behavioral risk scorer."""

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
