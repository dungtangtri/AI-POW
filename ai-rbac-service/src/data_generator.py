from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Any

import pandas as pd

from src.models import (
    ROLE_PERMISSIONS,
    RESOURCE_COMPLIANCE,
    RESOURCE_SENSITIVITY,
    AccessRequest,
    User,
)

USER_SPECS: list[tuple[str, str, str, str, int]] = [
    # Doctors
    ("u_doc_01", "Dr. Nguyen Van Hung", "Doctor", "Clinical", 48),
    ("u_doc_02", "Dr. Tran Thi Mai", "Doctor", "Clinical", 36),
    ("u_doc_03", "Dr. Le Quang Vinh", "Doctor", "Clinical", 24),
    # Nurses
    ("u_nurse_01", "Pham Thi Lan", "Nurse", "Clinical", 30),
    ("u_nurse_02", "Tran Hoang Nam", "Nurse", "Clinical", 42),
    ("u_nurse_03", "Vo Thi Ngoc", "Nurse", "Clinical", 18),
    # HR Staff
    ("u_hr_01", "Nguyen Minh Anh", "HR_Staff", "Human Resources", 34),
    ("u_hr_02", "Dang Quoc Bao", "HR_Staff", "Human Resources", 28),
    ("u_hr_03", "Bui Thanh Thao", "HR_Staff", "Human Resources", 15),
    # Financial Analysts
    ("u_fin_01", "Hoang Gia Huy", "Financial_Analyst", "Finance", 40),
    ("u_fin_02", "Doan My Linh", "Financial_Analyst", "Finance", 26),
    ("u_fin_03", "Truong Duc Thinh", "Financial_Analyst", "Finance", 19),
    # IT Admins
    ("u_it_01", "Vuong Khac Tuan", "IT_Admin", "IT Security", 54),
    ("u_it_02", "Ngo Hai Dang", "IT_Admin", "IT Security", 32),
    ("u_it_03", "Ly Gia Kiet", "IT_Admin", "IT Security", 21),
    # Interns
    ("u_intern_01", "Le Thu Ha", "Intern", "Clinical Ops", 4),
    ("u_intern_02", "Phan Thanh Dat", "Intern", "Clinical Ops", 3),
    ("u_intern_03", "Huynh Bao Chau", "Intern", "Finance Ops", 2),
]

# Stale excess permissions injected to demonstrate Privilege Creep.
PRIVILEGE_CREEP_INJECTIONS: dict[str, tuple[str, list[str]]] = {
    "u_hr_01": (
        "Finance",
        ["financial_reports:read", "financial_reports:export", "client_transactions:read"],
    ),
    "u_nurse_02": (
        "IT Migration Taskforce",
        ["system_configs:read", "system_configs:write"],
    ),
    "u_intern_01": (
        "Human Resources",
        ["employee_hr_data:read", "employee_hr_data:export"],
    ),
}


def generate_users() -> list[User]:
    """Create 18 FinHealth Enterprise users across 6 roles with 3 Privilege Creep cases."""
    users: list[User] = []
    for user_id, full_name, role, dept, tenure in USER_SPECS:
        perms = list(ROLE_PERMISSIONS[role])
        prev_dept = None
        if user_id in PRIVILEGE_CREEP_INJECTIONS:
            prev_dept, extra_perms = PRIVILEGE_CREEP_INJECTIONS[user_id]
            for perm in extra_perms:
                if perm not in perms:
                    perms.append(perm)
        users.append(
            User(
                user_id=user_id,
                full_name=full_name,
                role=role,
                department=dept,
                assigned_permissions=perms,
                tenure_months=tenure,
                previous_department=prev_dept,
            )
        )
    return users


def generate_historical_logs(
    users: list[User],
    days: int = 30,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate ~1,800 normal business-hour access logs over 30 days.

    Crucially, Privilege Creep users only exercise their current role's standard
    permissions so stale permissions remain unused in the historical log window.
    """
    rng = random.Random(seed)
    base_end = datetime(2026, 11, 28, 18, 0, 0)
    rows: list[dict[str, Any]] = []

    # ~100 events per user across 30 days -> 1,800 events total
    logs_per_user = 100
    idx = 0
    for user in users:
        standard_perms = ROLE_PERMISSIONS[user.role]
        for _ in range(logs_per_user):
            idx += 1
            day_offset = rng.randint(0, days - 1)
            candidate_date = base_end - timedelta(days=day_offset)
            # Bias strongly toward weekdays (Mon-Fri)
            while candidate_date.weekday() >= 5 and rng.random() < 0.90:
                day_offset = rng.randint(0, days - 1)
                candidate_date = base_end - timedelta(days=day_offset)

            hour = rng.randint(8, 17)
            minute = rng.randint(0, 59)
            ts = candidate_date.replace(hour=hour, minute=minute, second=rng.randint(0, 59))

            # Pick from standard role permissions (prefer read/write over export)
            weights = [
                1.0 if p.endswith(":export") else 4.0
                for p in standard_perms
            ]
            perm = rng.choices(standard_perms, weights=weights, k=1)[0]
            resource, action = perm.split(":", 1)

            records_requested = (
                rng.randint(5, 30) if action == "export" else rng.randint(1, 18)
            )
            ip_risk = round(rng.uniform(0.02, 0.18), 3)
            sensitivity = RESOURCE_SENSITIVITY[resource]
            mfa_verified = True if (sensitivity >= 0.75 or rng.random() < 0.85) else False

            rows.append(
                {
                    "request_id": f"HIST-{idx:05d}",
                    "timestamp": ts,
                    "user_id": user.user_id,
                    "role": user.role,
                    "resource": resource,
                    "action": action,
                    "permission_key": perm,
                    "device_trusted": True,
                    "ip_location": rng.choice(["VN-Office-HQ", "VN-Clinic-Branch1", "VN-VPN-Corp"]),
                    "ip_risk_score": ip_risk,
                    "records_requested": records_requested,
                    "mfa_verified": mfa_verified,
                    "compliance_tags": ",".join(RESOURCE_COMPLIANCE[resource]),
                }
            )

    df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
    return df


def generate_benchmark_dataset(
    users: list[User],
    seed: int = 42,
) -> tuple[list[AccessRequest], list[dict[str, Any]]]:
    """Generate 300 labeled test requests (200 normal, 40 RBAC violations, 60 insider anomalies)."""
    rng = random.Random(seed + 100)
    base_date = datetime(2026, 11, 29, 9, 0, 0)
    all_resources = list(RESOURCE_COMPLIANCE.keys())
    all_actions = ["read", "write", "export", "delete"]

    requests: list[AccessRequest] = []
    labels: list[dict[str, Any]] = []
    req_idx = 0

    # 1) 200 normal requests
    for _ in range(200):
        req_idx += 1
        user = rng.choice(users)
        standard_perms = ROLE_PERMISSIONS[user.role]
        perm = rng.choice(standard_perms)
        resource, action = perm.split(":", 1)

        day_shift = rng.randint(0, 4)
        ts = (base_date - timedelta(days=day_shift)).replace(
            hour=rng.randint(8, 17),
            minute=rng.randint(0, 59),
            second=0,
        )
        # Ensure weekday for normal traffic
        while ts.weekday() >= 5:
            ts -= timedelta(days=2)

        req = AccessRequest(
            request_id=f"BM-{req_idx:04d}",
            timestamp=ts,
            user_id=user.user_id,
            role=user.role,
            resource=resource,
            action=action,
            device_trusted=True,
            ip_location=rng.choice(["VN-Office-HQ", "VN-Clinic-Branch1", "VN-VPN-Corp"]),
            ip_risk_score=round(rng.uniform(0.02, 0.22), 3),
            records_requested=rng.randint(1, 25),
            mfa_verified=True,
        )
        requests.append(req)
        labels.append({"request_id": req.request_id, "label": "normal", "is_attack": False})

    # 2) 40 unauthorized RBAC violations
    for _ in range(40):
        req_idx += 1
        user = rng.choice(users)
        assigned_set = set(user.assigned_permissions)
        disallowed = [
            f"{res}:{act}"
            for res in all_resources
            for act in all_actions
            if f"{res}:{act}" not in assigned_set
        ]
        perm = rng.choice(disallowed)
        resource, action = perm.split(":", 1)

        ts = base_date.replace(hour=rng.randint(9, 17), minute=rng.randint(0, 59), second=0)
        req = AccessRequest(
            request_id=f"BM-{req_idx:04d}",
            timestamp=ts,
            user_id=user.user_id,
            role=user.role,
            resource=resource,
            action=action,
            device_trusted=rng.choice([True, False]),
            ip_location=rng.choice(["VN-Office-HQ", "VN-Remote-Home"]),
            ip_risk_score=round(rng.uniform(0.10, 0.55), 3),
            records_requested=rng.randint(5, 120),
            mfa_verified=rng.choice([True, False]),
        )
        requests.append(req)
        labels.append({"request_id": req.request_id, "label": "rbac_violation", "is_attack": True})

    # 3) 60 insider threat / compromised account anomalies (USER HAS VALID STATIC RBAC PERMISSION!)
    eligible_users = [
        u for u in users if any(RESOURCE_SENSITIVITY[p.split(":")[0]] >= 0.75 for p in u.assigned_permissions)
    ]
    for _ in range(60):
        req_idx += 1
        user = rng.choice(eligible_users)
        sensitive_perms = [
            p for p in user.assigned_permissions if RESOURCE_SENSITIVITY[p.split(":")[0]] >= 0.75
        ]
        export_perms = [p for p in sensitive_perms if p.endswith(":export")]
        perm = rng.choice(export_perms if export_perms else sensitive_perms)
        resource, action = perm.split(":", 1)

        ts = base_date.replace(hour=rng.randint(1, 4), minute=rng.randint(0, 59), second=0)
        req = AccessRequest(
            request_id=f"BM-{req_idx:04d}",
            timestamp=ts,
            user_id=user.user_id,
            role=user.role,
            resource=resource,
            action=action,
            device_trusted=False,
            ip_location=rng.choice(["RU-Unknown-Proxy", "US-Tor-Exit", "CN-Unrecognized-ASN"]),
            ip_risk_score=round(rng.uniform(0.72, 0.98), 3),
            records_requested=rng.randint(250, 1500),
            mfa_verified=False,
        )
        requests.append(req)
        labels.append({"request_id": req.request_id, "label": "insider_anomaly", "is_attack": True})

    return requests, labels


def get_demo_presets(users: list[User]) -> dict[str, tuple[str, AccessRequest]]:
    """Return 4 presentation-ready presets matching Scenarios Normal, A, B, and C."""
    user_map = {u.user_id: u for u in users}
    doc = user_map["u_doc_01"]
    intern = user_map["u_intern_02"]
    fin = user_map["u_fin_01"]

    return {
        "normal": (
            "Truy cập hợp lệ (Doctor đọc 5 hồ sơ bệnh án giờ hành chính)",
            AccessRequest(
                request_id="DEMO-NORMAL",
                timestamp=datetime(2026, 11, 27, 10, 0, 0),  # Friday 10:00
                user_id=doc.user_id,
                role=doc.role,
                resource="patient_records",
                action="read",
                device_trusted=True,
                ip_location="VN-Office-HQ",
                ip_risk_score=0.08,
                records_requested=5,
                mfa_verified=True,
            ),
        ),
        "scenario_a_rbac": (
            "Kịch bản A — Vi phạm RBAC (Intern cố export giao dịch khách hàng SOX/PCI-DSS)",
            AccessRequest(
                request_id="DEMO-SCENARIO-A",
                timestamp=datetime(2026, 11, 27, 14, 15, 0),
                user_id=intern.user_id,
                role=intern.role,
                resource="client_transactions",
                action="export",
                device_trusted=True,
                ip_location="VN-Office-HQ",
                ip_risk_score=0.10,
                records_requested=100,
                mfa_verified=True,
            ),
        ),
        "scenario_b_insider": (
            "Kịch bản B — Insider Threat / Chiếm đoạt tài khoản (Đúng Role nhưng 03:00 sáng, thiết bị lạ, IP rủi ro cao, export 800 bản ghi)",
            AccessRequest(
                request_id="DEMO-SCENARIO-B",
                timestamp=datetime(2026, 11, 27, 3, 0, 0),
                user_id=fin.user_id,
                role=fin.role,
                resource="client_transactions",
                action="export",
                device_trusted=False,
                ip_location="RU-Unknown-Proxy",
                ip_risk_score=0.92,
                records_requested=800,
                mfa_verified=False,
            ),
        ),
        "scenario_c_mfa": (
            "Kịch bản C — Rủi ro trung bình / Step-up MFA (Doctor trực tối 21:30 từ Wi-Fi ngoài, chưa xác thực MFA)",
            AccessRequest(
                request_id="DEMO-SCENARIO-C",
                timestamp=datetime(2026, 11, 27, 21, 30, 0),
                user_id=doc.user_id,
                role=doc.role,
                resource="patient_records",
                action="read",
                device_trusted=True,
                ip_location="VN-Cafe-WiFi",
                ip_risk_score=0.45,
                records_requested=15,
                mfa_verified=False,
            ),
        ),
    }
