package com.finhealth.airbac.security;

import com.finhealth.airbac.dto.AiEvaluateDtos.EvaluateResponse;
import org.springframework.web.context.request.RequestAttributes;
import org.springframework.web.context.request.RequestContextHolder;

public final class AiRbacContextHolder {

    private static final String ATTR_KEY = "AI_RBAC_VERDICT";

    private AiRbacContextHolder() {}

    public static void setVerdict(EvaluateResponse verdict) {
        RequestAttributes attrs = RequestContextHolder.getRequestAttributes();
        if (attrs != null) {
            attrs.setAttribute(ATTR_KEY, verdict, RequestAttributes.SCOPE_REQUEST);
        }
    }

    public static EvaluateResponse getVerdict() {
        RequestAttributes attrs = RequestContextHolder.getRequestAttributes();
        if (attrs == null) {
            return null;
        }
        return (EvaluateResponse) attrs.getAttribute(ATTR_KEY, RequestAttributes.SCOPE_REQUEST);
    }
}
