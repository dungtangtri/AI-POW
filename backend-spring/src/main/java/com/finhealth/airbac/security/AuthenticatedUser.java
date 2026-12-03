package com.finhealth.airbac.security;

public record AuthenticatedUser(
        String userId,
        String username,
        String fullName,
        String role,
        String department,
        int tokenVersion,
        boolean mfaVerified
) {}
