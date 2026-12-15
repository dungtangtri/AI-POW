export interface UserSession {
  userId: string;
  username: string;
  fullName: string;
  role: string;
  department: string;
  tokenVersion: number;
  permissions: string[];
}

export interface PersonaItem {
  userId: string;
  username: string;
  fullName: string;
  role: string;
  department: string;
  previousDepartment?: string | null;
}

export interface ZeroTrustContext {
  hour: number;
  deviceTrusted: boolean;
  ipLocation: string;
  ipRiskScore: number;
  recordsRequested: number;
}

export interface AiVerdict {
  decision: "ALLOW" | "STEP_UP_MFA" | "DENY_AND_ALERT" | string;
  staticDecision: string;
  riskScore: number;
  mlAnomalyScore: number;
  contextualRiskScore: number;
  complianceTags: string[];
  xaiReasons: string[];
  enforcementMode?: string;
  mfaRequired?: boolean;
  mfaDemoHint?: string;
}

export interface ResourceCallResult {
  httpStatus: number;
  ok: boolean;
  records?: Record<string, unknown>[];
  aiVerdict: AiVerdict;
  errorCode?: string;
  errorMessage?: string;
}

export interface AdminUserItem {
  userId: string;
  username: string;
  fullName: string;
  role: string;
  department: string;
  previousDepartment?: string | null;
  tokenVersion: number;
  activePermissions: string[];
  revokedPermissions: string[];
}

export interface RoleRecommendationItem {
  user_id: string;
  full_name: string;
  current_role: string;
  recommended_role: string;
  confidence: number;
  department: string;
  assigned_count: number;
  canonical_count: number;
  extra_permissions: string[];
  missing_permissions: string[];
  compliance_tags: string[];
  top_features: string[];
  role_aligned: boolean;
  recommendation: string;
}

export interface RoleScanResponse {
  total_users: number;
  misaligned_users: number;
  total_assigned_permissions: number;
  total_extra_permissions: number;
  role_alignment_pct: number;
  model_cv_accuracy: number;
  model_macro_f1: number;
  recommendations: RoleRecommendationItem[];
}

export interface RoleSyncResponse {
  synced_users_count: number;
  total_revoked_permissions: number;
  post_role_alignment_pct: number;
  results: {
    user_id: string;
    full_name: string;
    role: string;
    revoked_permissions: string[];
    compliance_risks: string[];
    backend_status: number;
    token_version_after?: number;
  }[];
}

export interface AuditLogItem {
  id: number;
  requestId: string;
  eventTime: string;
  userId: string;
  role: string;
  resource: string;
  action: string;
  ipLocation: string;
  deviceTrusted: boolean;
  staticDecision: string;
  aiDecision: string;
  riskScore: number;
  mlAnomalyScore: number;
  complianceTags: string;
  enforcementMode: string;
  xaiReasons: string[];
}

export interface RevocationEventItem {
  id: number;
  userId: string;
  fullName: string;
  role: string;
  revokedPermissions: string[];
  reason: string;
  triggeredBy: string;
  complianceRisks: string;
  createdAt: string;
}

export async function fetchPersonas(): Promise<PersonaItem[]> {
  const res = await fetch("/api/auth/personas");
  if (!res.ok) throw new Error("Không tải được danh sách nhân sự từ Spring Boot.");
  return res.json();
}

export async function login(username: string, password: string): Promise<{
  token: string;
  mfaVerified: boolean;
  user: UserSession;
}> {
  const res = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.message || "Đăng nhập thất bại");
  return data;
}

export async function verifyMfa(token: string, otpCode: string): Promise<{
  token: string;
  mfaVerified: boolean;
  message: string;
}> {
  const res = await fetch("/api/auth/mfa/verify", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ otpCode }),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.message || "Xác thực OTP thất bại");
  return data;
}

export async function fetchMe(token: string): Promise<UserSession & { mfaVerified: boolean }> {
  const res = await fetch("/api/auth/me", {
    headers: { Authorization: `Bearer ${token}` },
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.message || data.error || "Phiên đăng nhập không hợp lệ");
  return data;
}

export async function callProtectedResource(
  token: string,
  method: "GET" | "POST",
  path: string,
  ctx: ZeroTrustContext
): Promise<ResourceCallResult> {
  const res = await fetch(path, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      "X-Sim-Hour": String(ctx.hour),
      "X-Sim-Device-Trusted": String(ctx.deviceTrusted),
      "X-Sim-Ip-Location": ctx.ipLocation,
      "X-Sim-Ip-Risk": String(ctx.ipRiskScore),
      "X-Sim-Records-Requested": String(ctx.recordsRequested),
    },
  });
  const data = await res.json();

  if (res.status === 401) {
    return {
      httpStatus: 401,
      ok: false,
      errorCode: data.error,
      errorMessage: data.message,
      aiVerdict: {
        decision: "SESSION_INVALIDATED",
        staticDecision: "N/A",
        riskScore: 1,
        mlAnomalyScore: 0,
        contextualRiskScore: 1,
        complianceTags: [],
        xaiReasons: [data.message || "JWT đã bị vô hiệu hóa do quyền vừa bị thu hồi."],
      },
    };
  }

  if (res.ok) {
    return {
      httpStatus: res.status,
      ok: true,
      records: data.records || [],
      aiVerdict: data.aiVerdict,
    };
  }

  return {
    httpStatus: res.status,
    ok: false,
    aiVerdict: {
      decision: data.decision,
      staticDecision: data.staticDecision,
      riskScore: data.riskScore ?? 0,
      mlAnomalyScore: data.mlAnomalyScore ?? 0,
      contextualRiskScore: data.contextualRiskScore ?? 0,
      complianceTags: data.complianceTags || [],
      xaiReasons: data.xaiReasons || [],
      enforcementMode: data.enforcementMode,
      mfaRequired: data.mfaRequired,
      mfaDemoHint: data.mfaDemoHint,
    },
  };
}

export async function fetchAdminUsers(token: string): Promise<AdminUserItem[]> {
  const res = await fetch("/api/admin/users", {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Không tải được danh sách Users từ PostgreSQL");
  return res.json();
}

export async function fetchAuditLogs(
  token: string,
  compliance = "ALL",
  decision = "ALL"
): Promise<AuditLogItem[]> {
  const qs = new URLSearchParams({ compliance, decision });
  const res = await fetch(`/api/admin/audit-logs?${qs.toString()}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Không tải được Audit Logs");
  return res.json();
}

export async function fetchRevocations(token: string): Promise<RevocationEventItem[]> {
  const res = await fetch("/api/admin/revocations", {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Không tải được lịch sử Revocation Events");
  return res.json();
}

export async function resetDemoDatabase(token: string): Promise<{ status: string; message: string }> {
  const res = await fetch("/api/admin/reset-demo", {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Reset demo thất bại");
  return res.json();
}

export async function aiRecommendRoles(): Promise<RoleScanResponse> {
  const res = await fetch("/ai-api/api/v1/roles/recommend", { method: "POST" });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "AI Role Recommendation thất bại");
  return data;
}

export async function aiSyncRolePermissions(userId?: string): Promise<RoleSyncResponse> {
  const res = await fetch("/ai-api/api/v1/roles/sync-permissions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(userId ? { user_id: userId } : {}),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "AI Sync Permissions thất bại");
  return data;
}

export async function fetchBenchmark(): Promise<Record<string, unknown>> {
  const res = await fetch("/ai-api/api/v1/benchmark");
  if (!res.ok) throw new Error("Không tải được Benchmark");
  return res.json();
}
