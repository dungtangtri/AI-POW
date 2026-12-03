import React, { useEffect, useState } from "react";
import { RefreshCw, ScanSearch, Scissors, ShieldCheck, ArrowRightLeft } from "lucide-react";
import {
  AdminUserItem,
  aiAutoRevoke,
  aiScanPrivilegeCreep,
  AutoRevokeResponse,
  fetchAdminUsers,
  fetchRevocations,
  resetDemoDatabase,
  RevocationEventItem,
  ScanResponse,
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
  const [scanResult, setScanResult] = useState<ScanResponse | null>(null);
  const [revokeResult, setRevokeResult] = useState<AutoRevokeResponse | null>(null);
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

  const handleScan = async () => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await aiScanPrivilegeCreep();
      setScanResult(res);
      setBanner(
        `AI Service đã kéo snapshot từ Spring Boot (HMAC-SHA256) và phát hiện ${res.over_privileged_users} tài khoản dư thừa quyền.`
      );
    } finally {
      setBusy(false);
    }
  };

  const handleAutoRevoke = async (userId?: string) => {
    setBusy(true);
    setBanner(null);
    try {
      const res = await aiAutoRevoke(userId);
      setRevokeResult(res);
      await loadData();
      onRefreshCurrentUser();
      const postScan = await aiScanPrivilegeCreep();
      setScanResult(postScan);
      setBanner(
        `AI Service đã gọi ngược POST /api/internal/permissions/revoke sang Spring Boot → Thu hồi ${res.total_revoked_permissions} quyền trên PostgreSQL & vô hiệu hóa JWT cũ!`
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
      setRevokeResult(null);
      await loadData();
      const postScan = await aiScanPrivilegeCreep();
      setScanResult(postScan);
      setBanner(res.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <ArrowRightLeft className="w-5 h-5 text-cyan-400" />
            AI-RBAC Service → Spring Boot Callback (Privilege Creep Auto-Revoke)
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            FastAPI AI Service quét dữ liệu PostgreSQL qua <code className="text-cyan-400">GET /api/internal/iam/snapshot</code> và gọi ngược{" "}
            <code className="text-emerald-400">POST /api/internal/permissions/revoke</code> (ký HMAC-SHA256).
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            disabled={busy}
            onClick={handleScan}
            className="px-3.5 py-2 rounded-lg text-xs font-semibold bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 hover:bg-cyan-500/30 flex items-center gap-1.5"
          >
            <ScanSearch className="w-4 h-4" /> 1. AI Scan Privilege Creep
          </button>
          <button
            disabled={busy}
            onClick={() => handleAutoRevoke()}
            className="px-3.5 py-2 rounded-lg text-xs font-semibold bg-red-500 hover:bg-red-400 text-white flex items-center gap-1.5"
          >
            <Scissors className="w-4 h-4" /> 2. AI Auto-Revoke → Spring Boot DB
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
            <div className="text-xs text-slate-400">Tổng nhân sự (PostgreSQL)</div>
            <div className="text-2xl font-bold text-white mt-1">{scanResult.total_users}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">Tài khoản Privilege Creep</div>
            <div className="text-2xl font-bold text-amber-400 mt-1">{scanResult.over_privileged_users}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">Quyền dư thừa phát hiện</div>
            <div className="text-2xl font-bold text-red-400 mt-1">{scanResult.total_excess_permissions}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
            <div className="text-xs text-slate-400">Tuân thủ Least Privilege</div>
            <div className="text-2xl font-bold text-emerald-400 mt-1">{scanResult.least_privilege_compliance_pct}%</div>
          </div>
        </div>
      )}

      {revokeResult && revokeResult.results.length > 0 && (
        <div className="bg-slate-900 border border-emerald-500/30 rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-emerald-300 mb-3">
            Kết quả Callback mới nhất từ AI-RBAC Service → Spring Boot
          </h3>
          <div className="space-y-2 text-xs">
            {revokeResult.results.map((r) => (
              <div key={r.user_id} className="rounded-lg bg-slate-950 border border-slate-800 p-3 flex flex-wrap justify-between gap-2">
                <div>
                  <strong className="text-white">{r.full_name}</strong> ({r.user_id} • {r.role}) — Thu hồi:{" "}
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
          Lịch sử Thu hồi Quyền lưu trong PostgreSQL (revocation_events)
        </h3>
        {revocations.length === 0 ? (
          <p className="text-xs text-slate-400">Chưa có sự kiện thu hồi nào. Hãy bấm "2. AI Auto-Revoke → Spring Boot DB" ở trên.</p>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-slate-800">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950 text-slate-400">
                <tr>
                  <th className="px-3 py-2">User</th>
                  <th className="px-3 py-2">Role</th>
                  <th className="px-3 py-2">Quyền đã thu hồi</th>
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
