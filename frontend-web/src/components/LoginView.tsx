import React, { useEffect, useState } from "react";
import { ShieldCheck, UserCheck, KeyRound, AlertCircle } from "lucide-react";
import { fetchPersonas, login, PersonaItem, UserSession } from "../api/client";

interface LoginViewProps {
  onLoginSuccess: (token: string, user: UserSession, mfaVerified: boolean) => void;
}

export const LoginView: React.FC<LoginViewProps> = ({ onLoginSuccess }) => {
  const [personas, setPersonas] = useState<PersonaItem[]>([]);
  const [username, setUsername] = useState("analyst1");
  const [password, setPassword] = useState("password123");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchPersonas()
      .then(setPersonas)
      .catch(() => setError("Không kết nối được Spring Boot Backend (:8080)."));
  }, []);

  const handleLogin = async (u: string, p: string) => {
    setLoading(true);
    setError(null);
    try {
      const res = await login(u, p);
      onLoginSuccess(res.token, res.user, res.mfaVerified);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Đăng nhập thất bại");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 px-4 py-10">
      <div className="max-w-5xl w-full grid md:grid-cols-2 gap-8 items-start">
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-8 shadow-2xl">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-2.5 rounded-xl bg-cyan-500/15 text-cyan-400">
              <ShieldCheck className="w-7 h-7" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">FinHealth Zero-Trust IAM</h1>
              <p className="text-xs text-slate-400">Spring Boot PEP + PostgreSQL 16 + FastAPI AI-RBAC</p>
            </div>
          </div>

          <p className="text-sm text-slate-300 mb-6">
            Đăng nhập để lấy JWT từ Spring Boot Backend (có <code className="text-cyan-400">token_version</code> và xác thực ngược từ AI-RBAC). Mật khẩu demo chung: <code className="text-emerald-400">password123</code>.
          </p>

          {error && (
            <div className="mb-4 flex items-center gap-2 rounded-lg bg-red-500/10 border border-red-500/40 px-3 py-2 text-sm text-red-300">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleLogin(username, password);
            }}
            className="space-y-4"
          >
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Username</label>
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white focus:border-cyan-400 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-sm text-white focus:border-cyan-400 focus:outline-none"
              />
            </div>
            <button
              disabled={loading}
              type="submit"
              className="w-full flex items-center justify-center gap-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-semibold py-2.5 text-sm transition disabled:opacity-50"
            >
              <KeyRound className="w-4 h-4" />
              {loading ? "Đang xác thực..." : "Đăng nhập JWT"}
            </button>
          </form>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
          <div className="flex items-center gap-2 mb-3">
            <UserCheck className="w-5 h-5 text-emerald-400" />
            <h2 className="text-lg font-semibold text-white">Đăng nhập nhanh theo Persona Demo</h2>
          </div>
          <p className="text-xs text-slate-400 mb-4">
            Chọn 1 tài khoản để thử các kịch bản: Insider Threat 03:00 AM (analyst1), Step-up MFA (doctor1), Privilege Creep (hr1), hoặc Vi phạm RBAC (intern2).
          </p>
          <div className="space-y-2.5">
            {personas.map((p) => (
              <button
                key={p.userId}
                disabled={loading}
                onClick={() => handleLogin(p.username, "password123")}
                className="w-full text-left rounded-xl bg-slate-950/70 hover:bg-slate-800 border border-slate-800 hover:border-cyan-500/50 px-4 py-3 transition flex items-center justify-between"
              >
                <div>
                  <div className="font-semibold text-sm text-white">
                    {p.fullName} <span className="text-xs font-normal text-cyan-400">({p.role})</span>
                  </div>
                  <div className="text-xs text-slate-400">
                    username: <code>{p.username}</code> • {p.department}
                    {p.previousDepartment && (
                      <span className="ml-2 text-amber-400">⚠️ Từng ở {p.previousDepartment} (Privilege Creep)</span>
                    )}
                  </div>
                </div>
                <span className="text-xs font-medium text-cyan-400 shrink-0">Login →</span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
