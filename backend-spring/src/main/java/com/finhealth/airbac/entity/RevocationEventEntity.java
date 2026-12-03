package com.finhealth.airbac.entity;

import jakarta.persistence.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "revocation_events")
public class RevocationEventEntity {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "user_id", nullable = false, length = 64)
    private String userId;

    @Column(name = "full_name", nullable = false, length = 128)
    private String fullName;

    @Column(nullable = false, length = 64)
    private String role;

    @Column(name = "revoked_permissions_json", nullable = false, columnDefinition = "TEXT")
    private String revokedPermissionsJson;

    @Column(nullable = false, columnDefinition = "TEXT")
    private String reason;

    @Column(name = "triggered_by", nullable = false, length = 64)
    private String triggeredBy;

    @Column(name = "compliance_risks", nullable = false, length = 128)
    private String complianceRisks;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt = LocalDateTime.now();

    public RevocationEventEntity() {}

    public Long getId() { return id; }
    public String getUserId() { return userId; }
    public void setUserId(String userId) { this.userId = userId; }
    public String getFullName() { return fullName; }
    public void setFullName(String fullName) { this.fullName = fullName; }
    public String getRole() { return role; }
    public void setRole(String role) { this.role = role; }
    public String getRevokedPermissionsJson() { return revokedPermissionsJson; }
    public void setRevokedPermissionsJson(String revokedPermissionsJson) { this.revokedPermissionsJson = revokedPermissionsJson; }
    public String getReason() { return reason; }
    public void setReason(String reason) { this.reason = reason; }
    public String getTriggeredBy() { return triggeredBy; }
    public void setTriggeredBy(String triggeredBy) { this.triggeredBy = triggeredBy; }
    public String getComplianceRisks() { return complianceRisks; }
    public void setComplianceRisks(String complianceRisks) { this.complianceRisks = complianceRisks; }
    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }
}
