from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

_AI_SERVICE_DIR = str(Path(__file__).resolve().parent.parent / "ai-rbac-service")
if _AI_SERVICE_DIR not in sys.path:
    sys.path.insert(0, _AI_SERVICE_DIR)

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.audit_logger import AuditLogger
from src.data_generator import (
    generate_benchmark_dataset,
    generate_historical_logs,
    generate_users,
    get_demo_presets,
)
from src.ml_engine import (
    PrivilegeCreepAnalyzer,
    UEBAAnomalyDetector,
    evaluate_benchmark,
)
from src.models import (
    RESOURCE_COMPLIANCE,
    AccessRequest,
    ComplianceStandard,
    Decision,
)
from src.policy_engine import PolicyEngine


st.set_page_config(
    page_title="AI-Powered RBAC & Zero-Trust Simulator",
    page_icon="🛡️",
    layout="wide",
)


def _init_state(reset: bool = False) -> None:
    if reset or "initialized" not in st.session_state:
        users = generate_users()
        hist_logs = generate_historical_logs(users, days=30, seed=42)
        detector = UEBAAnomalyDetector(contamination=0.05, random_state=42).fit(hist_logs)
        policy_engine = PolicyEngine(detector)
        creep_analyzer = PrivilegeCreepAnalyzer()
        audit_logger = AuditLogger(log_path="data/audit_trail.jsonl", persist=True)
        audit_logger.clear()

        # Pre-seed initial audit log entries for the 3 core demo scenarios so Tab 3 is rich on open
        presets = get_demo_presets(users)
        user_map = {u.user_id: u for u in users}
        for key in ("normal", "scenario_a_rbac", "scenario_b_insider", "scenario_c_mfa"):
            _, req = presets[key]
            u = user_map[req.user_id]
            s_res = policy_engine.evaluate_static_rbac(req, u)
            a_res = policy_engine.evaluate_ai_rbac(req, u)
            audit_logger.log_decision(req, u, s_res, a_res)

        st.session_state["users"] = users
        st.session_state["hist_logs"] = hist_logs
        st.session_state["detector"] = detector
        st.session_state["policy_engine"] = policy_engine
        st.session_state["creep_analyzer"] = creep_analyzer
        st.session_state["audit_logger"] = audit_logger
        st.session_state["last_eval"] = None
        st.session_state["benchmark_cache"] = None
        st.session_state["initialized"] = True


def _decision_badge(decision: Decision) -> str:
    if decision == Decision.ALLOW:
        return "🟢 ALLOW"
    if decision == Decision.STEP_UP_MFA:
        return "🟡 STEP-UP MFA"
    return "🔴 DENY & ALERT"


def _render_risk_gauge(risk_score: float) -> go.Figure:
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=round(risk_score * 100, 1),
            number={"suffix": "%"},
            title={"text": "Zero-Trust Risk Score"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": "#00D4FF"},
                "steps": [
                    {"range": [0, 40], "color": "rgba(16, 185, 129, 0.30)"},
                    {"range": [40, 70], "color": "rgba(245, 158, 11, 0.30)"},
                    {"range": [70, 100], "color": "rgba(239, 68, 68, 0.35)"},
                ],
                "threshold": {
                    "line": {"color": "#EF4444", "width": 3},
                    "thickness": 0.75,
                    "value": 70,
                },
            },
        )
    )
    fig.update_layout(height=270, margin=dict(l=20, r=20, t=50, b=10))
    return fig


def main() -> None:
    _init_state()

    users = st.session_state["users"]
    user_map = {u.user_id: u for u in users}
    hist_logs: pd.DataFrame = st.session_state["hist_logs"]
    policy_engine: PolicyEngine = st.session_state["policy_engine"]
    creep_analyzer: PrivilegeCreepAnalyzer = st.session_state["creep_analyzer"]
    audit_logger: AuditLogger = st.session_state["audit_logger"]

    # Sidebar
    with st.sidebar:
        st.title("🛡️ AI-Powered RBAC")
        st.caption("FinHealth Enterprise — Healthcare (HIPAA) & Finance (SOX / PCI-DSS)")
        st.markdown("---")
        st.metric("Tổng nhân sự mô phỏng", len(users))
        st.metric("Nhật ký huấn luyện UEBA", f"{len(hist_logs):,} logs (30 ngày)")
        st.caption("Model: `IsolationForest` (scikit-learn) + Zero-Trust Contextual Engine")
        st.markdown("---")
        if st.button("🔄 Reset toàn bộ trạng thái Demo", use_container_width=True):
            _init_state(reset=True)
            st.rerun()
        st.markdown("### Kịch bản Demo 3 phút")
        st.markdown(
            "1. **Tab 1**: Chạy Kịch bản A → B (Static `ALLOW`, AI `DENY`) → C (`MFA`).\n"
            "2. **Tab 2**: Xem 3 tài khoản Privilege Creep và bấm **Auto-Revoke**.\n"
            "3. **Tab 3 & 4**: Kiểm tra Audit Trail tuân thủ & Benchmark."
        )

    st.title("AI-Powered Role-Based Access Control (RBAC) & Zero-Trust Dashboard")
    st.markdown(
        "Mô phỏng so sánh **Static RBAC truyền thống** và **AI-Powered Dynamic RBAC** "
        "(UEBA `IsolationForest`, Zero-Trust Risk Scoring, Explainable AI, Privilege Creep Auto-Revocation & Compliance Audit)."
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "⚡ 1. Live Access Simulator",
            "🧹 2. Privilege Creep & Role Mining",
            "📋 3. Compliance & Audit Trails",
            "📊 4. Benchmark Evaluation",
        ]
    )

    # ------------------------------------------------------------------
    # TAB 1: LIVE ACCESS SIMULATOR
    # ------------------------------------------------------------------
    with tab1:
        st.subheader("Mô phỏng đánh giá truy cập thời gian thực: Static RBAC vs AI-Powered RBAC")
        presets = get_demo_presets(users)

        st.markdown("**Chọn nhanh kịch bản Demo (1-click Presets):**")
        p_cols = st.columns(4)
        preset_keys = [
            ("normal", "✅ Normal Access"),
            ("scenario_a_rbac", "🚫 Kịch bản A: Vi phạm RBAC"),
            ("scenario_b_insider", "🚨 Kịch bản B: Insider 03:00"),
            ("scenario_c_mfa", "🔐 Kịch bản C: Step-up MFA"),
        ]
        if "sim_form" not in st.session_state:
            _, default_req = presets["scenario_b_insider"]
            st.session_state["sim_form"] = default_req

        for col, (k, btn_label) in zip(p_cols, preset_keys):
            with col:
                if st.button(btn_label, use_container_width=True):
                    _, preset_req = presets[k]
                    st.session_state["sim_form"] = preset_req

        current_req: AccessRequest = st.session_state["sim_form"]

        with st.form("access_request_form"):
            c1, c2, c3, c4 = st.columns(4)
            user_ids = [u.user_id for u in users]
            default_u_idx = user_ids.index(current_req.user_id) if current_req.user_id in user_ids else 0
            selected_uid = c1.selectbox(
                "Nhân sự (User)",
                options=user_ids,
                index=default_u_idx,
                format_func=lambda uid: f"{user_map[uid].full_name} ({user_map[uid].role})",
            )
            resources = list(RESOURCE_COMPLIANCE.keys())
            res_idx = resources.index(current_req.resource) if current_req.resource in resources else 0
            selected_resource = c2.selectbox("Tài nguyên (Resource)", options=resources, index=res_idx)

            actions = ["read", "write", "export", "delete"]
            act_idx = actions.index(current_req.action) if current_req.action in actions else 0
            selected_action = c3.selectbox("Hành động (Action)", options=actions, index=act_idx)

            selected_hour = c4.slider("Giờ truy cập (0–23h)", 0, 23, int(current_req.timestamp.hour))

            c5, c6, c7, c8 = st.columns(4)
            device_trusted = c5.checkbox("Thiết bị tin cậy (Managed Device)", value=current_req.device_trusted)
            mfa_verified = c6.checkbox("Đã xác thực MFA", value=current_req.mfa_verified)
            ip_risk = c7.slider("IP Risk Score (0.0 - 1.0)", 0.0, 1.0, float(current_req.ip_risk_score), 0.01)
            records_req = c8.number_input("Số bản ghi yêu cầu", min_value=1, max_value=5000, value=int(current_req.records_requested))

            ip_loc = st.text_input("Vị trí / Nguồn IP", value=current_req.ip_location)
            submitted = st.form_submit_button("🚀 Đánh giá yêu cầu truy cập", type="primary", use_container_width=True)

        if submitted or st.session_state["last_eval"] is None:
            target_user = user_map[selected_uid]
            eval_req = AccessRequest(
                request_id=f"SIM-{datetime.now().strftime('%H%M%S')}",
                timestamp=datetime(2026, 11, 27, selected_hour, 0, 0),
                user_id=target_user.user_id,
                role=target_user.role,
                resource=selected_resource,
                action=selected_action,
                device_trusted=device_trusted,
                ip_location=ip_loc,
                ip_risk_score=float(ip_risk),
                records_requested=int(records_req),
                mfa_verified=mfa_verified,
            )
            st.session_state["sim_form"] = eval_req
            static_res = policy_engine.evaluate_static_rbac(eval_req, target_user)
            ai_res = policy_engine.evaluate_ai_rbac(eval_req, target_user)
            if submitted:
                audit_logger.log_decision(eval_req, target_user, static_res, ai_res)
            st.session_state["last_eval"] = (eval_req, target_user, static_res, ai_res)

        eval_req, target_user, static_res, ai_res = st.session_state["last_eval"]

        st.markdown("---")
        left_col, mid_col, right_col = st.columns([1.1, 1.1, 1.2])

        with left_col:
            st.markdown("### 🏛️ Static RBAC (Truyền thống)")
            st.info(f"**Quyết định:** {_decision_badge(static_res.decision)}")
            st.write(f"**Vai trò:** `{target_user.role}` | **Quyền kiểm tra:** `{eval_req.permission_key}`")
            st.write(f"**Chuẩn tuân thủ:** {', '.join(static_res.compliance_tags)}")
            for reason in static_res.xai_reasons:
                st.write(f"- {reason}")
            if static_res.decision == Decision.ALLOW and ai_res.decision != Decision.ALLOW:
                st.warning("⚠️ Static RBAC **bỏ sót mối đe dọa** vì chỉ kiểm tra đúng Role mà bỏ qua ngữ cảnh!")

        with mid_col:
            st.markdown("### 🤖 AI-Powered RBAC (Zero Trust)")
            if ai_res.decision == Decision.ALLOW:
                st.success(f"**Quyết định:** {_decision_badge(ai_res.decision)}")
            elif ai_res.decision == Decision.STEP_UP_MFA:
                st.warning(f"**Quyết định:** {_decision_badge(ai_res.decision)}")
            else:
                st.error(f"**Quyết định:** {_decision_badge(ai_res.decision)}")

            m1, m2 = st.columns(2)
            m1.metric("ML Anomaly Score", f"{ai_res.ml_anomaly_score:.2f}")
            m2.metric("Contextual Risk", f"{ai_res.contextual_risk_score:.2f}")
            st.markdown("**Giải thích quyết định (Explainable AI):**")
            for reason in ai_res.xai_reasons:
                st.write(f"- {reason}")

        with right_col:
            st.plotly_chart(_render_risk_gauge(ai_res.risk_score), use_container_width=True)

    # ------------------------------------------------------------------
    # TAB 2: PRIVILEGE CREEP & ROLE MINING
    # ------------------------------------------------------------------
    with tab2:
        st.subheader("Phát hiện & Thu hồi Tự động Privilege Creep (Least Privilege)")
        findings = creep_analyzer.analyze(users, hist_logs)

        total_assigned = sum(len(u.assigned_permissions) for u in users)
        total_excess = sum(
            len(set(f.unused_permissions) | set(f.peer_unexpected_permissions))
            for f in findings
        )
        lp_compliance = round(100.0 * (1.0 - total_excess / max(1, total_assigned)), 1)

        k1, k2, k3 = st.columns(3)
        k1.metric("Tài khoản dư thừa quyền", len(findings))
        k2.metric("Tổng quyền dư thừa (Attack Surface)", total_excess)
        k3.metric("Tuân thủ Least Privilege", f"{lp_compliance}%")

        # Chart: Assigned vs Used permissions per user
        used_counts = hist_logs.groupby("user_id")["permission_key"].nunique().to_dict()
        chart_rows = []
        for u in users:
            chart_rows.append(
                {
                    "User": f"{u.full_name} ({u.role})",
                    "Assigned": len(u.assigned_permissions),
                    "Actively Used (30d)": used_counts.get(u.user_id, 0),
                }
            )
        chart_df = pd.DataFrame(chart_rows)
        fig_creep = px.bar(
            chart_df,
            x="User",
            y=["Assigned", "Actively Used (30d)"],
            barmode="group",
            title="So sánh Quyền được cấp (Assigned) vs Quyền thực tế sử dụng (30 ngày)",
            color_discrete_sequence=["#EF4444", "#10B981"],
        )
        fig_creep.update_layout(height=360, xaxis_tickangle=-30)
        st.plotly_chart(fig_creep, use_container_width=True)

        if not findings:
            st.success("🎉 Toàn bộ tài khoản đã tuân thủ nguyên tắc Least Privilege (0 quyền dư thừa)!")
        else:
            if st.button("⚡ Auto-Revoke tất cả quyền dư thừa", type="primary"):
                updated = users
                for f in findings:
                    updated, revoked = creep_analyzer.revoke_excess_permissions(updated, f.user_id, findings)
                    if revoked:
                        audit_logger.log_remediation(
                            user_id=f.user_id,
                            full_name=f.full_name,
                            role=f.role,
                            revoked_permissions=revoked,
                            compliance_tags=f.compliance_risks,
                        )
                st.session_state["users"] = updated
                st.rerun()

            for f in findings:
                with st.expander(
                    f"⚠️ {f.full_name} ({f.user_id}) — Role: {f.role} | Dư thừa: {f.excess_ratio * 100:.0f}%",
                    expanded=True,
                ):
                    st.write(f"**Phòng ban hiện tại:** {f.department} | **Rủi ro tuân thủ:** {', '.join(f.compliance_risks)}")
                    st.write(f"**Quyền không dùng 30 ngày:** `{', '.join(f.unused_permissions)}`")
                    st.write(f"**Khuyến nghị:** {f.recommendation}")
                    if st.button(f"✂️ Thu hồi quyền dư thừa của {f.user_id}", key=f"rev_{f.user_id}"):
                        updated, revoked = creep_analyzer.revoke_excess_permissions(users, f.user_id, findings)
                        if revoked:
                            audit_logger.log_remediation(
                                user_id=f.user_id,
                                full_name=f.full_name,
                                role=f.role,
                                revoked_permissions=revoked,
                                compliance_tags=f.compliance_risks,
                            )
                        st.session_state["users"] = updated
                        st.rerun()

    # ------------------------------------------------------------------
    # TAB 3: COMPLIANCE & AUTOMATED AUDIT TRAILS
    # ------------------------------------------------------------------
    with tab3:
        st.subheader("Nhật ký Kiểm toán Tự động (Automated Compliance Audit Trails)")
        kpis = audit_logger.get_compliance_kpis()
        ak1, ak2, ak3, ak4 = st.columns(4)
        ak1.metric("Tổng sự kiện ghi nhận", kpis["total_events"])
        ak2.metric("Chặn vi phạm / Bất thường", kpis["blocked_violations"])
        ak3.metric("Yêu cầu Step-up MFA", kpis["step_up_mfa"])
        ak4.metric("Phát hiện vượt Static RBAC", kpis["caught_beyond_static_rbac"])

        fc1, fc2 = st.columns(2)
        comp_filter = fc1.selectbox(
            "Lọc theo chuẩn tuân thủ",
            options=["ALL"] + [c.value for c in ComplianceStandard],
        )
        dec_filter = fc2.selectbox(
            "Lọc theo quyết định AI-RBAC",
            options=["ALL", "ALLOW", "STEP_UP_MFA", "DENY_AND_ALERT", "REMEDIATED"],
        )
        filtered_df = audit_logger.filter_logs(compliance=comp_filter, decision=dec_filter)
        display_cols = [
            "timestamp",
            "event_type",
            "user_id",
            "role",
            "resource",
            "action",
            "compliance_tags_str",
            "static_decision",
            "ai_decision",
            "risk_score",
            "summary",
        ]
        if filtered_df.empty:
            st.info("Không có bản ghi phù hợp với bộ lọc.")
        else:
            st.dataframe(filtered_df[display_cols], use_container_width=True, hide_index=True)
            csv_bytes = filtered_df[display_cols].to_csv(index=False).encode("utf-8")
            st.download_button(
                "📥 Tải xuống Audit Log (CSV)",
                data=csv_bytes,
                file_name="finhealth_ai_rbac_audit.csv",
                mime="text/csv",
            )

    # ------------------------------------------------------------------
    # TAB 4: BENCHMARK EVALUATION
    # ------------------------------------------------------------------
    with tab4:
        st.subheader("Đánh giá định lượng trên 300 truy vấn kiểm thử (Static RBAC vs AI-Powered RBAC)")
        if st.session_state["benchmark_cache"] is None or st.button("🔄 Chạy lại Benchmark"):
            bm_reqs, bm_labels = generate_benchmark_dataset(users, seed=42)
            st.session_state["benchmark_cache"] = evaluate_benchmark(
                policy_engine, user_map, bm_reqs, bm_labels
            )

        bm = st.session_state["benchmark_cache"]
        s_m = bm["static_rbac"]
        a_m = bm["ai_rbac"]

        b1, b2, b3, b4 = st.columns(4)
        b1.metric(
            "Insider Threat Detection",
            f"{a_m['insider_recall'] * 100:.1f}%",
            delta=f"+{(a_m['insider_recall'] - s_m['insider_recall']) * 100:.1f}% vs Static",
        )
        b2.metric(
            "Overall Recall",
            f"{a_m['recall'] * 100:.1f}%",
            delta=f"+{(a_m['recall'] - s_m['recall']) * 100:.1f}% vs Static",
        )
        b3.metric("AI-RBAC F1-Score", f"{a_m['f1'] * 100:.1f}%")
        b4.metric("False Positive Rate (FPR)", f"{a_m['fpr'] * 100:.1f}%")

        comp_df = pd.DataFrame(
            [
                {"Metric": "Insider Threat Detection", "Static RBAC": s_m["insider_recall"] * 100, "AI-Powered RBAC": a_m["insider_recall"] * 100},
                {"Metric": "Overall Recall", "Static RBAC": s_m["recall"] * 100, "AI-Powered RBAC": a_m["recall"] * 100},
                {"Metric": "Precision", "Static RBAC": s_m["precision"] * 100, "AI-Powered RBAC": a_m["precision"] * 100},
                {"Metric": "F1-Score", "Static RBAC": s_m["f1"] * 100, "AI-Powered RBAC": a_m["f1"] * 100},
                {"Metric": "False Positive Rate (FPR)", "Static RBAC": s_m["fpr"] * 100, "AI-Powered RBAC": a_m["fpr"] * 100},
            ]
        )
        fig_bm = px.bar(
            comp_df,
            x="Metric",
            y=["Static RBAC", "AI-Powered RBAC"],
            barmode="group",
            title="So sánh Hiệu năng Bảo mật (%): Static RBAC vs AI-Powered RBAC (300 requests)",
            color_discrete_sequence=["#64748B", "#00D4FF"],
        )
        fig_bm.update_layout(height=400, yaxis_range=[0, 108])
        st.plotly_chart(fig_bm, use_container_width=True)


if __name__ == "__main__":
    main()
