package com.finhealth.airbac.security;

import com.finhealth.airbac.entity.UserEntity;
import com.finhealth.airbac.repository.UserRepository;
import io.jsonwebtoken.Claims;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.List;
import java.util.Objects;

@Component
public class JwtAuthFilter extends OncePerRequestFilter {

    private final JwtService jwtService;
    private final UserRepository userRepository;

    public JwtAuthFilter(JwtService jwtService, UserRepository userRepository) {
        this.jwtService = jwtService;
        this.userRepository = userRepository;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        String path = request.getRequestURI();
        return path.startsWith("/api/internal/")
                || path.equals("/api/health")
                || path.equals("/api/auth/login")
                || path.equals("/api/auth/personas");
    }

    @Override
    protected void doFilterInternal(
            HttpServletRequest request,
            HttpServletResponse response,
            FilterChain filterChain
    ) throws ServletException, IOException {
        String header = request.getHeader("Authorization");
        if (header == null || !header.startsWith("Bearer ")) {
            filterChain.doFilter(request, response);
            return;
        }

        String token = header.substring(7);
        try {
            Claims claims = jwtService.parseClaims(token);
            String userId = claims.getSubject();
            Integer tokenVer = claims.get("ver", Integer.class);
            Boolean mfaVerified = claims.get("mfa", Boolean.class);

            UserEntity user = userRepository.findById(userId).orElse(null);
            if (user == null) {
                writeUnauthorized(response, "USER_NOT_FOUND", "User account no longer exists.");
                return;
            }
            if (!Objects.equals(tokenVer, user.getTokenVersion())) {
                writeUnauthorized(
                        response,
                        "TOKEN_INVALIDATED_BY_REVOCATION",
                        "Session token invalidated because permissions were revoked by AI-RBAC. Please re-authenticate."
                );
                return;
            }

            AuthenticatedUser principal = new AuthenticatedUser(
                    user.getId(),
                    user.getUsername(),
                    user.getFullName(),
                    user.getRole(),
                    user.getDepartment(),
                    user.getTokenVersion(),
                    Boolean.TRUE.equals(mfaVerified)
            );
            var auth = new UsernamePasswordAuthenticationToken(
                    principal,
                    null,
                    List.of(new SimpleGrantedAuthority("ROLE_" + user.getRole().toUpperCase()))
            );
            SecurityContextHolder.getContext().setAuthentication(auth);
            filterChain.doFilter(request, response);
        } catch (Exception ex) {
            writeUnauthorized(response, "INVALID_JWT", "Invalid or expired JWT token.");
        }
    }

    private static void writeUnauthorized(HttpServletResponse response, String code, String message) throws IOException {
        response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
        response.setContentType("application/json;charset=UTF-8");
        response.getWriter().write("{\"error\":\"" + code + "\",\"message\":\"" + message + "\"}");
    }
}
