from __future__ import annotations

from src.ml_engine import UEBAAnomalyDetector
from src.models import (
    ACTION_SEVERITY,
    RESOURCE_COMPLIANCE,
    RESOURCE_SENSITIVITY,
    ROLE_PERMISSIONS,
    SOD_CONFLICTS,
    AccessRequest,
    Decision,
    EnforcementResult,
    User,
)

# Re-export domain policy mappings for callers importing from src.policy_engine
__all__ = [
    "ACTION_SEVERITY",
    "PolicyEngine",
    "RESOURCE_COMPLIANCE",
    "RESOURCE_SENSITIVITY",
    "ROLE_PERMISSIONS",
    "SOD_CONFLICTS",
]


class PolicyEngine:
    """Evaluates access requests under both Static RBAC and AI-Powered Zero-Trust RBAC."""

    def __init__(self, detector: UEBAAnomalyDetector) -> None:
        self.detector = detector

    def evaluate_static_rbac(self, request: AccessRequest, user: User) -> EnforcementResult:
        """Traditional RBAC: checks only static role/user permission assignment."""
        perm_key = request.permission_key
        compliance_tags = list(RESOURCE_COMPLIANCE.get(request.resource, []))
        allowed = perm_key in user.assigned_permissions

        if allowed:
            return EnforcementResult(
                decision=Decision.ALLOW,
                risk_score=0.0,
                ml_anomaly_score=0.0,
                contextual_risk_score=0.0,
                static_rbac_allowed=True,
                compliance_tags=compliance_tags,
                xai_reasons=[
                    f"Quyền '{perm_key}' hợp lệ trong danh sách phân quyền tĩnh của vai trò {user.role}."
                ],
                engine_name="Static RBAC",
            )

        return EnforcementResult(
            decision=Decision.DENY_AND_ALERT,
            risk_score=1.0,
            ml_anomaly_score=0.0,
            contextual_risk_score=1.0,
            static_rbac_allowed=False,
            compliance_tags=compliance_tags,
            xai_reasons=[
                f"Vi phạm RBAC tĩnh: Vai trò {user.role} ({user.user_id}) không có quyền '{perm_key}'."
            ],
            engine_name="Static RBAC",
        )

    def evaluate_ai_rbac(self, request: AccessRequest, user: User) -> EnforcementResult:
        """AI-Powered Dynamic RBAC combining RBAC, SoD, Isolation Forest UEBA, and Zero-Trust context."""
        perm_key = request.permission_key
        compliance_tags = list(RESOURCE_COMPLIANCE.get(request.resource, []))
        static_allowed = perm_key in user.assigned_permissions

        if not static_allowed:
            return EnforcementResult(
                decision=Decision.DENY_AND_ALERT,
                risk_score=0.95,
                ml_anomaly_score=0.0,
                contextual_risk_score=1.0,
                static_rbac_allowed=False,
                compliance_tags=compliance_tags,
                xai_reasons=[
                    f"Chặn ngay tại lớp RBAC: '{perm_key}' không nằm trong quyền được cấp cho {user.user_id} ({user.role}).",
                    f"Bảo vệ tuân thủ {', '.join(compliance_tags) if compliance_tags else 'Enterprise Policy'}.",
                ],
                engine_name="AI-Powered RBAC",
            )

        reasons: list[str] = []
        contextual_risk = 0.0

        # 1) Separation of Duties (SoD) check
        assigned_set = set(user.assigned_permissions)
        for perm_a, perm_b, desc in SOD_CONFLICTS:
            if perm_a in assigned_set and perm_b in assigned_set and perm_key in {perm_a, perm_b}:
                contextual_risk += 0.15
                reasons.append(f"Cảnh báo xung đột phân tách nhiệm vụ (SoD): {desc}.")

        # 2) Off-hours access check
        hour = request.timestamp.hour
        if hour < 7 or hour >= 20:
            contextual_risk += 0.20
            reasons.append(f"Truy cập ngoài giờ hành chính ({request.timestamp.strftime('%H:%M')}) [+0.20].")

        # 3) Untrusted device check (Zero Trust device posture)
        if not request.device_trusted:
            contextual_risk += 0.25
            reasons.append("Thiết bị chưa được quản lý/xác thực tin cậy (Untrusted Device) [+0.25].")

        # 4) IP / Geo risk check
        if request.ip_risk_score >= 0.60:
            contextual_risk += 0.25
            reasons.append(
                f"Địa chỉ IP/vị trí rủi ro cao ({request.ip_location}, risk={request.ip_risk_score:.2f}) [+0.25]."
            )
        elif request.ip_risk_score >= 0.35:
            contextual_risk += 0.12
            reasons.append(
                f"Mạng truy cập ngoài văn phòng/rủi ro trung bình ({request.ip_location}, risk={request.ip_risk_score:.2f}) [+0.12]."
            )

        # 5) Sensitive bulk export/delete check
        sensitivity = RESOURCE_SENSITIVITY.get(request.resource, 0.5)
        if request.action in {"export", "delete"} and request.records_requested >= 100:
            contextual_risk += 0.20
            reasons.append(
                f"Hành động nhạy cảm '{request.action}' với số lượng lớn ({request.records_requested} bản ghi) [+0.20]."
            )
        elif request.records_requested >= 150:
            contextual_risk += 0.15
            reasons.append(
                f"Truy xuất khối lượng bản ghi bất thường ({request.records_requested} bản ghi) [+0.15]."
            )

        # 6) Missing MFA on sensitive resource
        if not request.mfa_verified and sensitivity >= 0.80:
            contextual_risk += 0.10
            reasons.append(
                f"Chưa xác thực MFA khi truy cập tài nguyên độ nhạy cảm cao ({request.resource}) [+0.10]."
            )

        contextual_risk = min(1.0, round(contextual_risk, 4))
        ml_score = round(self.detector.score_request(request), 4)

        if ml_score >= 0.60:
            reasons.append(
                f"Mô hình Isolation Forest UEBA phát hiện bất thường hành vi (ML score={ml_score:.2f})."
            )
        elif ml_score >= 0.40:
            reasons.append(
                f"Mô hình UEBA ghi nhận độ lệch hành vi trung bình (ML score={ml_score:.2f})."
            )

        combined_risk = min(1.0, round(0.35 * ml_score + 0.70 * contextual_risk, 4))

        if combined_risk >= 0.70:
            decision = Decision.DENY_AND_ALERT
            reasons.insert(
                0,
                f"AUTO-BLOCK & ALERT: Điểm rủi ro tổng hợp {combined_risk:.2f} >= 0.70 (Vi phạm Zero-Trust dù hợp lệ RBAC tĩnh).",
            )
        elif combined_risk >= 0.40:
            decision = Decision.STEP_UP_MFA
            reasons.insert(
                0,
                f"STEP-UP MFA: Điểm rủi ro {combined_risk:.2f} nằm trong ngưỡng [0.40, 0.70) — Yêu cầu xác thực đa yếu tố bổ sung.",
            )
        else:
            decision = Decision.ALLOW
            if not reasons:
                reasons.append(
                    "Hành vi phù hợp với hồ sơ bình thường và bối cảnh Zero-Trust an toàn."
                )
            else:
                reasons.insert(
                    0,
                    f"ALLOW: Điểm rủi ro thấp ({combined_risk:.2f} < 0.40), cho phép truy cập.",
                )

        return EnforcementResult(
            decision=decision,
            risk_score=combined_risk,
            ml_anomaly_score=ml_score,
            contextual_risk_score=contextual_risk,
            static_rbac_allowed=True,
            compliance_tags=compliance_tags,
            xai_reasons=reasons,
            engine_name="AI-Powered RBAC",
        )
