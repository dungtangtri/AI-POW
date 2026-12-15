from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from typing import Any, Callable, Optional

import httpx
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from src.data_generator import (
    generate_benchmark_dataset,
    generate_historical_logs,
    generate_users,
)
from src.ml_engine import (
    RoleRecommender,
    UEBAAnomalyDetector,
    evaluate_benchmark,
)
from src.models import AccessRequest, User
from src.policy_engine import PolicyEngine

from .schemas import (
    EvaluateRequest,
    EvaluateResponse,
    RoleRecommendationDTO,
    RoleScanResponse,
    RoleSyncItem,
    RoleSyncRequest,
    RoleSyncResponse,
)
from .security import build_signed_headers

BACKEND_BASE_URL = os.environ.get("BACKEND_BASE_URL", "http://localhost:8080").rstrip("/")
INTERNAL_HMAC_SECRET = os.environ.get(
    "INTERNAL_HMAC_SECRET",
    "finhealth-internal-hmac-secret-2026",
)

app = FastAPI(
    title="AI-Powered RBAC Decision & Role Policy Service (PDP)",
    version="1.0.0",
    description="Phase 1 Random Forest Role Definition & Phase 2 Isolation Forest Real-Time Enforcement",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Train Phase 1 (Random Forest Role Recommender) and Phase 2 (Isolation Forest UEBA) at startup
_baseline_users = generate_users()
_baseline_logs = generate_historical_logs(_baseline_users, days=30, seed=42)
_role_recommender = RoleRecommender(n_estimators=100, random_state=42).fit(
    _baseline_users, _baseline_logs
)
_detector = UEBAAnomalyDetector(contamination=0.05, random_state=42).fit(_baseline_logs)
_policy_engine = PolicyEngine(_detector)


def _create_http_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=BACKEND_BASE_URL, timeout=5.0)


http_client_factory: Callable[[], httpx.AsyncClient] = _create_http_client


def _build_timestamp(hour: int, minute: int, day_of_week: int) -> datetime:
    base_monday = datetime(2026, 11, 23, 0, 0, 0)
    target = base_monday + timedelta(days=int(day_of_week))
    return target.replace(hour=int(hour), minute=int(minute), second=0)


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "UP",
        "service": "ai-rbac-service",
        "models": [
            "RandomForestClassifier (Phase 1 - Role Definition)",
            "IsolationForest (Phase 2 - Policy Enforcement)",
        ],
        "role_model_cv_accuracy": _role_recommender.cv_accuracy_,
        "role_model_macro_f1": _role_recommender.cv_macro_f1_,
        "training_logs": len(_baseline_logs),
        "backend_base_url": BACKEND_BASE_URL,
    }


@app.post("/api/v1/evaluate", response_model=EvaluateResponse)
def evaluate_access(payload: EvaluateRequest) -> EvaluateResponse:
    user = User(
        user_id=payload.user_id,
        full_name=payload.full_name or payload.user_id,
        role=payload.role,
        department=payload.department or "Enterprise",
        assigned_permissions=list(payload.assigned_permissions),
        tenure_months=12,
    )
    req = AccessRequest(
        request_id=payload.request_id,
        timestamp=_build_timestamp(payload.hour, payload.minute, payload.day_of_week),
        user_id=payload.user_id,
        role=payload.role,
        resource=payload.resource,
        action=payload.action,
        device_trusted=payload.device_trusted,
        ip_location=payload.ip_location,
        ip_risk_score=payload.ip_risk_score,
        records_requested=payload.records_requested,
        mfa_verified=payload.mfa_verified,
    )

    static_res = _policy_engine.evaluate_static_rbac(req, user)
    ai_res = _policy_engine.evaluate_ai_rbac(req, user)

    return EvaluateResponse(
        decision=ai_res.decision.value,
        static_decision=static_res.decision.value,
        static_rbac_allowed=ai_res.static_rbac_allowed,
        risk_score=round(ai_res.risk_score, 4),
        ml_anomaly_score=round(ai_res.ml_anomaly_score, 4),
        contextual_risk_score=round(ai_res.contextual_risk_score, 4),
        compliance_tags=ai_res.compliance_tags,
        xai_reasons=ai_res.xai_reasons,
        static_reasons=static_res.xai_reasons,
    )


async def _fetch_backend_snapshot() -> tuple[list[User], pd.DataFrame]:
    path = "/api/internal/iam/snapshot"
    headers = build_signed_headers(
        method="GET",
        path=path,
        body_str="",
        secret=INTERNAL_HMAC_SECRET,
    )
    async with http_client_factory() as client:
        try:
            resp = await client.get(path, headers=headers)
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Cannot reach Spring Boot backend at {BACKEND_BASE_URL}: {exc}",
            ) from exc

    if resp.status_code != 200:
        raise HTTPException(
            status_code=502,
            detail=f"Spring Boot snapshot returned HTTP {resp.status_code}: {resp.text}",
        )

    data = resp.json()
    users: list[User] = []
    for item in data.get("users", []):
        users.append(
            User(
                user_id=item["userId"],
                full_name=item["fullName"],
                role=item["role"],
                department=item["department"],
                assigned_permissions=list(item.get("assignedPermissions", [])),
                tenure_months=int(item.get("tenureMonths", 12)),
                previous_department=item.get("previousDepartment"),
            )
        )

    logs_raw = data.get("accessLogs", [])
    if logs_raw:
        logs_df = pd.DataFrame(
            [
                {
                    "user_id": row["userId"],
                    "permission_key": row["permissionKey"],
                }
                for row in logs_raw
            ]
        )
    else:
        logs_df = pd.DataFrame(columns=["user_id", "permission_key"])

    return users, logs_df


def _to_role_scan_response(users: list[User], recs: list[Any]) -> RoleScanResponse:
    total_assigned = sum(len(u.assigned_permissions) for u in users)
    total_extra = sum(len(r.extra_permissions) for r in recs)
    misaligned = sum(1 for r in recs if not r.role_aligned)
    alignment_pct = round(100.0 * (1.0 - total_extra / max(1, total_assigned)), 1)
    dtos = [
        RoleRecommendationDTO(
            user_id=r.user_id,
            full_name=r.full_name,
            current_role=r.current_role,
            recommended_role=r.recommended_role,
            confidence=r.confidence,
            department=r.department,
            assigned_count=r.assigned_count,
            canonical_count=r.canonical_count,
            extra_permissions=r.extra_permissions,
            missing_permissions=r.missing_permissions,
            compliance_tags=r.compliance_tags,
            top_features=r.top_features,
            role_aligned=r.role_aligned,
            recommendation=r.recommendation,
        )
        for r in recs
    ]
    return RoleScanResponse(
        total_users=len(users),
        misaligned_users=misaligned,
        total_assigned_permissions=total_assigned,
        total_extra_permissions=total_extra,
        role_alignment_pct=alignment_pct,
        model_cv_accuracy=_role_recommender.cv_accuracy_,
        model_macro_f1=_role_recommender.cv_macro_f1_,
        recommendations=dtos,
    )


@app.post("/api/v1/roles/recommend", response_model=RoleScanResponse)
async def recommend_roles() -> RoleScanResponse:
    """Phase 1: Pull PostgreSQL IAM snapshot and run Random Forest role recommendation."""
    users, logs_df = await _fetch_backend_snapshot()
    recs = _role_recommender.recommend_all(users, logs_df)
    return _to_role_scan_response(users, recs)


@app.post("/api/v1/roles/sync-permissions", response_model=RoleSyncResponse)
async def sync_role_permissions(
    req: Optional[RoleSyncRequest] = None,
) -> RoleSyncResponse:
    """Phase 2 Dynamic Role Adjustment: Revoke out-of-role permissions in Spring Boot DB via HMAC."""
    users, logs_df = await _fetch_backend_snapshot()
    recs = _role_recommender.recommend_all(users, logs_df)
    targets = [r for r in recs if r.extra_permissions]

    if req and req.user_id:
        targets = [r for r in targets if r.user_id == req.user_id]

    revoke_path = "/api/internal/permissions/revoke"
    results: list[RoleSyncItem] = []
    raw_responses: list[dict[str, Any]] = []
    total_revoked = 0

    async with http_client_factory() as client:
        for r in targets:
            perms_to_revoke = list(r.extra_permissions)
            if not perms_to_revoke:
                continue

            body_dict = {
                "userId": r.user_id,
                "permissionsToRevoke": perms_to_revoke,
                "reason": r.recommendation,
                "triggeredBy": "AI_RBAC_SERVICE",
                "complianceRisks": r.compliance_tags,
            }
            body_str = json.dumps(body_dict, separators=(",", ":"), ensure_ascii=False)
            headers = build_signed_headers(
                method="POST",
                path=revoke_path,
                body_str=body_str,
                secret=INTERNAL_HMAC_SECRET,
            )

            try:
                resp = await client.post(
                    revoke_path,
                    content=body_str.encode("utf-8"),
                    headers=headers,
                )
            except httpx.HTTPError as exc:
                raise HTTPException(
                    status_code=502,
                    detail=f"Failed calling Spring Boot revoke API: {exc}",
                ) from exc

            if resp.status_code != 200:
                raise HTTPException(
                    status_code=502,
                    detail=f"Spring Boot revoke returned HTTP {resp.status_code}: {resp.text}",
                )

            resp_json = resp.json()
            raw_responses.append(resp_json)
            total_revoked += len(perms_to_revoke)
            results.append(
                RoleSyncItem(
                    user_id=r.user_id,
                    full_name=r.full_name,
                    role=r.recommended_role,
                    revoked_permissions=perms_to_revoke,
                    compliance_risks=r.compliance_tags,
                    backend_status=resp.status_code,
                    token_version_after=resp_json.get("tokenVersion"),
                )
            )

    post_users, post_logs = await _fetch_backend_snapshot()
    post_recs = _role_recommender.recommend_all(post_users, post_logs)
    post_scan = _to_role_scan_response(post_users, post_recs)

    return RoleSyncResponse(
        synced_users_count=len(results),
        total_revoked_permissions=total_revoked,
        post_role_alignment_pct=post_scan.role_alignment_pct,
        results=results,
        raw_backend_responses=raw_responses,
    )


@app.get("/api/v1/benchmark")
def get_benchmark() -> dict[str, Any]:
    users_map = {u.user_id: u for u in _baseline_users}
    bm_reqs, bm_labels = generate_benchmark_dataset(_baseline_users, seed=42)
    bm = evaluate_benchmark(_policy_engine, users_map, bm_reqs, bm_labels)
    bm["phase1_role_recommender"] = {
        "model": "RandomForestClassifier",
        "cv_accuracy": _role_recommender.cv_accuracy_,
        "macro_f1": _role_recommender.cv_macro_f1_,
    }
    return bm
