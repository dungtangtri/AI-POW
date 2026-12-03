package com.finhealth.airbac.controller;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.finhealth.airbac.config.DataSeeder;
import com.finhealth.airbac.entity.AccessAuditLogEntity;
import com.finhealth.airbac.entity.RevocationEventEntity;
import com.finhealth.airbac.entity.UserEntity;
import com.finhealth.airbac.entity.UserPermissionEntity;
import com.finhealth.airbac.repository.AccessAuditLogRepository;
import com.finhealth.airbac.repository.RevocationEventRepository;
import com.finhealth.airbac.repository.UserPermissionRepository;
import com.finhealth.airbac.repository.UserRepository;
import org.springframework.web.bind.annotation.*;

import java.util.*;

@RestController
@RequestMapping("/api/admin")
public class AdminAuditController {

    private final UserRepository userRepository;
    private final UserPermissionRepository permissionRepository;
    private final AccessAuditLogRepository auditLogRepository;
    private final RevocationEventRepository revocationRepository;
    private final DataSeeder dataSeeder;
    private final ObjectMapper objectMapper;

    public AdminAuditController(
            UserRepository userRepository,
            UserPermissionRepository permissionRepository,
            AccessAuditLogRepository auditLogRepository,
            RevocationEventRepository revocationRepository,
            DataSeeder dataSeeder,
            ObjectMapper objectMapper
    ) {
        this.userRepository = userRepository;
        this.permissionRepository = permissionRepository;
        this.auditLogRepository = auditLogRepository;
        this.revocationRepository = revocationRepository;
        this.dataSeeder = dataSeeder;
        this.objectMapper = objectMapper;
    }

    @GetMapping("/users")
    public List<Map<String, Object>> listUsers() {
        List<UserEntity> users = userRepository.findAll();
        List<UserPermissionEntity> allPerms = permissionRepository.findAll();
        Map<String, List<String>> activeMap = new HashMap<>();
        Map<String, List<String>> revokedMap = new HashMap<>();

        for (UserPermissionEntity p : allPerms) {
            if (Boolean.TRUE.equals(p.getActive())) {
                activeMap.computeIfAbsent(p.getUserId(), k -> new ArrayList<>()).add(p.getPermissionKey());
            } else {
                revokedMap.computeIfAbsent(p.getUserId(), k -> new ArrayList<>()).add(p.getPermissionKey());
            }
        }

        return users.stream().map(u -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("userId", u.getId());
            m.put("username", u.getUsername());
            m.put("fullName", u.getFullName());
            m.put("role", u.getRole());
            m.put("department", u.getDepartment());
            m.put("previousDepartment", u.getPreviousDepartment());
            m.put("tokenVersion", u.getTokenVersion());
            m.put("activePermissions", activeMap.getOrDefault(u.getId(), List.of()));
            m.put("revokedPermissions", revokedMap.getOrDefault(u.getId(), List.of()));
            return m;
        }).toList();
    }

    @GetMapping("/audit-logs")
    public List<Map<String, Object>> listAuditLogs(
            @RequestParam(required = false) String compliance,
            @RequestParam(required = false) String decision,
            @RequestParam(defaultValue = "false") boolean includeSeed
    ) {
        List<AccessAuditLogEntity> logs = includeSeed
                ? auditLogRepository.findAllByOrderByEventTimeDescIdDesc()
                : auditLogRepository.findByIsHistoricalSeedFalseOrderByEventTimeDescIdDesc();

        return logs.stream()
                .filter(l -> compliance == null || compliance.isBlank() || "ALL".equals(compliance)
                        || Arrays.asList(l.getComplianceTags().split(",")).contains(compliance))
                .filter(l -> decision == null || decision.isBlank() || "ALL".equals(decision)
                        || decision.equals(l.getAiDecision()))
                .map(l -> {
                    Map<String, Object> m = new LinkedHashMap<>();
                    m.put("id", l.getId());
                    m.put("requestId", l.getRequestId());
                    m.put("eventTime", l.getEventTime());
                    m.put("userId", l.getUserId());
                    m.put("role", l.getRole());
                    m.put("resource", l.getResource());
                    m.put("action", l.getAction());
                    m.put("ipLocation", l.getIpLocation());
                    m.put("deviceTrusted", l.getDeviceTrusted());
                    m.put("staticDecision", l.getStaticDecision());
                    m.put("aiDecision", l.getAiDecision());
                    m.put("riskScore", l.getRiskScore());
                    m.put("mlAnomalyScore", l.getMlAnomalyScore());
                    m.put("complianceTags", l.getComplianceTags());
                    m.put("enforcementMode", l.getEnforcementMode());
                    m.put("xaiReasons", parseStringList(l.getXaiReasonsJson()));
                    return m;
                })
                .toList();
    }

    @GetMapping("/revocations")
    public List<Map<String, Object>> listRevocations() {
        List<RevocationEventEntity> events = revocationRepository.findAllByOrderByCreatedAtDescIdDesc();
        return events.stream().map(e -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", e.getId());
            m.put("userId", e.getUserId());
            m.put("fullName", e.getFullName());
            m.put("role", e.getRole());
            m.put("revokedPermissions", parseStringList(e.getRevokedPermissionsJson()));
            m.put("reason", e.getReason());
            m.put("triggeredBy", e.getTriggeredBy());
            m.put("complianceRisks", e.getComplianceRisks());
            m.put("createdAt", e.getCreatedAt());
            return m;
        }).toList();
    }

    @PostMapping("/reset-demo")
    public Map<String, Object> resetDemo() {
        dataSeeder.resetDemoData();
        return Map.of("status", "RESET_OK", "message", "Đã khôi phục dữ liệu mẫu PostgreSQL (18 users + 3 ca Privilege Creep).");
    }

    private List<String> parseStringList(String json) {
        try {
            return objectMapper.readValue(json, new TypeReference<>() {});
        } catch (Exception ex) {
            return List.of(json);
        }
    }
}
