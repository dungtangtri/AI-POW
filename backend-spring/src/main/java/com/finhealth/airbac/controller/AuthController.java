package com.finhealth.airbac.controller;

import com.finhealth.airbac.entity.UserEntity;
import com.finhealth.airbac.entity.UserPermissionEntity;
import com.finhealth.airbac.repository.UserPermissionRepository;
import com.finhealth.airbac.repository.UserRepository;
import com.finhealth.airbac.security.AuthenticatedUser;
import com.finhealth.airbac.security.JwtService;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/auth")
public class AuthController {

    public record LoginRequest(String username, String password) {}
    public record MfaVerifyRequest(String otpCode) {}

    private final UserRepository userRepository;
    private final UserPermissionRepository permissionRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    public AuthController(
            UserRepository userRepository,
            UserPermissionRepository permissionRepository,
            PasswordEncoder passwordEncoder,
            JwtService jwtService
    ) {
        this.userRepository = userRepository;
        this.permissionRepository = permissionRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
    }

    @GetMapping("/personas")
    public List<Map<String, Object>> personas() {
        List<String> featured = List.of("u_doc_01", "u_fin_01", "u_hr_01", "u_intern_02", "u_it_01");
        return featured.stream()
                .map(id -> userRepository.findById(id).orElse(null))
                .filter(u -> u != null)
                .map(u -> {
                    Map<String, Object> m = new LinkedHashMap<>();
                    m.put("userId", u.getId());
                    m.put("username", u.getUsername());
                    m.put("fullName", u.getFullName());
                    m.put("role", u.getRole());
                    m.put("department", u.getDepartment());
                    m.put("previousDepartment", u.getPreviousDepartment());
                    return m;
                })
                .toList();
    }

    @PostMapping("/login")
    public ResponseEntity<Map<String, Object>> login(@RequestBody LoginRequest req) {
        UserEntity user = userRepository.findByUsername(req.username()).orElse(null);
        if (user == null || !passwordEncoder.matches(req.password(), user.getPasswordHash())) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED)
                    .body(Map.of("error", "INVALID_CREDENTIALS", "message", "Sai tên đăng nhập hoặc mật khẩu."));
        }

        List<String> perms = permissionRepository.findByUserIdAndActiveTrue(user.getId())
                .stream()
                .map(UserPermissionEntity::getPermissionKey)
                .toList();

        String token = jwtService.generateToken(user, false);
        Map<String, Object> resp = new LinkedHashMap<>();
        resp.put("token", token);
        resp.put("mfaVerified", false);
        resp.put("user", Map.of(
                "userId", user.getId(),
                "username", user.getUsername(),
                "fullName", user.getFullName(),
                "role", user.getRole(),
                "department", user.getDepartment(),
                "tokenVersion", user.getTokenVersion(),
                "permissions", perms
        ));
        return ResponseEntity.ok(resp);
    }

    @PostMapping("/mfa/verify")
    public ResponseEntity<Map<String, Object>> verifyMfa(
            @AuthenticationPrincipal AuthenticatedUser principal,
            @RequestBody MfaVerifyRequest req
    ) {
        if (!"123456".equals(req.otpCode())) {
            return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                    .body(Map.of("error", "INVALID_OTP", "message", "Mã OTP không đúng (OTP demo: 123456)."));
        }
        UserEntity user = userRepository.findById(principal.userId()).orElseThrow();
        String upgradedToken = jwtService.generateToken(user, true);
        return ResponseEntity.ok(Map.of(
                "token", upgradedToken,
                "mfaVerified", true,
                "message", "Xác thực Step-up MFA thành công!"
        ));
    }

    @GetMapping("/me")
    public Map<String, Object> me(@AuthenticationPrincipal AuthenticatedUser principal) {
        List<String> perms = permissionRepository.findByUserIdAndActiveTrue(principal.userId())
                .stream()
                .map(UserPermissionEntity::getPermissionKey)
                .toList();
        return Map.of(
                "userId", principal.userId(),
                "username", principal.username(),
                "fullName", principal.fullName(),
                "role", principal.role(),
                "department", principal.department(),
                "tokenVersion", principal.tokenVersion(),
                "mfaVerified", principal.mfaVerified(),
                "permissions", perms
        );
    }
}
