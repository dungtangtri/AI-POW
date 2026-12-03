package com.finhealth.airbac.client;

import com.finhealth.airbac.dto.AiEvaluateDtos.EvaluateRequest;
import com.finhealth.airbac.dto.AiEvaluateDtos.EvaluateResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

@Component
public class AiRbacClient {

    private final RestClient restClient;

    public AiRbacClient(
            @Value("${app.ai-rbac.base-url}") String baseUrl,
            @Value("${app.ai-rbac.timeout-ms:1500}") int timeoutMs
    ) {
        SimpleClientHttpRequestFactory rf = new SimpleClientHttpRequestFactory();
        rf.setConnectTimeout(timeoutMs);
        rf.setReadTimeout(timeoutMs);
        this.restClient = RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(rf)
                .build();
    }

    public EvaluateResponse evaluate(EvaluateRequest request) {
        return restClient.post()
                .uri("/api/v1/evaluate")
                .contentType(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .body(EvaluateResponse.class);
    }
}
