package com.finhealth.airbac.dto;

import java.util.List;

public class AiEvaluateDtos {

    public record EvaluateRequest(
            String request_id,
            String user_id,
            String full_name,
            String role,
            String department,
            List<String> assigned_permissions,
            String resource,
            String action,
            int hour,
            int minute,
            int day_of_week,
            boolean device_trusted,
            String ip_location,
            double ip_risk_score,
            int records_requested,
            boolean mfa_verified
    ) {}

    public record EvaluateResponse(
            String decision,
            String static_decision,
            boolean static_rbac_allowed,
            double risk_score,
            double ml_anomaly_score,
            double contextual_risk_score,
            List<String> compliance_tags,
            List<String> xai_reasons,
            List<String> static_reasons
    ) {}
}
