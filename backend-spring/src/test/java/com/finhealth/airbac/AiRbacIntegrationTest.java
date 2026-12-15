package com.finhealth.airbac;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.finhealth.airbac.config.DataSeeder;
import com.finhealth.airbac.entity.UserEntity;
import com.finhealth.airbac.entity.UserPermissionEntity;
import com.finhealth.airbac.repository.AccessAuditLogRepository;
import com.finhealth.airbac.repository.RevocationEventRepository;
import com.finhealth.airbac.repository.UserPermissionRepository;
import com.finhealth.airbac.repository.UserRepository;
import com.finhealth.airbac.security.HmacInternalAuthFilter;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class AiRbacIntegrationTest {

    private static HttpServer mockAiServer;
    private static int mockAiPort;
    private static final ObjectMapper MAPPER = new ObjectMapper();

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private DataSeeder dataSeeder;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private UserPermissionRepository permissionRepository;

    @Autowired
    private AccessAuditLogRepository auditLogRepository;

    @Autowired
    private RevocationEventRepository revocationRepository;

    @Value("${app.security.hmac-secret}")
    private String hmacSecret;

    @BeforeAll
    static void startMockAiService() throws Exception {
        mockAiServer = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        mockAiPort = mockAiServer.getAddress().getPort();
        mockAiServer.createContext("/api/v1/evaluate", exchange -> {
            byte[] reqBytes = exchange.getRequestBody().readAllBytes();
            JsonNode reqJson = MAPPER.readTree(reqBytes);
            String resource = reqJson.get("resource").asText();
            String action = reqJson.get("action").asText();
            String permKey = resource + ":" + action;
            int hour = reqJson.get("hour").asInt();
            boolean deviceTrusted = reqJson.get("device_trusted").asBoolean();
            double ipRisk = reqJson.get("ip_risk_score").asDouble();
            boolean mfaVerified = reqJson.get("mfa_verified").asBoolean();
            List<String> assigned = MAPPER.convertValue(
                    reqJson.get("assigned_permissions"),
                    MAPPER.getTypeFactory().constructCollectionType(List.class, String.class)
            );

            boolean staticAllowed = assigned.contains(permKey);
            Map<String, Object> resp;
            if (!staticAllowed) {
                resp = Map.of(
                        "decision", "DENY_AND_ALERT",
                        "static_decision", "DENY_AND_ALERT",
                        "static_rbac_allowed", false,
                        "risk_score", 0.95,
                        "ml_anomaly_score", 0.0,
                        "contextual_risk_score", 1.0,
                        "compliance_tags", List.of("SOX", "PCI_DSS"),
                        "xai_reasons", List.of("Vi phạm RBAC tĩnh"),
                        "static_reasons", List.of("Denied")
                );
            } else if ((hour < 7 || hour >= 20) && !deviceTrusted && ipRisk >= 0.70) {
                resp = Map.of(
                        "decision", "DENY_AND_ALERT",
                        "static_decision", "ALLOW",
                        "static_rbac_allowed", true,
                        "risk_score", 0.94,
                        "ml_anomaly_score", 0.72,
                        "contextual_risk_score", 0.95,
                        "compliance_tags", List.of("SOX", "PCI_DSS"),
                        "xai_reasons", List.of("AUTO-BLOCK: Truy cập 03:00 AM từ thiết bị lạ & IP rủi ro cao"),
                        "static_reasons", List.of("Allowed")
                );
            } else if ((hour >= 20 || ipRisk >= 0.35) && !mfaVerified) {
                resp = Map.of(
                        "decision", "STEP_UP_MFA",
                        "static_decision", "ALLOW",
                        "static_rbac_allowed", true,
                        "risk_score", 0.48,
                        "ml_anomaly_score", 0.38,
                        "contextual_risk_score", 0.42,
                        "compliance_tags", List.of("HIPAA"),
                        "xai_reasons", List.of("STEP-UP MFA: Truy cập ngoài giờ qua Wi-Fi ngoài chưa MFA"),
                        "static_reasons", List.of("Allowed")
                );
            } else {
                resp = Map.of(
                        "decision", "ALLOW",
                        "static_decision", "ALLOW",
                        "static_rbac_allowed", true,
                        "risk_score", 0.08,
                        "ml_anomaly_score", 0.10,
                        "contextual_risk_score", 0.0,
                        "compliance_tags", List.of("HIPAA"),
                        "xai_reasons", List.of("ALLOW: Hành vi bình thường"),
                        "static_reasons", List.of("Allowed")
                );
            }

            byte[] out = MAPPER.writeValueAsBytes(resp);
            exchange.getResponseHeaders().add("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, out.length);
            try (OutputStream os = exchange.getResponseBody()) {
                os.write(out);
            }
        });
        mockAiServer.start();
    }

    @AfterAll
    static void stopMockAiService() {
        if (mockAiServer != null) {
            mockAiServer.stop(0);
        }
    }

    @DynamicPropertySource
    static void overrideAiUrl(DynamicPropertyRegistry registry) {
        registry.add("app.ai-rbac.base-url", () -> "http://127.0.0.1:" + mockAiPort);
    }

    @BeforeEach
    void resetDb() {
        dataSeeder.resetDemoData();
    }

    private String loginAs(String username) throws Exception {
        MvcResult res = mockMvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"username\":\"" + username + "\",\"password\":\"password123\"}"))
                .andExpect(status().isOk())
                .andReturn();
        return MAPPER.readTree(res.getResponse().getContentAsString()).get("token").asText();
    }

    @Test
    void seedDataAndNormalAccessWorkWithRealPostgres() throws Exception {
        assertThat(userRepository.count()).isEqualTo(18);
        String token = loginAs("analyst1");

        mockMvc.perform(get("/api/finance/transactions")
                        .header("Authorization", "Bearer " + token)
                        .header("X-Sim-Hour", "10")
                        .header("X-Sim-Device-Trusted", "true")
                        .header("X-Sim-Ip-Risk", "0.08"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("ALLOWED"))
                .andExpect(jsonPath("$.records.length()").value(6));

        assertThat(auditLogRepository.findByIsHistoricalSeedFalseOrderByEventTimeDescIdDesc()).hasSize(1);
    }

    @Test
    void pepBlocksInsiderThreatAndLogsToPostgres() throws Exception {
        String token = loginAs("analyst1");

        mockMvc.perform(post("/api/finance/transactions/export")
                        .header("Authorization", "Bearer " + token)
                        .header("X-Sim-Hour", "3")
                        .header("X-Sim-Device-Trusted", "false")
                        .header("X-Sim-Ip-Location", "RU-Unknown-Proxy")
                        .header("X-Sim-Ip-Risk", "0.92")
                        .header("X-Sim-Records-Requested", "800"))
                .andExpect(status().isForbidden())
                .andExpect(jsonPath("$.decision").value("DENY_AND_ALERT"))
                .andExpect(jsonPath("$.staticDecision").value("ALLOW"));

        var logs = auditLogRepository.findByIsHistoricalSeedFalseOrderByEventTimeDescIdDesc();
        assertThat(logs).hasSize(1);
        assertThat(logs.get(0).getAiDecision()).isEqualTo("DENY_AND_ALERT");
        assertThat(logs.get(0).getStaticDecision()).isEqualTo("ALLOW");
    }

    @Test
    void stepUpMfaReturns428ThenSucceedsAfterOtp() throws Exception {
        String token = loginAs("doctor1");

        mockMvc.perform(get("/api/healthcare/patients")
                        .header("Authorization", "Bearer " + token)
                        .header("X-Sim-Hour", "21")
                        .header("X-Sim-Device-Trusted", "true")
                        .header("X-Sim-Ip-Risk", "0.45"))
                .andExpect(status().isPreconditionRequired())
                .andExpect(jsonPath("$.decision").value("STEP_UP_MFA"));

        MvcResult mfaRes = mockMvc.perform(post("/api/auth/mfa/verify")
                        .header("Authorization", "Bearer " + token)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"otpCode\":\"123456\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.mfaVerified").value(true))
                .andReturn();

        String upgradedToken = MAPPER.readTree(mfaRes.getResponse().getContentAsString()).get("token").asText();

        mockMvc.perform(get("/api/healthcare/patients")
                        .header("Authorization", "Bearer " + upgradedToken)
                        .header("X-Sim-Hour", "21")
                        .header("X-Sim-Device-Trusted", "true")
                        .header("X-Sim-Ip-Risk", "0.45"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("ALLOWED"));
    }

    @Test
    void internalHmacAuthRejectsInvalidAndAllowsValidRevocationAndInvalidatesOldJwt() throws Exception {
        String hrToken = loginAs("hr1");
        String body = "{\"userId\":\"u_hr_01\",\"permissionsToRevoke\":[\"financial_reports:read\",\"financial_reports:export\",\"client_transactions:read\"],\"reason\":\"Out-of-role permissions detected by AI Role Recommender\",\"triggeredBy\":\"AI_RBAC_SERVICE\",\"complianceRisks\":[\"SOX\",\"PCI_DSS\"]}";

        // 1) Invalid HMAC signature must be rejected 401
        mockMvc.perform(post("/api/internal/permissions/revoke")
                        .header("X-Service-Id", "ai-rbac-service")
                        .header("X-Timestamp", String.valueOf(Instant.now().getEpochSecond()))
                        .header("X-Signature", "deadbeef")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isUnauthorized());

        // 2) Valid HMAC signature revokes permissions in PostgreSQL & bumps token_version
        long ts = Instant.now().getEpochSecond();
        String canonical = ts + ".POST./api/internal/permissions/revoke." + body;
        String sig = HmacInternalAuthFilter.computeHmacHex(canonical, hmacSecret);

        mockMvc.perform(post("/api/internal/permissions/revoke")
                        .header("X-Service-Id", "ai-rbac-service")
                        .header("X-Timestamp", String.valueOf(ts))
                        .header("X-Signature", sig)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("REVOKED"))
                .andExpect(jsonPath("$.tokenVersion").value(2));

        // Verify PostgreSQL state updated
        UserEntity updatedHr = userRepository.findById("u_hr_01").orElseThrow();
        assertThat(updatedHr.getTokenVersion()).isEqualTo(2);

        List<String> activePerms = permissionRepository.findByUserIdAndActiveTrue("u_hr_01")
                .stream().map(UserPermissionEntity::getPermissionKey).toList();
        assertThat(activePerms).doesNotContain("financial_reports:read", "client_transactions:read");
        assertThat(revocationRepository.findAll()).hasSize(1);

        // 3) Previously issued hrToken (ver=1) is immediately rejected with 401
        mockMvc.perform(get("/api/hr/employees")
                        .header("Authorization", "Bearer " + hrToken))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error").value("TOKEN_INVALIDATED_BY_REVOCATION"));
    }
}
