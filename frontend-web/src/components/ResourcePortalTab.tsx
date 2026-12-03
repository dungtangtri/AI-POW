import React, { useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Database,
  Lock,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import {
  callProtectedResource,
  ResourceCallResult,
  UserSession,
  verifyMfa,
  ZeroTrustContext,
} from "../api/client";

interface ResourcePortalTabProps {
  token: string;
  user: UserSession;
  mfaVerified: boolean;
  onTokenUpgrade: (newToken: string, mfa: boolean) => void;
  onSessionInvalidated: () => void;
}

interface PendingAction {
  method: "GET" | "POST";
  path: string;
  label: string;
}

export const ResourcePortalTab: React.FC<ResourcePortalTabProps> = ({
  token,
  user,
  mfaVerified,
  onTokenUpgrade,
  onSessionInvalidated,
}) => {
  const [ctx, setCtx] = useState<ZeroTrustContext>({
    hour: 10,
    deviceTrusted: true,
    ipLocation: "VN-Office-HQ",
    ipRiskScore: 0.08,
    recordsRequested: 5,
  });

  const [loading, setLoading] = useState(false);
  const [lastActionLabel, setLastActionLabel] = useState<string>("");
  const [result, setResult] = useState<ResourceCallResult | null>(null);
  const [pendingAction, setPendingAction] = useState<PendingAction | null>(null);
  const [otpInput, setOtpInput] = useState("123456");
  const [mfaError, setMfaError] = useState<string | null>(null);

  const applyPreset = (name: "normal" | "insider" | "mfa") => {
    if (name === "normal") {
      setCtx({
        hour: 10,
        deviceTrusted: true,
        ipLocation: "VN-Office-HQ",
        ipRiskScore: 0.08,
        recordsRequested: 5,
      });
    } else if (name === "insider") {
      setCtx({
        hour: 3,
        deviceTrusted: false,
        ipLocation: "RU-Unknown-Proxy",
        ipRiskScore: 0.92,
        recordsRequested: 800,
      });
    } else {
      setCtx({
        hour: 21,
        deviceTrusted: true,
        ipLocation: "VN-Cafe-WiFi",
        ipRiskScore: 0.45,
        recordsRequested: 15,
      });
    }
  };

  const executeAction = async (
    action: PendingAction,
    overrideToken?: string
  ) => {
    setLoading(true);
    setLastActionLabel(action.label);
    try {
      const res = await callProtectedResource(
        overrideToken || token,
        action.method,
        action.path,
        ctx
      );
      setResult(res);
      if (res.httpStatus === 428) {
        setPendingAction(action);
        setMfaError(null);
      } else {
        setPendingAction(null);
      }
      if (res.httpStatus === 401) {
        setTimeout(() => onSessionInvalidated(), 1800);
      }
    } finally {
      setLoading(false);
    }
  };

  const handleMfaSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pendingAction) return;
    setMfaError(null);
    try {
      const mfaRes = await verifyMfa(token, otpInput);
      onTokenUpgrade(mfaRes.token, true);
      await executeAction(pendingAction, mfaRes.token);
    } catch (err: unknown) {
      setMfaError(err instanceof Error ? err.message : "OTP không hợp lệ");
    }
  };

  const verdict = result?.aiVerdict;
  const riskPct = verdict ? Math.round(verdict.riskScore * 100) : 0;

  return (
    <div className="space-y-6">
      {/* Zero Trust Context Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h2 className="text-base font-semibold text-white flex items-center gap-2">
              <Activity className="w-5 h-5 text-cyan-400" />
              Ngữ cảnh Zero-Trust gửi tới Spring Boot PEP → AI-RBAC
            </h2>
            <p className="text-xs text-slate-400">
              Trạng thái JWT hiện tại: <code className="text-cyan-400">token_version={user.tokenVersion}</code> •{" "}
              MFA:{" "}
              <span className={mfaVerified ? "text-emerald-400 font-semibold" : "text-amber-400 font-semibold"}>
                {mfaVerified ? "Đã xác thực" : "Chưa xác thực"}
              </span>
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => applyPreset("normal")}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 hover:bg-emerald-500/25"
            >
              ✅ Giờ hành chính (10:00)
            </button>
            <button
              onClick={() => applyPreset("insider")}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-red-500/15 text-red-300 border border-red-500/30 hover:bg-red-500/25"
            >
              🚨 Insider Threat (03:00, IP Nga, 800 rows)
            </button>
            <button
              onClick={() => applyPreset("mfa")}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-amber-500/15 text-amber-300 border border-amber-500/30 hover:bg-amber-500/25"
            >
              🔐 Trực tối (21:30, Cafe Wi-Fi)
            </button>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Giờ truy cập ({ctx.hour}:00)</label>
            <input
              type="range"
              min={0}
              max={23}
              value={ctx.hour}
              onChange={(e) => setCtx({ ...ctx, hour: Number(e.target.value) })}
              className="w-full accent-cyan-400"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">IP Risk ({ctx.ipRiskScore.toFixed(2)})</label>
            <input
              type="range"
              min={0}
              max={1}
              step={0.01}
              value={ctx.ipRiskScore}
              onChange={(e) => setCtx({ ...ctx, ipRiskScore: Number(e.target.value) })}
              className="w-full accent-cyan-400"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Vị trí / Nguồn IP</label>
            <input
              value={ctx.ipLocation}
              onChange={(e) => setCtx({ ...ctx, ipLocation: e.target.value })}
              className="w-full rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Số bản ghi yêu cầu</label>
            <input
              type="number"
              min={1}
              max={5000}
              value={ctx.recordsRequested}
              onChange={(e) => setCtx({ ...ctx, recordsRequested: Number(e.target.value) })}
              className="w-full rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-white"
            />
          </div>
          <div className="flex items-end pb-1">
            <label className="flex items-center gap-2 text-xs text-slate-200 cursor-pointer">
              <input
                type="checkbox"
                checked={ctx.deviceTrusted}
                onChange={(e) => setCtx({ ...ctx, deviceTrusted: e.target.checked })}
                className="rounded accent-cyan-400"
              />
              Thiết bị tin cậy (Managed)
            </label>
          </div>
        </div>
      </div>

      {/* Resource Actions Grid */}
      <div className="grid md:grid-cols-3 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-white">🏥 Y tế (HIPAA)</h3>
            <span className="text-[11px] px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300">patient_records</span>
          </div>
          <p className="text-xs text-slate-400">Hồ sơ bệnh án điện tử (PHI) trong PostgreSQL.</p>
          <div className="flex gap-2">
            <button
              disabled={loading}
              onClick={() =>
                executeAction({ method: "GET", path: "/api/healthcare/patients", label: "Đọc Hồ sơ Bệnh nhân (HIPAA)" })
              }
              className="flex-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium py-2 text-white"
            >
              Read Patients
            </button>
            <button
              disabled={loading}
              onClick={() =>
                executeAction({ method: "POST", path: "/api/healthcare/patients/export", label: "Export Hồ sơ Bệnh nhân (HIPAA)" })
              }
              className="flex-1 rounded-lg bg-cyan-500/20 hover:bg-cyan-500/30 border border-cyan-500/40 text-xs font-medium py-2 text-cyan-300"
            >
              Export PHI
            </button>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-white">🏦 Tài chính (SOX / PCI-DSS)</h3>
            <span className="text-[11px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-300">client_transactions</span>
          </div>
          <p className="text-xs text-slate-400">Giao dịch khách hàng & tài khoản thẻ trong PostgreSQL.</p>
          <div className="flex gap-2">
            <button
              disabled={loading}
              onClick={() =>
                executeAction({ method: "GET", path: "/api/finance/transactions", label: "Xem Giao dịch Khách hàng (SOX)" })
              }
              className="flex-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium py-2 text-white"
            >
              Read Tx
            </button>
            <button
              disabled={loading}
              onClick={() =>
                executeAction({ method: "POST", path: "/api/finance/transactions/export", label: "Export Giao dịch Khách hàng (SOX/PCI-DSS)" })
              }
              className="flex-1 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 border border-amber-500/40 text-xs font-medium py-2 text-amber-300"
            >
              Export Tx
            </button>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-white">👥 Nhân sự (GDPR)</h3>
            <span className="text-[11px] px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300">employee_hr_data</span>
          </div>
          <p className="text-xs text-slate-400">Hồ sơ lương & đánh giá nhân sự trong PostgreSQL.</p>
          <div className="flex gap-2">
            <button
              disabled={loading}
              onClick={() =>
                executeAction({ method: "GET", path: "/api/hr/employees", label: "Xem Dữ liệu Nhân sự (GDPR)" })
              }
              className="flex-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium py-2 text-white"
            >
              Read HR
            </button>
            <button
              disabled={loading}
              onClick={() =>
                executeAction({ method: "POST", path: "/api/hr/employees/export", label: "Export Dữ liệu Nhân sự (GDPR)" })
              }
              className="flex-1 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/40 text-xs font-medium py-2 text-emerald-300"
            >
              Export HR
            </button>
          </div>
        </div>
      </div>

      {/* Verdict & PostgreSQL Data Result */}
      {result && verdict && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-4">
            <div>
              <div className="text-xs text-slate-400 mb-1">Kết quả từ Spring Boot PEP ({lastActionLabel})</div>
              <div className="flex items-center gap-3">
                {result.ok ? (
                  <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/40">
                    <CheckCircle2 className="w-4 h-4" /> HTTP {result.httpStatus} — ALLOW
                  </span>
                ) : result.httpStatus === 428 ? (
                  <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-bold bg-amber-500/20 text-amber-300 border border-amber-500/40">
                    <Lock className="w-4 h-4" /> HTTP 428 — STEP-UP MFA REQUIRED
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-bold bg-red-500/20 text-red-300 border border-red-500/40">
                    <ShieldAlert className="w-4 h-4" /> HTTP {result.httpStatus} — {verdict.decision}
                  </span>
                )}
                <span className="text-xs px-2.5 py-1 rounded bg-slate-800 text-slate-300">
                  Static RBAC: <strong>{verdict.staticDecision}</strong>
                </span>
              </div>
            </div>

            <div className="w-64">
              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-400">Zero-Trust Risk Score</span>
                <span className="font-bold text-white">{riskPct}% (ML: {(verdict.mlAnomalyScore * 100).toFixed(0)}%)</span>
              </div>
              <div className="h-3 rounded-full bg-slate-800 overflow-hidden">
                <div
                  className={`h-full transition-all ${
                    riskPct >= 70 ? "bg-red-500" : riskPct >= 40 ? "bg-amber-400" : "bg-emerald-400"
                  }`}
                  style={{ width: `${Math.min(100, riskPct)}%` }}
                />
              </div>
            </div>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-cyan-400 mb-2">
              Giải thích Explainable AI (XAI) & Tuân thủ ({verdict.complianceTags.join(", ") || "IAM"})
            </h4>
            <ul className="space-y-1.5 text-sm text-slate-200">
              {verdict.xaiReasons.map((r, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="text-cyan-400 mt-0.5">•</span>
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>

          {result.ok && result.records && result.records.length > 0 && (
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-400 mb-2 flex items-center gap-1.5">
                <Database className="w-4 h-4" /> Dữ liệu thật truy xuất từ PostgreSQL ({result.records.length} bản ghi)
              </h4>
              <div className="overflow-x-auto rounded-xl border border-slate-800">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-950 text-slate-400">
                    <tr>
                      {Object.keys(result.records[0]).map((col) => (
                        <th key={col} className="px-3 py-2 font-medium">{col}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {result.records.map((row, idx) => (
                      <tr key={idx} className="hover:bg-slate-800/50">
                        {Object.values(row).map((val, cIdx) => (
                          <td key={cIdx} className="px-3 py-2 text-slate-200">{String(val)}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Step-Up MFA Modal */}
      {pendingAction && (
        <div className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4">
          <div className="max-w-md w-full bg-slate-900 border border-amber-500/40 rounded-2xl p-6 shadow-2xl space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-amber-500/20 text-amber-400">
                <AlertTriangle className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-lg font-bold text-white">Yêu cầu Step-up MFA (HTTP 428)</h3>
                <p className="text-xs text-slate-400">Ngữ cảnh có rủi ro trung bình — xác thực OTP để tiếp tục.</p>
              </div>
            </div>

            {mfaError && (
              <div className="text-xs text-red-300 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
                {mfaError}
              </div>
            )}

            <form onSubmit={handleMfaSubmit} className="space-y-3">
              <div>
                <label className="block text-xs text-slate-400 mb-1">
                  Mã OTP (OTP Demo: <code className="text-amber-300">123456</code>)
                </label>
                <input
                  value={otpInput}
                  onChange={(e) => setOtpInput(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white tracking-widest"
                />
              </div>
              <div className="flex gap-2 justify-end">
                <button
                  type="button"
                  onClick={() => setPendingAction(null)}
                  className="px-4 py-2 rounded-lg text-xs font-medium bg-slate-800 text-slate-300 hover:bg-slate-700"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg text-xs font-semibold bg-amber-500 text-slate-950 hover:bg-amber-400 flex items-center gap-1.5"
                >
                  <ShieldCheck className="w-4 h-4" /> Xác thực & Mở dữ liệu
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
