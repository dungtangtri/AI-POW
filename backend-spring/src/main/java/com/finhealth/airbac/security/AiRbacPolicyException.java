package com.finhealth.airbac.security;

import org.springframework.http.HttpStatus;

import java.util.List;

public class AiRbacPolicyException extends RuntimeException {
    private final HttpStatus status;
    private final String decision;
    private final String staticDecision;
    private final double riskScore;
    private final double mlAnomalyScore;
    private final double contextualRiskScore;
    private final List<String> complianceTags;
    private final List<String> xaiReasons;
    private final String enforcementMode;

    public AiRbacPolicyException(
            HttpStatus status,
            String decision,
            String staticDecision,
            double riskScore,
            double mlAnomalyScore,
            double contextualRiskScore,
            List<String> complianceTags,
            List<String> xaiReasons,
            String enforcementMode
    ) {
        super(xaiReasons.isEmpty() ? decision : xaiReasons.get(0));
        this.status = status;
        this.decision = decision;
        this.staticDecision = staticDecision;
        this.riskScore = riskScore;
        this.mlAnomalyScore = mlAnomalyScore;
        this.contextualRiskScore = contextualRiskScore;
        this.complianceTags = complianceTags;
        this.xaiReasons = xaiReasons;
        this.enforcementMode = enforcementMode;
    }

    public HttpStatus getStatus() { return status; }
    public String getDecision() { return decision; }
    public String getStaticDecision() { return staticDecision; }
    public double getRiskScore() { return riskScore; }
    public double getMlAnomalyScore() { return mlAnomalyScore; }
    public double getContextualRiskScore() { return contextualRiskScore; }
    public List<String> getComplianceTags() { return complianceTags; }
    public List<String> getXaiReasons() { return xaiReasons; }
    public String getEnforcementMode() { return enforcementMode; }
}
