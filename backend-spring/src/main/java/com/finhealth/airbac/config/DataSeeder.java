package com.finhealth.airbac.config;

import com.finhealth.airbac.entity.*;
import com.finhealth.airbac.repository.*;
import org.springframework.boot.CommandLineRunner;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Component
public class DataSeeder implements CommandLineRunner {

    private static final Map<String, List<String>> ROLE_PERMISSIONS = new LinkedHashMap<>();

    static {
        ROLE_PERMISSIONS.put("Doctor", List.of(
                "patient_records:read", "patient_records:write", "patient_records:export", "non_sensitive_patient_info:read"));
        ROLE_PERMISSIONS.put("Nurse", List.of(
                "patient_records:read", "non_sensitive_patient_info:read", "non_sensitive_patient_info:write"));
        ROLE_PERMISSIONS.put("HR_Staff", List.of(
                "employee_hr_data:read", "employee_hr_data:write", "employee_hr_data:export", "non_sensitive_patient_info:read"));
        ROLE_PERMISSIONS.put("Financial_Analyst", List.of(
                "financial_reports:read", "financial_reports:write", "financial_reports:export",
                "client_transactions:read", "client_transactions:export"));
        ROLE_PERMISSIONS.put("IT_Admin", List.of(
                "system_configs:read", "system_configs:write", "system_configs:export", "non_sensitive_patient_info:read"));
        ROLE_PERMISSIONS.put("Intern", List.of(
                "non_sensitive_patient_info:read"));
    }

    private record UserSpec(String id, String username, String fullName, String role, String dept, String prevDept, int tenure) {}

    private static final List<UserSpec> USER_SPECS = List.of(
            new UserSpec("u_doc_01", "doctor1", "Dr. Nguyen Van Hung", "Doctor", "Clinical", null, 48),
            new UserSpec("u_doc_02", "doctor2", "Dr. Tran Thi Mai", "Doctor", "Clinical", null, 36),
            new UserSpec("u_doc_03", "doctor3", "Dr. Le Quang Vinh", "Doctor", "Clinical", null, 24),
            new UserSpec("u_nurse_01", "nurse1", "Pham Thi Lan", "Nurse", "Clinical", null, 30),
            new UserSpec("u_nurse_02", "nurse2", "Tran Hoang Nam", "Nurse", "Clinical", "IT Migration Taskforce", 42),
            new UserSpec("u_nurse_03", "nurse3", "Vo Thi Ngoc", "Nurse", "Clinical", null, 18),
            new UserSpec("u_hr_01", "hr1", "Nguyen Minh Anh", "HR_Staff", "Human Resources", "Finance", 34),
            new UserSpec("u_hr_02", "hr2", "Dang Quoc Bao", "HR_Staff", "Human Resources", null, 28),
            new UserSpec("u_hr_03", "hr3", "Bui Thanh Thao", "HR_Staff", "Human Resources", null, 15),
            new UserSpec("u_fin_01", "analyst1", "Hoang Gia Huy", "Financial_Analyst", "Finance", null, 40),
            new UserSpec("u_fin_02", "analyst2", "Doan My Linh", "Financial_Analyst", "Finance", null, 26),
            new UserSpec("u_fin_03", "analyst3", "Truong Duc Thinh", "Financial_Analyst", "Finance", null, 19),
            new UserSpec("u_it_01", "admin1", "Vuong Khac Tuan", "IT_Admin", "IT Security", null, 54),
            new UserSpec("u_it_02", "admin2", "Ngo Hai Dang", "IT_Admin", "IT Security", null, 32),
            new UserSpec("u_it_03", "admin3", "Ly Gia Kiet", "IT_Admin", "IT Security", null, 21),
            new UserSpec("u_intern_01", "intern1", "Le Thu Ha", "Intern", "Clinical Ops", "Human Resources", 4),
            new UserSpec("u_intern_02", "intern2", "Phan Thanh Dat", "Intern", "Clinical Ops", null, 3),
            new UserSpec("u_intern_03", "intern3", "Huynh Bao Chau", "Intern", "Finance Ops", null, 2)
    );

    private static final Map<String, List<String>> PRIVILEGE_CREEP_EXTRAS = Map.of(
            "u_hr_01", List.of("financial_reports:read", "financial_reports:export", "client_transactions:read"),
            "u_nurse_02", List.of("system_configs:read", "system_configs:write"),
            "u_intern_01", List.of("employee_hr_data:read", "employee_hr_data:export")
    );

    private final UserRepository userRepository;
    private final UserPermissionRepository permissionRepository;
    private final PatientRecordRepository patientRepository;
    private final ClientTransactionRepository transactionRepository;
    private final EmployeeHrRecordRepository hrRepository;
    private final AccessAuditLogRepository auditLogRepository;
    private final RevocationEventRepository revocationRepository;
    private final PasswordEncoder passwordEncoder;

    public DataSeeder(
            UserRepository userRepository,
            UserPermissionRepository permissionRepository,
            PatientRecordRepository patientRepository,
            ClientTransactionRepository transactionRepository,
            EmployeeHrRecordRepository hrRepository,
            AccessAuditLogRepository auditLogRepository,
            RevocationEventRepository revocationRepository,
            PasswordEncoder passwordEncoder
    ) {
        this.userRepository = userRepository;
        this.permissionRepository = permissionRepository;
        this.patientRepository = patientRepository;
        this.transactionRepository = transactionRepository;
        this.hrRepository = hrRepository;
        this.auditLogRepository = auditLogRepository;
        this.revocationRepository = revocationRepository;
        this.passwordEncoder = passwordEncoder;
    }

    @Override
    @Transactional
    public void run(String... args) {
        if (userRepository.count() == 0) {
            seedUsersPermissionsAndHistory();
        }
        if (patientRepository.count() == 0) {
            seedBusinessRecords();
        }
    }

    @Transactional
    public void resetDemoData() {
        revocationRepository.deleteAllInBatch();
        auditLogRepository.deleteAllInBatch();
        permissionRepository.deleteAllInBatch();
        userRepository.deleteAllInBatch();
        seedUsersPermissionsAndHistory();
        if (patientRepository.count() == 0) {
            seedBusinessRecords();
        }
    }

    private void seedUsersPermissionsAndHistory() {
        String defaultHash = passwordEncoder.encode("password123");
        List<UserEntity> userEntities = new ArrayList<>();
        List<UserPermissionEntity> permEntities = new ArrayList<>();
        List<AccessAuditLogEntity> historyLogs = new ArrayList<>();

        LocalDateTime baseTime = LocalDateTime.of(2026, 11, 28, 10, 0, 0);
        int logIdx = 0;

        for (UserSpec spec : USER_SPECS) {
            userEntities.add(new UserEntity(
                    spec.id(), spec.username(), defaultHash, spec.fullName(),
                    spec.role(), spec.dept(), spec.prevDept(), spec.tenure(), 1
            ));

            List<String> rolePerms = ROLE_PERMISSIONS.get(spec.role());
            for (String p : rolePerms) {
                permEntities.add(new UserPermissionEntity(spec.id(), p));
                // Seed historical usage for canonical role permissions (last 30 days)
                for (int d = 0; d < 3; d++) {
                    logIdx++;
                    String[] parts = p.split(":", 2);
                    AccessAuditLogEntity log = new AccessAuditLogEntity();
                    log.setRequestId(String.format("SEED-%04d", logIdx));
                    log.setEventTime(baseTime.minusDays(d * 7L + (logIdx % 5)).withHour(9 + (logIdx % 7)));
                    log.setUserId(spec.id());
                    log.setRole(spec.role());
                    log.setResource(parts[0]);
                    log.setAction(parts[1]);
                    log.setPermissionKey(p);
                    log.setIpLocation("VN-Office-HQ");
                    log.setIpRiskScore(0.06);
                    log.setDeviceTrusted(true);
                    log.setRecordsRequested(8);
                    log.setMfaVerified(true);
                    log.setStaticDecision("ALLOW");
                    log.setAiDecision("ALLOW");
                    log.setRiskScore(0.05);
                    log.setMlAnomalyScore(0.10);
                    log.setComplianceTags(resolveCompliance(parts[0]));
                    log.setXaiReasonsJson("[\"Hành vi bình thường trong 30 ngày lịch sử.\"]");
                    log.setEnforcementMode("AI_RBAC");
                    log.setIsHistoricalSeed(true);
                    historyLogs.add(log);
                }
            }

            // Inject stale privilege-creep permissions WITHOUT adding historical usage logs
            List<String> extras = PRIVILEGE_CREEP_EXTRAS.getOrDefault(spec.id(), List.of());
            for (String extra : extras) {
                permEntities.add(new UserPermissionEntity(spec.id(), extra));
            }
        }

        userRepository.saveAll(userEntities);
        permissionRepository.saveAll(permEntities);
        auditLogRepository.saveAll(historyLogs);
    }

    private void seedBusinessRecords() {
        patientRepository.saveAll(List.of(
                new PatientRecordEntity("PAT-1001", "Tran Van An", "Acute Coronary Syndrome", "Cardiology ICU", "HIGH_PHI"),
                new PatientRecordEntity("PAT-1002", "Le Thi Bich", "Type 2 Diabetes Mellitus", "Endocrinology", "HIGH_PHI"),
                new PatientRecordEntity("PAT-1003", "Pham Hoang Long", "Community-Acquired Pneumonia", "Pulmonology", "HIGH_PHI"),
                new PatientRecordEntity("PAT-1004", "Nguyen Ngoc Tram", "Post-Op Orthopedic Rehab", "Orthopedics", "HIGH_PHI"),
                new PatientRecordEntity("PAT-1005", "Vo Minh Quan", "Chronic Kidney Disease Stage 3", "Nephrology", "HIGH_PHI"),
                new PatientRecordEntity("PAT-1006", "Doan Thi Yen", "Hypertensive Urgency", "Cardiology", "HIGH_PHI")
        ));

        transactionRepository.saveAll(List.of(
                new ClientTransactionEntity("TX-9001", "VietCorp Holdings", new BigDecimal("185400.00"), "****-****-****-4412", "APAC"),
                new ClientTransactionEntity("TX-9002", "Mekong Logistics JSC", new BigDecimal("92150.50"), "****-****-****-8821", "APAC"),
                new ClientTransactionEntity("TX-9003", "Nordic Health Partners", new BigDecimal("410000.00"), "****-****-****-1190", "EU"),
                new ClientTransactionEntity("TX-9004", "Pacific MedTech Ltd", new BigDecimal("63890.25"), "****-****-****-7734", "NA"),
                new ClientTransactionEntity("TX-9005", "Saigon Retail Group", new BigDecimal("124750.00"), "****-****-****-5509", "APAC"),
                new ClientTransactionEntity("TX-9006", "Atlas BioPharma", new BigDecimal("315000.00"), "****-****-****-9023", "EU")
        ));

        hrRepository.saveAll(List.of(
                new EmployeeHrRecordEntity("EMP-301", "Dr. Nguyen Van Hung", "L7-Clinical", "Clinical", "Top performance Q3"),
                new EmployeeHrRecordEntity("EMP-302", "Hoang Gia Huy", "L5-Finance", "Finance", "SOX control owner"),
                new EmployeeHrRecordEntity("EMP-303", "Nguyen Minh Anh", "L4-HR", "Human Resources", "Transferred from Finance"),
                new EmployeeHrRecordEntity("EMP-304", "Tran Hoang Nam", "L4-Nursing", "Clinical", "Former IT Migration member"),
                new EmployeeHrRecordEntity("EMP-305", "Le Thu Ha", "L1-Intern", "Clinical Ops", "Rotated from HR")
        ));
    }

    private static String resolveCompliance(String resource) {
        return switch (resource) {
            case "patient_records", "non_sensitive_patient_info" -> "HIPAA";
            case "employee_hr_data" -> "GDPR";
            case "financial_reports" -> "SOX";
            case "client_transactions" -> "SOX,PCI_DSS";
            case "system_configs" -> "SOC2";
            default -> "ENTERPRISE";
        };
    }
}
