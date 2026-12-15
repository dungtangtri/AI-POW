package com.finhealth.airbac.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.finhealth.airbac.entity.AccessAuditLogEntity;
import com.finhealth.airbac.entity.RevocationEventEntity;
import com.finhealth.airbac.entity.UserEntity;
import com.finhealth.airbac.entity.UserPermissionEntity;
import com.finhealth.airbac.repository.AccessAuditLogRepository;
import com.finhealth.airbac.repository.RevocationEventRepository;
import com.finhealth.airbac.repository.UserPermissionRepository;
import com.finhealth.airbac.repository.UserRepository;
import org.springframework.http.ResponseEntity;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.*;

@RestController
@RequestMapping("/api/internal")
public class InternalIamController {

    public record RevokeRequest(
            String userId,
            List<String> permissionsToRevoke,
            String reason,
            String triggeredBy,
            List<String> complianceRisks
    ) {}

    private final UserRepository userRepository;
    private final UserPermissionRepository permissionRepository;
    private final AccessAuditLogRepository auditLogRepository;
    private final RevocationEventRepository revocationRepository;
    private final ObjectMapper objectMapper;

    public InternalIamController(
            UserRepository userRepository,
            UserPermissionRepository permissionRepository,
            AccessAuditLogRepository auditLogRepository,
            RevocationEventRepository revocationRepository,
            ObjectMapper objectMapper
    ) {
        this.userRepository = userRepository;
        this.permissionRepository = permissionRepository;
        this.auditLogRepository = auditLogRepository;
        this.revocationRepository = revocationRepository;
        this.objectMapper = objectMapper;
    }

    @GetMapping("/iam/snapshot")
    public Map<String, Object> iamSnapshot() {
        List<UserEntity> users = userRepository.findAll();
        List<UserPermissionEntity> activePerms = permissionRepository.findByActiveTrue();
        Map<String, List<String>> permsByUser = new HashMap<>();
        for (UserPermissionEntity p : activePerms) {
            permsByUser.computeIfAbsent(p.getUserId(), k -> new ArrayList<>()).add(p.getPermissionKey());
        }

        List<Map<String, Object>> userDtos = users.stream().map(u -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("userId", u.getId());
            m.put("fullName", u.getFullName());
            m.put("role", u.getRole());
            m.put("department", u.getDepartment());
            m.put("previousDepartment", u.getPreviousDepartment());
            m.put("tenureMonths", u.getTenureMonths());
            m.put("assignedPermissions", permsByUser.getOrDefault(u.getId(), List.of()));
            return m;
        }).toList();

        List<Map<String, Object>> logDtos = auditLogRepository.findAll().stream()
                .filter(l -> "ALLOW".equals(l.getAiDecision()))
                .map(l -> Map.<String, Object>of(
                        "userId", l.getUserId(),
                        "permissionKey", l.getPermissionKey()
                ))
                .toList();

        return Map.of(
                "users", userDtos,
                "accessLogs", logDtos
        );
    }

    @PostMapping("/permissions/revoke")
    @Transactional
    public ResponseEntity<Map<String, Object>> revokePermissions(@RequestBody RevokeRequest req) throws Exception {
        UserEntity user = userRepository.findById(req.userId()).orElse(null);
        if (user == null) {
            return ResponseEntity.notFound().build();
        }

        Set<String> targetSet = new HashSet<>(req.permissionsToRevoke() == null ? List.of() : req.permissionsToRevoke());
        List<UserPermissionEntity> activePerms = permissionRepository.findByUserIdAndActiveTrue(user.getId());
        List<String> actuallyRevoked = new ArrayList<>();
        LocalDateTime now = LocalDateTime.now();
        String actor = (req.triggeredBy() == null || req.triggeredBy().isBlank()) ? "AI_RBAC_SERVICE" : req.triggeredBy();

        for (UserPermissionEntity perm : activePerms) {
            if (targetSet.contains(perm.getPermissionKey())) {
                perm.setActive(false);
                perm.setRevokedAt(now);
                perm.setRevokedBy(actor);
                actuallyRevoked.add(perm.getPermissionKey());
            }
        }
        permissionRepository.saveAll(activePerms);

        // Invalidate previously issued JWTs immediately
        user.setTokenVersion(user.getTokenVersion() + 1);
        userRepository.save(user);

        String risksStr = req.complianceRisks() == null ? "" : String.join(",", req.complianceRisks());
        String revokedJson = objectMapper.writeValueAsString(actuallyRevoked);

        RevocationEventEntity event = new RevocationEventEntity();
        event.setUserId(user.getId());
        event.setFullName(user.getFullName());
        event.setRole(user.getRole());
        event.setRevokedPermissionsJson(revokedJson);
        event.setReason(req.reason() == null ? "AI Dynamic Role-Permission Alignment (Phase 2)" : req.reason());
        event.setTriggeredBy(actor);
        event.setComplianceRisks(risksStr);
        event.setCreatedAt(now);
        revocationRepository.save(event);

        AccessAuditLogEntity audit = new AccessAuditLogEntity();
        audit.setRequestId("REV-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase());
        audit.setEventTime(now);
        audit.setUserId(user.getId());
        audit.setRole(user.getRole());
        audit.setResource(String.join(", ", actuallyRevoked));
        audit.setAction("auto_revoke");
        audit.setPermissionKey("iam:auto_revoke");
        audit.setIpLocation("IAM-Control-Plane");
        audit.setIpRiskScore(0.0);
        audit.setDeviceTrusted(true);
        audit.setRecordsRequested(actuallyRevoked.size());
        audit.setMfaVerified(true);
        audit.setStaticDecision("N/A");
        audit.setAiDecision("REMEDIATED");
        audit.setRiskScore(0.0);
        audit.setMlAnomalyScore(0.0);
        audit.setComplianceTags(risksStr.isBlank() ? "LEAST_PRIVILEGE" : risksStr);
        audit.setXaiReasonsJson(objectMapper.writeValueAsString(List.of(
                "AI-RBAC Service đồng bộ lại " + actuallyRevoked.size() + " quyền ngoài phạm vi vai trò: " + String.join(", ", actuallyRevoked)
        )));
        audit.setEnforcementMode("AI_CALLBACK_REVOKE");
        audit.setIsHistoricalSeed(false);
        auditLogRepository.save(audit);

        return ResponseEntity.ok(Map.of(
                "userId", user.getId(),
                "revokedPermissions", actuallyRevoked,
                "tokenVersion", user.getTokenVersion(),
                "status", "REVOKED"
        ));
    }
}
