import React, { useEffect, useState } from "react";
import { BarChart3, Download, FileText } from "lucide-react";
import { AuditLogItem, fetchAuditLogs, fetchBenchmark } from "../api/client";

interface AuditBenchmarkTabProps {
  token: string;
}

interface BenchmarkStats {
  insider_recall: number;
  recall: number;
  precision: number;
  f1: number;
  fpr: number;
}

export const AuditBenchmarkTab: React.FC<AuditBenchmarkTabProps> = ({ token }) => {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [compliance, setCompliance] = useState("ALL");
  const [decision, setDecision] = useState("ALL");
  const [benchmark, setBenchmark] = useState<{
    total_requests: number;
    static_rbac: BenchmarkStats;
    ai_rbac: BenchmarkStats;
  } | null>(null);

  useEffect(() => {
    fetchAuditLogs(token, compliance, decision).then(setLogs).catch(() => {});
  }, [token, compliance, decision]);

  useEffect(() => {
    fetchBenchmark()
      .then((d) => setBenchmark(d as { total_requests: number; static_rbac: BenchmarkStats; ai_rbac: BenchmarkStats }))
      .catch(() => {});
  }, []);

  const exportCsv = () => {
    const header = ["requestId", "eventTime", "userId", "role", "resource", "action", "complianceTags", "staticDecision", "aiDecision", "riskScore", "enforcementMode"];
    const rows = logs.map((l) =>
      [l.requestId, l.eventTime, l.userId, l.role, `"${l.resource}"`, l.action, `"${l.complianceTags}"`, l.staticDecision, l.aiDecision, l.riskScore, l.enforcementMode].join(",")
    );
    const blob = new Blob([[header.join(","), ...rows].join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "finhealth_postgres_audit_logs.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Benchmark Section */}
      {benchmark && (
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-white flex items-center gap-2">
              <BarChart3 className="w-5 h-5 text-cyan-400" />
              Benchmark Định lượng từ FastAPI AI Service ({benchmark.total_requests} truy vấn)
            </h2>
          </div>

          <div className="grid md:grid-cols-5 gap-3">
            {[
              { label: "Insider Threat Detection", s: benchmark.static_rbac.insider_recall, a: benchmark.ai_rbac.insider_recall },
              { label: "Overall Recall", s: benchmark.static_rbac.recall, a: benchmark.ai_rbac.recall },
              { label: "Precision", s: benchmark.static_rbac.precision, a: benchmark.ai_rbac.precision },
              { label: "F1-Score", s: benchmark.static_rbac.f1, a: benchmark.ai_rbac.f1 },
              { label: "False Positive Rate", s: benchmark.static_rbac.fpr, a: benchmark.ai_rbac.fpr },
            ].map((m) => (
              <div key={m.label} className="bg-slate-950 border border-slate-800 rounded-xl p-3.5 space-y-2">
                <div className="text-xs text-slate-400">{m.label}</div>
                <div className="text-xs flex justify-between">
                  <span className="text-slate-400">Static:</span>
                  <span className="font-semibold text-slate-200">{(m.s * 100).toFixed(1)}%</span>
                </div>
                <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                  <div className="h-full bg-slate-500" style={{ width: `${m.s * 100}%` }} />
                </div>
                <div className="text-xs flex justify-between">
                  <span className="text-cyan-400">AI-RBAC:</span>
                  <span className="font-bold text-cyan-300">{(m.a * 100).toFixed(1)}%</span>
                </div>
                <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                  <div className="h-full bg-cyan-400" style={{ width: `${m.a * 100}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Real-time PostgreSQL Audit Trail */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <FileText className="w-5 h-5 text-emerald-400" />
            Nhật ký Kiểm toán Thời gian thực trong PostgreSQL ({logs.length} sự kiện)
          </h2>

          <div className="flex flex-wrap gap-2">
            <select
              value={compliance}
              onChange={(e) => setCompliance(e.target.value)}
              className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-xs text-white"
            >
              <option value="ALL">Tất cả chuẩn tuân thủ</option>
              <option value="HIPAA">HIPAA</option>
              <option value="GDPR">GDPR</option>
              <option value="SOX">SOX</option>
              <option value="PCI_DSS">PCI_DSS</option>
              <option value="SOC2">SOC2</option>
            </select>
            <select
              value={decision}
              onChange={(e) => setDecision(e.target.value)}
              className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-xs text-white"
            >
              <option value="ALL">Tất cả quyết định</option>
              <option value="ALLOW">ALLOW</option>
              <option value="STEP_UP_MFA">STEP_UP_MFA</option>
              <option value="DENY_AND_ALERT">DENY_AND_ALERT</option>
              <option value="REMEDIATED">REMEDIATED</option>
            </select>
            <button
              onClick={exportCsv}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 hover:bg-emerald-500/30 flex items-center gap-1.5"
            >
              <Download className="w-3.5 h-3.5" /> Xuất CSV
            </button>
          </div>
        </div>

        {logs.length === 0 ? (
          <p className="text-xs text-slate-400">Chưa có sự kiện mới. Hãy thực hiện thao tác ở Tab 1 hoặc Auto-Revoke ở Tab 2.</p>
        ) : (
          <div className="overflow-x-auto rounded-xl border border-slate-800">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950 text-slate-400">
                <tr>
                  <th className="px-3 py-2">Request</th>
                  <th className="px-3 py-2">User (Role)</th>
                  <th className="px-3 py-2">Resource / Action</th>
                  <th className="px-3 py-2">Compliance</th>
                  <th className="px-3 py-2">Static</th>
                  <th className="px-3 py-2">AI-RBAC</th>
                  <th className="px-3 py-2">Risk</th>
                  <th className="px-3 py-2">Mode</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {logs.map((l) => (
                  <tr key={l.id} className="hover:bg-slate-800/40">
                    <td className="px-3 py-2 font-mono text-slate-300">{l.requestId}</td>
                    <td className="px-3 py-2 text-white">{l.userId} ({l.role})</td>
                    <td className="px-3 py-2 text-slate-300">{l.resource}:{l.action}</td>
                    <td className="px-3 py-2 text-amber-300">{l.complianceTags}</td>
                    <td className="px-3 py-2 text-slate-300">{l.staticDecision}</td>
                    <td className="px-3 py-2 font-semibold">
                      <span
                        className={
                          l.aiDecision === "ALLOW"
                            ? "text-emerald-400"
                            : l.aiDecision === "STEP_UP_MFA"
                            ? "text-amber-400"
                            : l.aiDecision === "REMEDIATED"
                            ? "text-cyan-400"
                            : "text-red-400"
                        }
                      >
                        {l.aiDecision}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-slate-200">{(l.riskScore * 100).toFixed(0)}%</td>
                    <td className="px-3 py-2 text-slate-400">{l.enforcementMode}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
