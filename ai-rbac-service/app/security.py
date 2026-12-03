from __future__ import annotations

import hashlib
import hmac
import time
from typing import Optional


def compute_hmac_signature(
    method: str,
    path: str,
    body_str: str,
    secret: str,
    timestamp: int,
) -> str:
    """Compute hex HMAC-SHA256 signature over `{timestamp}.{METHOD}.{path}.{body}`."""
    canonical = f"{timestamp}.{method.upper()}.{path}.{body_str}"
    return hmac.new(
        secret.encode("utf-8"),
        canonical.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def build_signed_headers(
    method: str,
    path: str,
    body_str: str,
    secret: str,
    service_id: str = "ai-rbac-service",
    timestamp: Optional[int] = None,
) -> dict[str, str]:
    """Generate signed Service-to-Service headers for calling Spring Boot internal APIs."""
    ts = int(time.time()) if timestamp is None else int(timestamp)
    sig = compute_hmac_signature(
        method=method,
        path=path,
        body_str=body_str,
        secret=secret,
        timestamp=ts,
    )
    return {
        "X-Service-Id": service_id,
        "X-Timestamp": str(ts),
        "X-Signature": sig,
        "Content-Type": "application/json",
    }
