from __future__ import annotations

import json
from pathlib import Path

COLAB_DIR = Path(__file__).resolve().parent

GITHUB_REPO_URL = "https://github.com/dungtangtri/AI-POW"
COLAB_OPEN_URL = (
    "https://colab.research.google.com/github/dungtangtri/AI-POW/blob/main/colab-poc/AI_RBAC_Colab_Demo.ipynb"
)


def _md_cell(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in source.rstrip("\n").splitlines()],
    }


def _code_cell(source: str, cell_view: str | None = None) -> dict:
    meta: dict = {}
    if cell_view:
        meta["cellView"] = cell_view
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": meta,
        "outputs": [],
        "source": [line + "\n" for line in source.rstrip("\n").splitlines()],
    }


def build_notebook(output_path: Path) -> None:
    cells = [
        _md_cell(
            f"""# 🛡️ AI-Powered RBAC & Zero-Trust Simulator (Google Colab Edition)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)]({COLAB_OPEN_URL})

- **GitHub Repository**: [{GITHUB_REPO_URL}]({GITHUB_REPO_URL})
- **Bài báo nền tảng**: *AI-Powered Role-Based Access Control (RBAC): Automating Policy Enforcement in Enterprise Environments* (Muppalaneni et al., *JACS*, 02/2025), mở rộng theo chuẩn **NIST SP 800-207 (Zero Trust)**.

### Hướng dẫn chạy cho cả 3 thành viên (không cần cài đặt trên máy cá nhân)
1. Chọn menu **Runtime → Run all** (hoặc **Ctrl+F9**) để tự động `git clone` code mới nhất từ GitHub, chạy toàn bộ unit tests (`pytest`), mô phỏng 4 kịch bản, phát hiện/thu hồi Privilege Creep, vẽ biểu đồ Benchmark và tạo lại Slide `.pptx`.
2. Dùng **Ô số 4 (Interactive Request Tester)** để chỉnh thông số User / Tài nguyên / Giờ truy cập / IP bằng giao diện kéo thả ngay trong Colab.
3. Dùng **Ô số 8 (Tùy chọn cuối cùng)** để mở **giao diện Web Dashboard Streamlit 4 tab hoàn chỉnh** qua đường link `https://*.trycloudflare.com` cho cả nhóm và giảng viên cùng tương tác."""
        ),
        _code_cell(
            """# @title 1. Clone/Cập nhật mã nguồn từ GitHub & Cài đặt thư viện
import importlib
import os
import subprocess
import sys
from pathlib import Path

REPO_URL = os.environ.get("AI_POW_REPO_URL", "https://github.com/dungtangtri/AI-POW.git")
IN_COLAB = "google.colab" in sys.modules
default_dir = "/content/AI-POW" if IN_COLAB else str(Path.cwd() / "AI-POW_colab_run")
WORK_DIR = Path(os.environ.get("AI_POW_COLAB_DIR", default_dir))

if (WORK_DIR / ".git").exists():
    print(f"Đang cập nhật mã nguồn mới nhất tại {WORK_DIR}...")
    subprocess.check_call(["git", "-C", str(WORK_DIR), "pull", "--ff-only"])
else:
    print(f"Đang clone repository {REPO_URL} vào {WORK_DIR}...")
    WORK_DIR.parent.mkdir(parents=True, exist_ok=True)
    subprocess.check_call(["git", "clone", REPO_URL, str(WORK_DIR)])

os.chdir(WORK_DIR)
AI_SERVICE_DIR = str(WORK_DIR / "ai-rbac-service")
if AI_SERVICE_DIR not in sys.path:
    sys.path.insert(0, AI_SERVICE_DIR)

required_pkgs = {
    "streamlit": "streamlit>=1.32,<1.45",
    "plotly": "plotly>=5.18,<6.0",
    "pptx": "python-pptx>=0.6.23,<1.1",
    "pytest": "pytest>=7.4,<9.0",
    "fastapi": "fastapi>=0.115,<0.116",
    "httpx": "httpx>=0.27,<0.29",
    "sklearn": "scikit-learn>=1.3,<1.7",
    "pandas": "pandas>=2.0,<2.3",
    "matplotlib": "matplotlib>=3.7,<3.10",
}

missing = []
for mod_name, spec in required_pkgs.items():
    try:
        importlib.import_module(mod_name)
    except ImportError:
        missing.append(spec)

if missing:
    print("Đang cài đặt các gói còn thiếu:", missing)
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *missing])
else:
    print("Tất cả thư viện đã sẵn sàng!")

print(f"✅ Dự án đã sẵn sàng tại: {WORK_DIR}")
print("Các cấu phần hệ thống:", sorted(p.name for p in WORK_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")))
"""
        ),
        _code_cell(
            """# @title 2. Chạy Automated Unit Tests (pytest — Core Engine + FastAPI API)
import os
import subprocess
import sys

res = subprocess.run(
    [sys.executable, "-m", "pytest", "-v", "ai-rbac-service/tests"],
    env={**os.environ, "PYTHONPATH": "ai-rbac-service"},
    capture_output=True,
    text=True,
)
print(res.stdout)
if res.stderr:
    print(res.stderr)
assert res.returncode == 0, "Có test case bị lỗi!"
"""
        ),
        _code_cell(
            """# @title 3. Huấn luyện Isolation Forest UEBA & Mô phỏng 4 Kịch bản (Normal, A, B, C)
import pandas as pd
import plotly.graph_objects as go

from src.audit_logger import AuditLogger
from src.data_generator import generate_historical_logs, generate_users, get_demo_presets
from src.ml_engine import UEBAAnomalyDetector
from src.policy_engine import PolicyEngine

users = generate_users()
user_map = {u.user_id: u for u in users}
hist_logs = generate_historical_logs(users, days=30, seed=42)
detector = UEBAAnomalyDetector(contamination=0.05, random_state=42).fit(hist_logs)
policy_engine = PolicyEngine(detector)
audit_logger = AuditLogger(log_path="data/audit_trail.jsonl", persist=True)
audit_logger.clear()

presets = get_demo_presets(users)
rows = []
scenario_results = {}

for key in ("normal", "scenario_a_rbac", "scenario_b_insider", "scenario_c_mfa"):
    desc, req = presets[key]
    u = user_map[req.user_id]
    s_res = policy_engine.evaluate_static_rbac(req, u)
    a_res = policy_engine.evaluate_ai_rbac(req, u)
    audit_logger.log_decision(req, u, s_res, a_res)
    scenario_results[key] = (desc, req, u, s_res, a_res)
    rows.append(
        {
            "Kịch bản": key,
            "User (Role)": f"{u.full_name} ({u.role})",
            "Quyền": req.permission_key,
            "Static RBAC": s_res.decision.value,
            "AI-Powered RBAC": a_res.decision.value,
            "Risk Score": round(a_res.risk_score, 3),
            "ML Score": round(a_res.ml_anomaly_score, 3),
        }
    )

print("=== BẢNG SO SÁNH STATIC RBAC vs AI-POWERED RBAC ===")
print(pd.DataFrame(rows).to_string(index=False))

print("\\n=== GIẢI THÍCH EXPLAINABLE AI (XAI) — KỊCH BẢN B (INSIDER THREAT 03:00 AM) ===")
_, _, _, _, b_ai = scenario_results["scenario_b_insider"]
for line in b_ai.xai_reasons:
    print(" -", line)

print("\\n=== GIẢI THÍCH XAI — KỊCH BẢN C (STEP-UP MFA) ===")
_, _, _, _, c_ai = scenario_results["scenario_c_mfa"]
for line in c_ai.xai_reasons:
    print(" -", line)

fig_gauge = go.Figure(
    go.Indicator(
        mode="gauge+number",
        value=round(b_ai.risk_score * 100, 1),
        number={"suffix": "%"},
        title={"text": "Kịch bản B (Insider 03:00 AM) — Zero-Trust Risk Score"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": "#00D4FF"},
            "steps": [
                {"range": [0, 40], "color": "rgba(16, 185, 129, 0.30)"},
                {"range": [40, 70], "color": "rgba(245, 158, 11, 0.30)"},
                {"range": [70, 100], "color": "rgba(239, 68, 68, 0.35)"},
            ],
            "threshold": {"line": {"color": "#EF4444", "width": 3}, "thickness": 0.75, "value": 70},
        },
    )
)
fig_gauge.update_layout(height=320)
fig_gauge.show()
"""
        ),
        _code_cell(
            """# @title 4. Interactive Request Tester (Chỉnh tham số trực tiếp & Chạy lại ô này)
from datetime import datetime
import plotly.graph_objects as go
from src.models import AccessRequest

user_id = "u_fin_01"  # @param ["u_doc_01", "u_nurse_01", "u_hr_01", "u_fin_01", "u_it_01", "u_intern_02"]
resource = "client_transactions"  # @param ["patient_records", "non_sensitive_patient_info", "employee_hr_data", "financial_reports", "client_transactions", "system_configs"]
action = "export"  # @param ["read", "write", "export", "delete"]
hour = 3  # @param {type:"slider", min:0, max:23, step:1}
device_trusted = False  # @param {type:"boolean"}
ip_risk_score = 0.90  # @param {type:"slider", min:0.0, max:1.0, step:0.05}
records_requested = 500  # @param {type:"integer"}
mfa_verified = False  # @param {type:"boolean"}

target_u = user_map[user_id]
custom_req = AccessRequest(
    request_id="COLAB-CUSTOM-01",
    timestamp=datetime(2026, 11, 27, int(hour), 0, 0),
    user_id=target_u.user_id,
    role=target_u.role,
    resource=resource,
    action=action,
    device_trusted=bool(device_trusted),
    ip_location="Custom-Colab-Test",
    ip_risk_score=float(ip_risk_score),
    records_requested=int(records_requested),
    mfa_verified=bool(mfa_verified),
)

s_custom = policy_engine.evaluate_static_rbac(custom_req, target_u)
a_custom = policy_engine.evaluate_ai_rbac(custom_req, target_u)
audit_logger.log_decision(custom_req, target_u, s_custom, a_custom)

print(f"User: {target_u.full_name} ({target_u.role}) | Permission: {custom_req.permission_key}")
print(f"Static RBAC     : {s_custom.decision.value}")
print(f"AI-Powered RBAC : {a_custom.decision.value} (Risk={a_custom.risk_score:.3f}, ML={a_custom.ml_anomaly_score:.3f})")
print("XAI Reasons:")
for r in a_custom.xai_reasons:
    print(" -", r)

fig_custom = go.Figure(
    go.Indicator(
        mode="gauge+number",
        value=round(a_custom.risk_score * 100, 1),
        number={"suffix": "%"},
        title={"text": f"Custom Request Risk ({target_u.role} → {custom_req.permission_key})"},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": "#00D4FF"},
            "steps": [
                {"range": [0, 40], "color": "rgba(16, 185, 129, 0.30)"},
                {"range": [40, 70], "color": "rgba(245, 158, 11, 0.30)"},
                {"range": [70, 100], "color": "rgba(239, 68, 68, 0.35)"},
            ],
        },
    )
)
fig_custom.update_layout(height=300)
fig_custom.show()
""",
            cell_view="form",
        ),
        _code_cell(
            """# @title 5. Pha 1 Role Recommendation (Random Forest) & Pha 2 Dynamic Role Sync + Audit Trail
import pandas as pd
import plotly.express as px
from src.ml_engine import RoleRecommender

recommender = RoleRecommender(n_estimators=100, random_state=42).fit(users, hist_logs)
recs = recommender.recommend_all(users, hist_logs)
misaligned = [r for r in recs if not r.role_aligned]

print(f"Random Forest CV Accuracy: {recommender.cv_accuracy_ * 100:.1f}% | Phát hiện {len(misaligned)} tài khoản cần đồng bộ quyền:")
rec_rows = []
for r in misaligned:
    rec_rows.append(
        {
            "User ID": r.user_id,
            "Họ tên": r.full_name,
            "AI Role": f"{r.recommended_role} ({r.confidence * 100:.1f}%)",
            "Được cấp": r.assigned_count,
            "Chuẩn vai trò": r.canonical_count,
            "Quyền ngoài vai trò": ", ".join(r.extra_permissions),
            "Chuẩn rủi ro": ", ".join(r.compliance_tags),
        }
    )
print(pd.DataFrame(rec_rows).to_string(index=False))

chart_df = pd.DataFrame(
    [
        {
            "User": f"{r.user_id} ({r.recommended_role})",
            "Assigned": r.assigned_count,
            "Canonical Role": r.canonical_count,
        }
        for r in recs
    ]
)
fig_role = px.bar(
    chart_df,
    x="User",
    y=["Assigned", "Canonical Role"],
    barmode="group",
    title="Pha 1 & 2: Quyền đang cấp vs Chuẩn vai trò Random Forest (18 nhân sự)",
    color_discrete_sequence=["#EF4444", "#10B981"],
)
fig_role.update_layout(xaxis_tickangle=-35, height=400)
fig_role.show()

updated_users = users
for r in misaligned:
    updated_users, revoked = recommender.align_user_permissions(updated_users, r.user_id, recs)
    if revoked:
        audit_logger.log_remediation(r.user_id, r.full_name, r.recommended_role, revoked, r.compliance_tags)

post_recs = recommender.recommend_all(updated_users, hist_logs)
post_misaligned = [r for r in post_recs if not r.role_aligned]
print(f"\\n✅ Sau Dynamic Sync: còn {len(post_misaligned)} tài khoản lệch chuẩn vai trò (100% Least Privilege).")

print("\\n=== COMPLIANCE AUDIT TRAIL ===")
audit_df = audit_logger.to_dataframe()
cols = ["timestamp", "event_type", "user_id", "role", "resource", "action", "compliance_tags_str", "static_decision", "ai_decision", "risk_score"]
print(audit_df[cols].to_string(index=False))
"""
        ),
        _code_cell(
            """# @title 6. Đánh giá Định lượng Benchmark trên 300 Truy vấn (Static vs AI-RBAC)
import pandas as pd
import plotly.express as px
from src.data_generator import generate_benchmark_dataset
from src.ml_engine import evaluate_benchmark

bm_reqs, bm_labels = generate_benchmark_dataset(users, seed=42)
bm = evaluate_benchmark(policy_engine, user_map, bm_reqs, bm_labels)
s_m = bm["static_rbac"]
a_m = bm["ai_rbac"]

summary_df = pd.DataFrame(
    [
        {
            "Hệ thống": "Static RBAC",
            "Insider Threat Detection (%)": round(s_m["insider_recall"] * 100, 1),
            "Overall Recall (%)": round(s_m["recall"] * 100, 1),
            "Precision (%)": round(s_m["precision"] * 100, 1),
            "F1-Score (%)": round(s_m["f1"] * 100, 1),
            "FPR (%)": round(s_m["fpr"] * 100, 1),
        },
        {
            "Hệ thống": "AI-Powered RBAC",
            "Insider Threat Detection (%)": round(a_m["insider_recall"] * 100, 1),
            "Overall Recall (%)": round(a_m["recall"] * 100, 1),
            "Precision (%)": round(a_m["precision"] * 100, 1),
            "F1-Score (%)": round(a_m["f1"] * 100, 1),
            "FPR (%)": round(a_m["fpr"] * 100, 1),
        },
    ]
)
print(summary_df.to_string(index=False))

plot_df = pd.DataFrame(
    [
        {"Metric": "Insider Threat Detection", "Static RBAC": s_m["insider_recall"] * 100, "AI-Powered RBAC": a_m["insider_recall"] * 100},
        {"Metric": "Overall Recall", "Static RBAC": s_m["recall"] * 100, "AI-Powered RBAC": a_m["recall"] * 100},
        {"Metric": "Precision", "Static RBAC": s_m["precision"] * 100, "AI-Powered RBAC": a_m["precision"] * 100},
        {"Metric": "F1-Score", "Static RBAC": s_m["f1"] * 100, "AI-Powered RBAC": a_m["f1"] * 100},
        {"Metric": "False Positive Rate (FPR)", "Static RBAC": s_m["fpr"] * 100, "AI-Powered RBAC": a_m["fpr"] * 100},
    ]
)
fig_bm = px.bar(
    plot_df,
    x="Metric",
    y=["Static RBAC", "AI-Powered RBAC"],
    barmode="group",
    title="So sánh Hiệu năng Bảo mật (%): Static RBAC vs AI-Powered RBAC (300 requests)",
    color_discrete_sequence=["#64748B", "#00D4FF"],
)
fig_bm.update_layout(yaxis_range=[0, 110], height=420)
fig_bm.show()
"""
        ),
        _code_cell(
            """# @title 7. Tái tạo Bộ Slide Thuyết trình (.pptx) từ Số liệu PoC & Tải về (nếu muốn)
import os
import subprocess
import sys
from pathlib import Path

AUTO_DOWNLOAD_PPTX = False  # @param {type:"boolean"}

res = subprocess.run(
    [sys.executable, "slides/generate_slides.py"],
    env={**os.environ, "PYTHONPATH": "ai-rbac-service"},
    capture_output=True,
    text=True,
)
print(res.stdout)
if res.stderr:
    print(res.stderr)
assert res.returncode == 0, "Tạo slide thất bại!"

pptx_file = Path("slides/AI_RBAC_Presentation.pptx")
print(f"✅ File Slide sẵn sàng: {pptx_file.resolve()} ({pptx_file.stat().st_size:,} bytes)")

if AUTO_DOWNLOAD_PPTX and "google.colab" in sys.modules:
    from google.colab import files
    files.download(str(pptx_file))
""",
            cell_view="form",
        ),
        _code_cell(
            """# @title 8. (Tùy chọn) Mở Giao diện Web Dashboard Streamlit Online qua Cloudflare Tunnel
# Đổi RUN_STREAMLIT_WEB = True và chạy ô này khi muốn mở giao diện Web 4 Tab đầy đủ trên trình duyệt!
RUN_STREAMLIT_WEB = False  # @param {type:"boolean"}

import platform
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

if not RUN_STREAMLIT_WEB:
    print("Đang tắt chế độ Web Server (RUN_STREAMLIT_WEB = False). Đánh dấu True rồi chạy lại ô này để lấy link Web Dashboard.")
elif platform.system() != "Linux":
    print("Ô này dành cho môi trường Google Colab Linux. Trên macOS hãy chạy: .venv/bin/streamlit run colab-poc/app.py")
else:
    cf_bin = Path("/tmp/cloudflared")
    if not cf_bin.exists():
        print("Đang tải cloudflared...")
        urllib.request.urlretrieve(
            "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64",
            cf_bin,
        )
        cf_bin.chmod(0o755)

    subprocess.run(["pkill", "-f", "streamlit run colab-poc/app.py"], stderr=subprocess.DEVNULL)
    subprocess.run(["pkill", "-f", "cloudflared tunnel"], stderr=subprocess.DEVNULL)

    st_log = open("/tmp/streamlit_colab.log", "w")
    subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "colab-poc/app.py", "--server.port", "8501", "--server.headless", "true"],
        stdout=st_log,
        stderr=st_log,
    )

    cf_log_path = Path("/tmp/cloudflared_colab.log")
    cf_log = open(cf_log_path, "w")
    subprocess.Popen(
        [str(cf_bin), "tunnel", "--url", "http://localhost:8501"],
        stdout=cf_log,
        stderr=cf_log,
    )

    public_url = None
    for _ in range(25):
        time.sleep(1)
        if cf_log_path.exists():
            txt = cf_log_path.read_text(errors="ignore")
            m = re.search(r"https://[a-zA-Z0-9-]+\\.trycloudflare\\.com", txt)
            if m:
                public_url = m.group(0)
                break

    if public_url:
        print(f"🚀 MỞ DASHBOARD STREAMLIT ONLINE TẠI ĐÂY: {public_url}")
        print("(Lưu ý: Giữ Colab tab này mở để duy trì đường hầm Web Server cho các thành viên khác xem.)")
    else:
        print("⚠️ Không lấy được URL Cloudflare. Log:")
        print(cf_log_path.read_text(errors="ignore")[-1000:])
""",
            cell_view="form",
        ),
    ]

    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "colab": {
                "name": "AI_RBAC_Colab_Demo.ipynb",
                "provenance": [],
            },
            "kernelspec": {
                "display_name": "Python 3",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
            },
        },
        "cells": cells,
    }

    output_path.write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Generated Colab notebook: {output_path} ({output_path.stat().st_size:,} bytes, {len(cells)} cells)")


if __name__ == "__main__":
    build_notebook(COLAB_DIR / "AI_RBAC_Colab_Demo.ipynb")
