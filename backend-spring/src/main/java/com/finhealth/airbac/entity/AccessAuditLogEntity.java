package com.finhealth.airbac.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "access_audit_logs")
public class AccessAuditLogEntity {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "request_id", nullable = false, length = 64)
    private String requestId;

    @Column(name = "event_time", nullable = false)
    private LocalDateTime eventTime;

    @Column(name = "user_id", nullable = false, length = 64)
    private String userId;

    @Column(nullable = false, length = 64)
    private String role;

    @Column(nullable = false, columnDefinition = "TEXT")
    private String resource;

    @Column(nullable = false, length = 32)
    private String action;

    @Column(name = "permission_key", nullable = false, length = 128)
    private String permissionKey;

    @Column(name = "ip_location", nullable = false, length = 128)
    private String ipLocation;

    @Column(name = "ip_risk_score", nullable = false)
    private Double ipRiskScore;

    @Column(name = "device_trusted", nullable = false)
    private Boolean deviceTrusted;

    @Column(name = "records_requested", nullable = false)
    private Integer recordsRequested;

    @Column(name = "mfa_verified", nullable = false)
    private Boolean mfaVerified;

    @Column(name = "static_decision", nullable = false, length = 32)
    private String staticDecision;

    @Column(name = "ai_decision", nullable = false, length = 32)
    private String aiDecision;

    @Column(name = "risk_score", nullable = false)
    private Double riskScore;

    @Column(name = "ml_anomaly_score", nullable = false)
    private Double mlAnomalyScore;

    @Column(name = "compliance_tags", nullable = false, length = 128)
    private String complianceTags;

    @Column(name = "xai_reasons_json", nullable = false, columnDefinition = "TEXT")
    private String xaiReasonsJson;

    @Column(name = "enforcement_mode", nullable = false, length = 32)
    private String enforcementMode;

    @Column(name = "is_historical_seed", nullable = false)
    private Boolean isHistoricalSeed = false;

    public AccessAuditLogEntity() {}

    public Long getId() { return id; }
    public String getRequestId() { return requestId; }
    public void setRequestId(String requestId) { this.requestId = requestId; }
    public LocalDateTime getEventTime() { return eventTime; }
    public void setEventTime(LocalDateTime eventTime) { this.eventTime = eventTime; }
    public String getUserId() { return userId; }
    public void setUserId(String userId) { this.userId = userId; }
    public String getRole() { return role; }
    public void setRole(String role) { this.role = role; }
    public String getResource() { return resource; }
    public void setResource(String resource) { this.resource = resource; }
    public String getAction() { return action; }
    public void setAction(String action) { this.action = action; }
    public String getPermissionKey() { return permissionKey; }
    public void setPermissionKey(String permissionKey) { this.permissionKey = permissionKey; }
    public String getIpLocation() { return ipLocation; }
    public void setIpLocation(String ipLocation) { this.ipLocation = ipLocation; }
    public Double getIpRiskScore() { return ipRiskScore; }
    public void setIpRiskScore(Double ipRiskScore) { this.ipRiskScore = ipRiskScore; }
    public Boolean getDeviceTrusted() { return deviceTrusted; }
    public void setDeviceTrusted(Boolean deviceTrusted) { this.deviceTrusted = deviceTrusted; }
    public Integer getRecordsRequested() { return recordsRequested; }
    public void setRecordsRequested(Integer recordsRequested) { this.recordsRequested = recordsRequested; }
    public Boolean getMfaVerified() { return mfaVerified; }
    public void setMfaVerified(Boolean mfaVerified) { this.mfaVerified = mfaVerified; }
    public String getStaticDecision() { return staticDecision; }
    public void setStaticDecision(String staticDecision) { this.staticDecision = staticDecision; }
    public String getAiDecision() { return aiDecision; }
    public void setAiDecision(String aiDecision) { this.aiDecision = aiDecision; }
    public Double getRiskScore() { return riskScore; }
    public void setRiskScore(Double riskScore) { this.riskScore = riskScore; }
    public Double getMlAnomalyScore() { return mlAnomalyScore; }
    public void setMlAnomalyScore(Double mlAnomalyScore) { this.mlAnomalyScore = mlAnomalyScore; }
    public String getComplianceTags() { return complianceTags; }
    public void setComplianceTags(String complianceTags) { this.complianceTags = complianceTags; }
    public String getXaiReasonsJson() { return xaiReasonsJson; }
    public void setXaiReasonsJson(String xaiReasonsJson) { this.xaiReasonsJson = xaiReasonsJson; }
    public String getEnforcementMode() { return enforcementMode; }
    public void setEnforcementMode(String enforcementMode) { this.enforcementMode = enforcementMode; }
    public Boolean getIsHistoricalSeed() { return isHistoricalSeed; }
    public void setIsHistoricalSeed(Boolean isHistoricalSeed) { this.isHistoricalSeed = isHistoricalSeed; }
}
