package com.finhealth.airbac.security;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.finhealth.airbac.client.AiRbacClient;
import com.finhealth.airbac.dto.AiEvaluateDtos.EvaluateRequest;
import com.finhealth.airbac.dto.AiEvaluateDtos.EvaluateResponse;
import com.finhealth.airbac.entity.AccessAuditLogEntity;
import com.finhealth.airbac.entity.UserPermissionEntity;
import com.finhealth.airbac.repository.AccessAuditLogRepository;
import com.finhealth.airbac.repository.UserPermissionRepository;
import jakarta.servlet.http.HttpServletRequest;
import org.aspectj.lang.ProceedingJoinPoint;
import org.aspectj.lang.annotation.Around;
import org.aspectj.lang.annotation.Aspect;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Set;
import java.util.UUID;

@Aspect
@Component
public class AiRbacEnforcementAspect {

    private static final Set<String> HIGH_SENSITIVITY_RESOURCES = Set.of(
            "patient_records",
            "client_transactions",
            "financial_reports",
            "employee_hr_data",
            "system_configs"
    );

    private final AiRbacClient aiRbacClient;
    private final UserPermissionRepository permissionRepository;
    private final AccessAuditLogRepository auditLogRepository;
    private final ObjectMapper objectMapper;

    public AiRbacEnforcementAspect(
            AiRbacClient aiRbacClient,
            UserPermissionRepository permissionRepository,
            AccessAuditLogRepository auditLogRepository,
            ObjectMapper objectMapper
    ) {
        this.aiRbacClient = aiRbacClient;
        this.permissionRepository = permissionRepository;
        this.auditLogRepository = auditLogRepository;
        this.objectMapper = objectMapper;
    }

    @Around("@annotation(aiRbacProtected)")
    public Object enforceZeroTrustPolicy(ProceedingJoinPoint joinPoint, AiRbacProtected aiRbacProtected) throws Throwable {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        if (auth == null || !(auth.getPrincipal() instanceof AuthenticatedUser principal)) {
            throw new IllegalStateException("AuthenticatedUser principal is required");
        }

        HttpServletRequest httpReq = ((ServletRequestAttributes) RequestContextHolder.currentRequestAttributes()).getRequest();
        List<String> activePermissions = permissionRepository.findByUserIdAndActiveTrue(principal.userId())
                .stream()
                .map(UserPermissionEntity::getPermissionKey)
                .toList();

        int hour = parseIntHeader(httpReq, "X-Sim-Hour", 10, 0, 23);
        boolean deviceTrusted = parseBoolHeader(httpReq, "X-Sim-Device-Trusted", true);
        String ipLocation = headerOrDefault(httpReq, "X-Sim-Ip-Location", "VN-Office-HQ");
        double ipRisk = parseDoubleHeader(httpReq, "X-Sim-Ip-Risk", 0.08, 0.0, 1.0);
        int recordsRequested = parseIntHeader(httpReq, "X-Sim-Records-Requested", aiRbacProtected.defaultRecords(), 1, 5000);

        String requestId = "PEP-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase();
        String permKey = aiRbacProtected.resource() + ":" + aiRbacProtected.action();

        EvaluateRequest evalReq = new EvaluateRequest(
                requestId,
                principal.userId(),
                principal.fullName(),
                principal.role(),
                principal.department(),
                activePermissions,
                aiRbacProtected.resource(),
                aiRbacProtected.action(),
                hour,
                0,
                2,
                deviceTrusted,
                ipLocation,
                ipRisk,
                recordsRequested,
                principal.mfaVerified()
        );

        EvaluateResponse verdict;
        String enforcementMode;
        try {
            verdict = aiRbacClient.evaluate(evalReq);
            enforcementMode = "AI_RBAC";
        } catch (Exception ex) {
            boolean staticAllowed = activePermissions.contains(permKey);
            List<String> compliance = resolveComplianceList(aiRbacProtected.resource());
            if (HIGH_SENSITIVITY_RESOURCES.contains(aiRbacProtected.resource())) {
                enforcementMode = "FAIL_CLOSED";
                verdict = new EvaluateResponse(
                        "DENY_AND_ALERT",
                        staticAllowed ? "ALLOW" : "DENY_AND_ALERT",
                        staticAllowed,
                        0.90,
                        0.0,
                        0.90,
                        compliance,
                        List.of("AI-RBAC Service timeout/unavailable — áp dụng Fail-Closed cho tài nguyên nhạy cảm."),
                        List.of(staticAllowed ? "Static RBAC cho phép" : "Static RBAC từ chối")
                );
            } else {
                enforcementMode = "FALLBACK_STATIC_RBAC";
                String dec = staticAllowed ? "ALLOW" : "DENY_AND_ALERT";
                verdict = new EvaluateResponse(
                        dec,
                        dec,
                        staticAllowed,
                        staticAllowed ? 0.10 : 1.0,
                        0.0,
                        staticAllowed ? 0.10 : 1.0,
                        compliance,
                        List.of("AI-RBAC Service unavailable — Fallback về Static RBAC cho tài nguyên ít nhạy cảm."),
                        List.of(dec)
                );
            }
        }

        // Persist real-time audit trail in PostgreSQL
        AccessAuditLogEntity audit = new AccessAuditLogEntity();
        audit.setRequestId(requestId);
        audit.setEventTime(LocalDateTime.now().withHour(hour).withMinute(0));
        audit.setUserId(principal.userId());
        audit.setRole(principal.role());
        audit.setResource(aiRbacProtected.resource());
        audit.setAction(aiRbacProtected.action());
        audit.setPermissionKey(permKey);
        audit.setIpLocation(ipLocation);
        audit.setIpRiskScore(ipRisk);
        audit.setDeviceTrusted(deviceTrusted);
        audit.setRecordsRequested(recordsRequested);
        audit.setMfaVerified(principal.mfaVerified());
        audit.setStaticDecision(verdict.static_decision());
        audit.setAiDecision(verdict.decision());
        audit.setRiskScore(verdict.risk_score());
        audit.setMlAnomalyScore(verdict.ml_anomaly_score());
        audit.setComplianceTags(String.join(",", verdict.compliance_tags()));
        audit.setXaiReasonsJson(objectMapper.writeValueAsString(verdict.xai_reasons()));
        audit.setEnforcementMode(enforcementMode);
        audit.setIsHistoricalSeed(false);
        auditLogRepository.save(audit);

        if ("DENY_AND_ALERT".equals(verdict.decision())) {
            throw new AiRbacPolicyException(
                    HttpStatus.FORBIDDEN,
                    verdict.decision(),
                    verdict.static_decision(),
                    verdict.risk_score(),
                    verdict.ml_anomaly_score(),
                    verdict.contextual_risk_score(),
                    verdict.compliance_tags(),
                    verdict.xai_reasons(),
                    enforcementMode
            );
        }

        if ("STEP_UP_MFA".equals(verdict.decision())) {
            throw new AiRbacPolicyException(
                    HttpStatus.PRECONDITION_REQUIRED,
                    verdict.decision(),
                    verdict.static_decision(),
                    verdict.risk_score(),
                    verdict.ml_anomaly_score(),
                    verdict.contextual_risk_score(),
                    verdict.compliance_tags(),
                    verdict.xai_reasons(),
                    enforcementMode
            );
        }

        AiRbacContextHolder.setVerdict(verdict);
        return joinPoint.proceed();
    }

    private static String headerOrDefault(HttpServletRequest req, String name, String def) {
        String val = req.getHeader(name);
        return (val == null || val.isBlank()) ? def : val.trim();
    }

    private static int parseIntHeader(HttpServletRequest req, String name, int def, int min, int max) {
        String val = req.getHeader(name);
        if (val == null || val.isBlank()) return def;
        try {
            int parsed = Integer.parseInt(val.trim());
            return Math.max(min, Math.min(max, parsed));
        } catch (NumberFormatException ex) {
            return def;
        }
    }

    private static double parseDoubleHeader(HttpServletRequest req, String name, double def, double min, double max) {
        String val = req.getHeader(name);
        if (val == null || val.isBlank()) return def;
        try {
            double parsed = Double.parseDouble(val.trim());
            return Math.max(min, Math.min(max, parsed));
        } catch (NumberFormatException ex) {
            return def;
        }
    }

    private static boolean parseBoolHeader(HttpServletRequest req, String name, boolean def) {
        String val = req.getHeader(name);
        if (val == null || val.isBlank()) return def;
        return Boolean.parseBoolean(val.trim());
    }

    private static List<String> resolveComplianceList(String resource) {
        return switch (resource) {
            case "patient_records", "non_sensitive_patient_info" -> List.of("HIPAA");
            case "employee_hr_data" -> List.of("GDPR");
            case "financial_reports" -> List.of("SOX");
            case "client_transactions" -> List.of("SOX", "PCI_DSS");
            case "system_configs" -> List.of("SOC2");
            default -> List.of("ENTERPRISE");
        };
    }
}
