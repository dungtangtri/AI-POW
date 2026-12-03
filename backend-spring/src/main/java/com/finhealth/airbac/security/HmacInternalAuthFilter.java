package com.finhealth.airbac.security;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Instant;
import java.util.HexFormat;
import java.util.List;

@Component
public class HmacInternalAuthFilter extends OncePerRequestFilter {

    private final String hmacSecret;
    private final long skewSeconds;

    public HmacInternalAuthFilter(
            @Value("${app.security.hmac-secret}") String hmacSecret,
            @Value("${app.security.hmac-skew-seconds:60}") long skewSeconds
    ) {
        this.hmacSecret = hmacSecret;
        this.skewSeconds = skewSeconds;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        return !request.getRequestURI().startsWith("/api/internal/");
    }

    @Override
    protected void doFilterInternal(
            HttpServletRequest request,
            HttpServletResponse response,
            FilterChain filterChain
    ) throws ServletException, IOException {
        CachedBodyHttpServletRequest wrapped = new CachedBodyHttpServletRequest(request);

        String serviceId = wrapped.getHeader("X-Service-Id");
        String tsHeader = wrapped.getHeader("X-Timestamp");
        String signature = wrapped.getHeader("X-Signature");

        if (serviceId == null || tsHeader == null || signature == null) {
            reject(response, "MISSING_HMAC_HEADERS", "Missing X-Service-Id, X-Timestamp, or X-Signature.");
            return;
        }

        long timestamp;
        try {
            timestamp = Long.parseLong(tsHeader);
        } catch (NumberFormatException ex) {
            reject(response, "INVALID_HMAC_TIMESTAMP", "Invalid X-Timestamp format.");
            return;
        }

        long now = Instant.now().getEpochSecond();
        if (Math.abs(now - timestamp) > skewSeconds) {
            reject(response, "EXPIRED_HMAC_TIMESTAMP", "HMAC timestamp outside allowed replay window.");
            return;
        }

        String canonical = timestamp + "." + wrapped.getMethod().toUpperCase() + "."
                + wrapped.getRequestURI() + "." + wrapped.getBodyAsString();
        String expected = computeHmacHex(canonical, hmacSecret);

        if (!MessageDigest.isEqual(
                expected.getBytes(StandardCharsets.UTF_8),
                signature.getBytes(StandardCharsets.UTF_8)
        )) {
            reject(response, "INVALID_HMAC_SIGNATURE", "Service-to-Service HMAC-SHA256 signature mismatch.");
            return;
        }

        var auth = new UsernamePasswordAuthenticationToken(
                serviceId,
                null,
                List.of(new SimpleGrantedAuthority("ROLE_INTERNAL_SERVICE"))
        );
        SecurityContextHolder.getContext().setAuthentication(auth);
        filterChain.doFilter(wrapped, response);
    }

    public static String computeHmacHex(String canonical, String secret) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            byte[] raw = mac.doFinal(canonical.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(raw);
        } catch (Exception ex) {
            throw new IllegalStateException("Failed to compute HMAC-SHA256", ex);
        }
    }

    private static void reject(HttpServletResponse response, String code, String msg) throws IOException {
        response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
        response.setContentType("application/json;charset=UTF-8");
        response.getWriter().write("{\"error\":\"" + code + "\",\"message\":\"" + msg + "\"}");
    }
}
