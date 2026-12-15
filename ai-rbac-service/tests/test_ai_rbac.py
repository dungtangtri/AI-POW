from __future__ import annotations

from pathlib import Path

import pytest

from src.audit_logger import AuditLogger
from src.data_generator import (
    generate_benchmark_dataset,
    generate_historical_logs,
    generate_users,
    get_demo_presets,
)
from src.ml_engine import (
    RoleRecommender,
    UEBAAnomalyDetector,
    evaluate_benchmark,
)
from src.models import Decision
from src.policy_engine import PolicyEngine


@pytest.fixture(scope="module")
def system_bundle():
    users = generate_users()
    user_map = {u.user_id: u for u in users}
    hist_logs = generate_historical_logs(users, days=30, seed=42)
    recommender = RoleRecommender(n_estimators=100, random_state=42).fit(users, hist_logs)
    detector = UEBAAnomalyDetector(contamination=0.05, random_state=42).fit(hist_logs)
    engine = PolicyEngine(detector)
    return users, user_map, hist_logs, recommender, detector, engine


def test_user_and_log_generation(system_bundle):
    users, _, hist_logs, _, _, _ = system_bundle
    assert len(users) == 18
    assert len(hist_logs) == 1800
    misaligned = [u for u in users if u.previous_department is not None]
    assert {u.user_id for u in misaligned} == {"u_hr_01", "u_nurse_02", "u_intern_01"}


def test_normal_access_allowed_by_both(system_bundle):
    users, user_map, _, _, _, engine = system_bundle
    _, req = get_demo_presets(users)["normal"]
    user = user_map[req.user_id]
    s_res = engine.evaluate_static_rbac(req, user)
    a_res = engine.evaluate_ai_rbac(req, user)
    assert s_res.decision == Decision.ALLOW
    assert a_res.decision == Decision.ALLOW
    assert a_res.risk_score < 0.40


def test_scenario_a_rbac_violation_denied_by_both(system_bundle):
    users, user_map, _, _, _, engine = system_bundle
    _, req = get_demo_presets(users)["scenario_a_rbac"]
    user = user_map[req.user_id]
    s_res = engine.evaluate_static_rbac(req, user)
    a_res = engine.evaluate_ai_rbac(req, user)
    assert s_res.decision == Decision.DENY_AND_ALERT
    assert a_res.decision == Decision.DENY_AND_ALERT
    assert "SOX" in a_res.compliance_tags


def test_scenario_b_insider_threat_bypassed_static_caught_by_ai(system_bundle):
    users, user_map, _, _, _, engine = system_bundle
    _, req = get_demo_presets(users)["scenario_b_insider"]
    user = user_map[req.user_id]
    s_res = engine.evaluate_static_rbac(req, user)
    a_res = engine.evaluate_ai_rbac(req, user)
    assert s_res.decision == Decision.ALLOW
    assert a_res.decision == Decision.DENY_AND_ALERT
    assert a_res.risk_score >= 0.70
    assert len(a_res.xai_reasons) >= 3


def test_scenario_c_medium_risk_triggers_step_up_mfa(system_bundle):
    users, user_map, _, _, _, engine = system_bundle
    _, req = get_demo_presets(users)["scenario_c_mfa"]
    user = user_map[req.user_id]
    s_res = engine.evaluate_static_rbac(req, user)
    a_res = engine.evaluate_ai_rbac(req, user)
    assert s_res.decision == Decision.ALLOW
    assert a_res.decision == Decision.STEP_UP_MFA
    assert 0.40 <= a_res.risk_score < 0.70


def test_phase1_role_recommendation_and_phase2_alignment(system_bundle):
    users, _, hist_logs, recommender, _, _ = system_bundle
    assert recommender.cv_accuracy_ >= 0.90
    assert recommender.cv_macro_f1_ >= 0.90

    recs = recommender.recommend_all(users, hist_logs)
    assert len(recs) == 18
    assert all(r.recommended_role == r.current_role for r in recs)

    misaligned = [r for r in recs if not r.role_aligned]
    assert {r.user_id for r in misaligned} == {"u_hr_01", "u_nurse_02", "u_intern_01"}
    assert sum(len(r.extra_permissions) for r in misaligned) == 7

    updated = users
    for r in misaligned:
        updated, revoked = recommender.align_user_permissions(updated, r.user_id, recs)
        assert len(revoked) >= 2

    post_recs = recommender.recommend_all(updated, hist_logs)
    assert all(r.role_aligned for r in post_recs)


def test_audit_logger_records_filters_and_persists(system_bundle, tmp_path: Path):
    users, user_map, _, _, _, engine = system_bundle
    log_file = tmp_path / "audit_test.jsonl"
    logger = AuditLogger(log_path=str(log_file), persist=True)

    presets = get_demo_presets(users)
    for key in ("normal", "scenario_b_insider"):
        _, req = presets[key]
        u = user_map[req.user_id]
        logger.log_decision(req, u, engine.evaluate_static_rbac(req, u), engine.evaluate_ai_rbac(req, u))

    logger.log_remediation("u_hr_01", "Nguyen Minh Anh", "HR_Staff", ["financial_reports:read"], ["SOX"])

    assert log_file.exists()
    assert len(log_file.read_text(encoding="utf-8").strip().splitlines()) == 3

    hipaa_df = logger.filter_logs(compliance="HIPAA")
    sox_df = logger.filter_logs(compliance="SOX")
    assert len(hipaa_df) == 1
    assert len(sox_df) == 2

    kpis = logger.get_compliance_kpis()
    assert kpis["total_events"] == 3
    assert kpis["caught_beyond_static_rbac"] == 1
    assert kpis["remediations"] == 1


def test_benchmark_ai_beats_static_rbac(system_bundle):
    users, user_map, _, _, _, engine = system_bundle
    bm_reqs, bm_labels = generate_benchmark_dataset(users, seed=42)
    results = evaluate_benchmark(engine, user_map, bm_reqs, bm_labels)
    s_m = results["static_rbac"]
    a_m = results["ai_rbac"]

    assert s_m["insider_recall"] == 0.0
    assert a_m["insider_recall"] >= 0.90
    assert a_m["fpr"] <= 0.10
    assert a_m["f1"] > s_m["f1"]
