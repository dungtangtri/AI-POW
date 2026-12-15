from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app import main as ai_main
from app import security as ai_sec
from src.data_generator import generate_historical_logs, generate_users
from src.models import ROLE_PERMISSIONS

client = TestClient(ai_main.app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "UP"
    assert body["training_logs"] == 1800
    assert len(body["models"]) == 2
    assert body["role_model_cv_accuracy"] >= 0.90


def test_evaluate_scenarios():
    # 1) Normal
    r_norm = client.post(
        "/api/v1/evaluate",
        json={
            "user_id": "u_doc_01",
            "role": "Doctor",
            "assigned_permissions": ROLE_PERMISSIONS["Doctor"],
            "resource": "patient_records",
            "action": "read",
            "hour": 10,
            "device_trusted": True,
            "ip_location": "VN-Office-HQ",
            "ip_risk_score": 0.08,
            "records_requested": 5,
            "mfa_verified": True,
        },
    )
    assert r_norm.status_code == 200
    assert r_norm.json()["decision"] == "ALLOW"

    # 2) Scenario A: Static RBAC violation
    r_a = client.post(
        "/api/v1/evaluate",
        json={
            "user_id": "u_intern_02",
            "role": "Intern",
            "assigned_permissions": ROLE_PERMISSIONS["Intern"],
            "resource": "client_transactions",
            "action": "export",
            "hour": 14,
            "device_trusted": True,
            "ip_risk_score": 0.10,
            "records_requested": 100,
            "mfa_verified": True,
        },
    )
    assert r_a.status_code == 200
    assert r_a.json()["decision"] == "DENY_AND_ALERT"
    assert r_a.json()["static_rbac_allowed"] is False

    # 3) Scenario B: Insider threat (Static ALLOW, AI DENY_AND_ALERT)
    r_b = client.post(
        "/api/v1/evaluate",
        json={
            "user_id": "u_fin_01",
            "role": "Financial_Analyst",
            "assigned_permissions": ROLE_PERMISSIONS["Financial_Analyst"],
            "resource": "client_transactions",
            "action": "export",
            "hour": 3,
            "device_trusted": False,
            "ip_location": "RU-Unknown-Proxy",
            "ip_risk_score": 0.92,
            "records_requested": 800,
            "mfa_verified": False,
        },
    )
    assert r_b.status_code == 200
    b_json = r_b.json()
    assert b_json["static_decision"] == "ALLOW"
    assert b_json["decision"] == "DENY_AND_ALERT"
    assert b_json["risk_score"] >= 0.70

    # 4) Scenario C: Step-up MFA
    r_c = client.post(
        "/api/v1/evaluate",
        json={
            "user_id": "u_doc_01",
            "role": "Doctor",
            "assigned_permissions": ROLE_PERMISSIONS["Doctor"],
            "resource": "patient_records",
            "action": "read",
            "hour": 21,
            "minute": 30,
            "device_trusted": True,
            "ip_location": "VN-Cafe-WiFi",
            "ip_risk_score": 0.45,
            "records_requested": 15,
            "mfa_verified": False,
        },
    )
    assert r_c.status_code == 200
    assert r_c.json()["decision"] == "STEP_UP_MFA"


def test_role_recommend_and_signed_dynamic_sync():
    users = generate_users()
    logs_df = generate_historical_logs(users, days=30, seed=42)
    mutable_perms = {u.user_id: list(u.assigned_permissions) for u in users}
    recorded_hmac_calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        ts = int(request.headers["X-Timestamp"])
        raw_body = request.content.decode("utf-8") if request.content else ""
        expected_sig = ai_sec.compute_hmac_signature(
            method=request.method,
            path=request.url.path,
            body_str=raw_body,
            secret=ai_main.INTERNAL_HMAC_SECRET,
            timestamp=ts,
        )
        assert request.headers["X-Service-Id"] == "ai-rbac-service"
        assert request.headers["X-Signature"] == expected_sig

        if request.url.path == "/api/internal/iam/snapshot":
            return httpx.Response(
                200,
                json={
                    "users": [
                        {
                            "userId": u.user_id,
                            "fullName": u.full_name,
                            "role": u.role,
                            "department": u.department,
                            "previousDepartment": u.previous_department,
                            "tenureMonths": u.tenure_months,
                            "assignedPermissions": mutable_perms[u.user_id],
                        }
                        for u in users
                    ],
                    "accessLogs": [
                        {
                            "userId": row.user_id,
                            "permissionKey": row.permission_key,
                        }
                        for row in logs_df.itertuples(index=False)
                    ],
                },
            )

        if request.url.path == "/api/internal/permissions/revoke":
            payload = json.loads(raw_body)
            uid = payload["userId"]
            revoke_set = set(payload["permissionsToRevoke"])
            mutable_perms[uid] = [p for p in mutable_perms[uid] if p not in revoke_set]
            recorded_hmac_calls.append(payload)
            return httpx.Response(
                200,
                json={
                    "userId": uid,
                    "revokedPermissions": sorted(revoke_set),
                    "tokenVersion": 2,
                    "status": "REVOKED",
                },
            )

        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    original_factory = ai_main.http_client_factory
    ai_main.http_client_factory = lambda: httpx.AsyncClient(
        base_url="http://mock-spring:8080",
        transport=transport,
    )
    try:
        scan_resp = client.post("/api/v1/roles/recommend")
        assert scan_resp.status_code == 200
        scan_data = scan_resp.json()
        assert scan_data["misaligned_users"] == 3
        assert scan_data["total_extra_permissions"] == 7
        assert scan_data["model_cv_accuracy"] >= 0.90

        sync_resp = client.post("/api/v1/roles/sync-permissions", json={})
        assert sync_resp.status_code == 200
        sync_data = sync_resp.json()
        assert sync_data["synced_users_count"] == 3
        assert sync_data["total_revoked_permissions"] == 7
        assert sync_data["post_role_alignment_pct"] == 100.0
        assert len(recorded_hmac_calls) == 3
    finally:
        ai_main.http_client_factory = original_factory


def test_benchmark_endpoint():
    resp = client.get("/api/v1/benchmark")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_requests"] == 300
    assert data["static_rbac"]["insider_recall"] == 0.0
    assert data["ai_rbac"]["insider_recall"] >= 0.90
    assert data["phase1_role_recommender"]["model"] == "RandomForestClassifier"
