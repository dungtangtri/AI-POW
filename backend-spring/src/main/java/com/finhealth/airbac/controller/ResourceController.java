package com.finhealth.airbac.controller;

import com.finhealth.airbac.dto.AiEvaluateDtos.EvaluateResponse;
import com.finhealth.airbac.repository.ClientTransactionRepository;
import com.finhealth.airbac.repository.EmployeeHrRecordRepository;
import com.finhealth.airbac.repository.PatientRecordRepository;
import com.finhealth.airbac.security.AiRbacContextHolder;
import com.finhealth.airbac.security.AiRbacProtected;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.Map;

@RestController
@RequestMapping("/api")
public class ResourceController {

    private final PatientRecordRepository patientRepository;
    private final ClientTransactionRepository transactionRepository;
    private final EmployeeHrRecordRepository hrRepository;

    public ResourceController(
            PatientRecordRepository patientRepository,
            ClientTransactionRepository transactionRepository,
            EmployeeHrRecordRepository hrRepository
    ) {
        this.patientRepository = patientRepository;
        this.transactionRepository = transactionRepository;
        this.hrRepository = hrRepository;
    }

    @GetMapping("/healthcare/patients")
    @AiRbacProtected(resource = "patient_records", action = "read", defaultRecords = 5)
    public Map<String, Object> readPatients() {
        return buildSuccessResponse("patient_records", "read", patientRepository.findAll());
    }

    @PostMapping("/healthcare/patients/export")
    @AiRbacProtected(resource = "patient_records", action = "export", defaultRecords = 200)
    public Map<String, Object> exportPatients() {
        return buildSuccessResponse("patient_records", "export", patientRepository.findAll());
    }

    @GetMapping("/finance/transactions")
    @AiRbacProtected(resource = "client_transactions", action = "read", defaultRecords = 5)
    public Map<String, Object> readTransactions() {
        return buildSuccessResponse("client_transactions", "read", transactionRepository.findAll());
    }

    @PostMapping("/finance/transactions/export")
    @AiRbacProtected(resource = "client_transactions", action = "export", defaultRecords = 800)
    public Map<String, Object> exportTransactions() {
        return buildSuccessResponse("client_transactions", "export", transactionRepository.findAll());
    }

    @GetMapping("/hr/employees")
    @AiRbacProtected(resource = "employee_hr_data", action = "read", defaultRecords = 5)
    public Map<String, Object> readHrEmployees() {
        return buildSuccessResponse("employee_hr_data", "read", hrRepository.findAll());
    }

    @PostMapping("/hr/employees/export")
    @AiRbacProtected(resource = "employee_hr_data", action = "export", defaultRecords = 150)
    public Map<String, Object> exportHrEmployees() {
        return buildSuccessResponse("employee_hr_data", "export", hrRepository.findAll());
    }

    private static Map<String, Object> buildSuccessResponse(String resource, String action, Object records) {
        EvaluateResponse verdict = AiRbacContextHolder.getVerdict();
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("status", "ALLOWED");
        out.put("resource", resource);
        out.put("action", action);
        out.put("records", records);
        if (verdict != null) {
            out.put("aiVerdict", Map.of(
                    "decision", verdict.decision(),
                    "staticDecision", verdict.static_decision(),
                    "riskScore", verdict.risk_score(),
                    "mlAnomalyScore", verdict.ml_anomaly_score(),
                    "contextualRiskScore", verdict.contextual_risk_score(),
                    "complianceTags", verdict.compliance_tags(),
                    "xaiReasons", verdict.xai_reasons()
            ));
        }
        return out;
    }
}
