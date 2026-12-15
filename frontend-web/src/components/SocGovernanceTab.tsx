import React, { useEffect, useState } from "react";
import { RefreshCw, ScanSearch, Scissors, ShieldCheck, ArrowRightLeft } from "lucide-react";
import {
  AdminUserItem,
  aiRecommendRoles,
  aiSyncRolePermissions,
  fetchAdminUsers,
  fetchRevocations,
  resetDemoDatabase,
  RevocationEventItem,
  RoleScanResponse,
  RoleSyncResponse,
} from "../api/client";

interface SocGovernanceTabProps {
  token: string;
  onRefreshCurrentUser: () => void;
}

export const SocGovernanceTab: React.FC<SocGovernanceTabProps> = ({
  token,
  onRefreshCurrentUser,
}) => {
  const [users, setUsers] = useState<AdminUserItem[]>([]);
  const [revocations, setRevocations] = useState<RevocationEventItem[]>([]);
  const [scanResult, setScanResult] = useState<RoleScanResponse | null>(null);
  const [syncResult, setSyncResult] = useState<RoleSyncResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);

  const loadData = async () => {
    const [uList, rList] = await Promise.all([
      fetchAdminUsers(token),
      fetchRevocations(token),
    ]);
    setUsers(uList);
    setRevocations(rList);
  };

  useEffect(() => {
    loadData().catch(() => {});
  }, [token]);

  const handleRecommend = async () => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await aiRecommendRoles();
      setScanResult(res);
      setBanner(
        `Pha 1 (Random Forest Classifier, CV Acc ${(res.model_cv_accuracy * 100).toFixed(1)}%): phát hiện ${res.misaligned_users} tài khoản có quyền ngoài phạm vi vai trò được đề xuất.`
      );
    } finally {
      setBusy(false);
    }
  };

  const handleSyncPermissions = async (userId?: string) => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await aiSyncRolePermissions(userId);
      setSyncResult(res);
      await loadData();
      onRefreshCurrentUser();
      const postScan = await aiRecommendRoles();
      setScanResult(postScan);
      setBanner(
        `Pha 2 Callback: AI Service đã gọi POST /api/internal/permissions/revoke sang Spring Boot → Đồng bộ ${res.total_revoked_permissions} quyền trên PostgreSQL & vô hiệu hóa JWT cũ!`
      );
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async () => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await resetDemoDatabase(token);
      setSyncResult(null);
      await loadData();
      const postScan = await aiRecommendRoles();
      setScanResult(postScan);
      setBanner(res.message);
    } finally {
      setBusy(false);
    }
  };

  const misalignedList = scanResult ? scanResult.recommendations.filter((r) => !r.role_aligned) : [];

  return (
    <div className="space-y-6">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <ArrowRightLeft className="w-5 h-5 text-cyan-400" />
            Pha 1 Role Recommendation (Random Forest) & Pha 2 Dynamic Role Sync → Spring Boot DB
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            FastAPI AI Service kéo snapshot từ PostgreSQL qua <code className="text-cyan-400">GET /api/internal/iam/snapshot</code>,
            gợi ý vai trò bằng Random Forest và gọi ngược{" "}
            <code className="text-emerald-400">POST /api/internal/permissions/revoke</code> (ký HMAC-SHA256) để đồng bộ quyền.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            disabled={busy}
            onClick={handleRecommend}
            className="px-3.5 py-2 rounded-lg text-xs font-semibold bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 hover:bg-cyan-500/30 flex items-center gap-1.5"
          >
            <ScanSearch className="w-4 h-4" /> 1. Pha 1: Random Forest Role Scan
          </button>
          <button
            disabled={busy}
            onClick={() => handleSyncPermissions()}
            className="px-3.5 py-2 rounded-lg text-xs font-semibold bg-red-500 hover:bg-red-400 text-white flex items-center gap-1.5"
          >
            <Scissors className="w-4 h-4" /> 2. Pha 2: Dynamic Role Sync → DB
          </button>
          <button
            disabled={busy}
            onClick={handleReset}
            className="px-3.5 py-2 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 flex items-center gap-1.5"
          >
            <RefreshCw className="w-4 h-4" /> Reset Demo DB
          </button>
        </div>
      </div>

      {banner && (
        <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/40 px-4 py-3 text-sm text-emerald-300 flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 shrink-0" />
          <span>{banner}</span>
        </div>
      )}

      {scanResult && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">Random Forest CV Accuracy</div>
            <div className="text-2xl font-bold text-cyan-400 mt-1">
              {(scanResult.model_cv_accuracy * 100).toFixed(1)}%
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">Tài khoản lệch quyền vai trò</div>
            <div className="text-2xl font-bold text-amber-400 mt-1">{scanResult.misaligned_users}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">Quyền ngoài vai trò phát hiện</div>
            <div className="text-2xl font-bold text-red-400 mt-1">{scanResult.total_extra_permissions}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">Tuân thủ Role Alignment</div>
            <div className="text-2xl font-bold text-emerald-400 mt-1">{scanResult.role_alignment_pct}%</div>
          </div>
        </div>
      )}

      {misalignedList.length > 0 && (
        <div className="bg-slate-900 border border-amber-500/30 rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-amber-300 mb-3">
            Gợi ý Điều chỉnh Quyền từ Random Forest (Pha 1 → Pha 2)
          </h3>
          <div className="space-y-2 text-xs">
            {misalignedList.map((r) => (
              <div key={r.user_id} className="rounded-lg bg-slate-950 border border-slate-800 p-3 flex flex-wrap justify-between gap-2">
                <div>
                  <strong className="text-white">{r.full_name}</strong> ({r.user_id} • AI đề xuất: <span className="text-cyan-300">{r.recommended_role}</span> — {(r.confidence * 100).toFixed(1)}%) — Quyền ngoài vai trò:{" "}
                  <code className="text-red-300">{r.extra_permissions.join(", ")}</code>
                </div>
                <div className="text-slate-400">
                  Hành vi chính: {r.top_features.join(", ")}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {syncResult && syncResult.results.length > 0 && (
        <div className="bg-slate-900 border border-emerald-500/30 rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-emerald-300 mb-3">
            Kết quả Callback mới nhất từ AI-RBAC Service → Spring Boot
          </h3>
          <div className="space-y-2 text-xs">
            {syncResult.results.map((r) => (
              <div key={r.user_id} className="rounded-lg bg-slate-950 border border-slate-800 p-3 flex flex-wrap justify-between gap-2">
                <div>
                  <strong className="text-white">{r.full_name}</strong> ({r.user_id} • {r.role}) — Đồng bộ/thu hồi:{" "}
                  <code className="text-red-300">{r.revoked_permissions.join(", ")}</code>
                </div>
                <div className="text-emerald-400">
                  HTTP {r.backend_status} • New token_version: {r.token_version_after}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* PostgreSQL Revocation Events Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
        <h3 className="text-sm font-semibold text-white mb-3">
          Lịch sử Điều chỉnh & Thu hồi Quyền lưu trong PostgreSQL (revocation_events)
        </h3>
        {revocations.length === 0 ? (
          <p className="text-xs text-slate-400">Chưa có sự kiện đồng bộ quyền nào. Hãy bấm "2. Pha 2: Dynamic Role Sync → DB" ở trên.</p>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-slate-800">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950 text-slate-400">
                <tr>
                  <th className="px-3 py-2">User</th>
                  <th className="px-3 py-2">Role</th>
                  <th className="px-3 py-2">Quyền đã đồng bộ/thu hồi</th>
                  <th className="px-3 py-2">Triggered By</th>
                  <th className="px-3 py-2">Compliance</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {revocations.map((ev) => (
                  <tr key={ev.id}>
                    <td className="px-3 py-2 text-white font-medium">{ev.fullName} ({ev.userId})</td>
                    <td className="px-3 py-2 text-cyan-300">{ev.role}</td>
                    <td className="px-3 py-2 text-red-300">{ev.revokedPermissions.join(", ")}</td>
                    <td className="px-3 py-2 text-emerald-400">{ev.triggeredBy}</td>
                    <td className="px-3 py-2 text-amber-300">{ev.complianceRisks}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Live Users & Active Permissions in PostgreSQL */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5">
        <h3 className="text-sm font-semibold text-white mb-3">
          Bảng Quyền Thực tế trên PostgreSQL (18 nhân sự)
        </h3>
        <div className="overflow-x-auto rounded-xl border border-slate-800">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950 text-slate-400">
              <tr>
                <th className="px-3 py-2">User</th>
                <th className="px-3 py-2">Role / Dept</th>
                <th className="px-3 py-2">Token Ver</th>
                <th className="px-3 py-2">Active Permissions</th>
                <th className="px-3 py-2">Revoked Permissions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {users.map((u) => (
                <tr key={u.userId} className="hover:bg-slate-800/40">
                  <td className="px-3 py-2 text-white font-medium">
                    {u.fullName}
                    <div className="text-[11px] text-slate-400">{u.userId} ({u.username})</div>
                  </td>
                  <td className="px-3 py-2 text-slate-300">
                    {u.role}
                    <div className="text-[11px] text-slate-400">{u.department}</div>
                  </td>
                  <td className="px-3 py-2 text-cyan-400 font-mono">v{u.tokenVersion}</td>
                  <td className="px-3 py-2 text-emerald-300">{u.activePermissions.join(", ")}</td>
                  <td className="px-3 py-2 text-red-400">{u.revokedPermissions.join(", ") || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
