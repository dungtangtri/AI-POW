package com.finhealth.airbac.controller;

import com.finhealth.airbac.security.AiRbacPolicyException;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.LinkedHashMap;
import java.util.Map;

@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(AiRbacPolicyException.class)
    public ResponseEntity<Map<String, Object>> handleAiRbacPolicy(AiRbacPolicyException ex) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("decision", ex.getDecision());
        body.put("staticDecision", ex.getStaticDecision());
        body.put("riskScore", ex.getRiskScore());
        body.put("mlAnomalyScore", ex.getMlAnomalyScore());
        body.put("contextualRiskScore", ex.getContextualRiskScore());
        body.put("complianceTags", ex.getComplianceTags());
        body.put("xaiReasons", ex.getXaiReasons());
        body.put("enforcementMode", ex.getEnforcementMode());
        if ("STEP_UP_MFA".equals(ex.getDecision())) {
            body.put("mfaRequired", true);
            body.put("mfaDemoHint", "123456");
        }
        return ResponseEntity.status(ex.getStatus()).body(body);
    }
}
