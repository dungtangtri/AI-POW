import React, { useState } from "react";
import { LogOut, Shield, LockKeyhole, Users, FileBarChart2 } from "lucide-react";
import { fetchMe, UserSession } from "./api/client";
import { LoginView } from "./components/LoginView";
import { ResourcePortalTab } from "./components/ResourcePortalTab";
import { SocGovernanceTab } from "./components/SocGovernanceTab";
import { AuditBenchmarkTab } from "./components/AuditBenchmarkTab";

type ActiveTab = "portal" | "soc" | "audit";

export function App() {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<UserSession | null>(null);
  const [mfaVerified, setMfaVerified] = useState(false);
  const [activeTab, setActiveTab] = useState<ActiveTab>("portal");

  const handleLoginSuccess = (newToken: string, u: UserSession, mfa: boolean) => {
    setToken(newToken);
    setUser(u);
    setMfaVerified(mfa);
  };

  const handleLogout = () => {
    setToken(null);
    setUser(null);
    setMfaVerified(false);
  };

  const handleRefreshMe = async () => {
    if (!token) return;
    try {
      const me = await fetchMe(token);
      setUser(me);
      setMfaVerified(me.mfaVerified);
    } catch {
      handleLogout();
    }
  };

  if (!token || !user) {
    return <LoginView onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-cyan-500/15 text-cyan-400">
              <Shield className="w-6 h-6" />
            </div>
            <div>
              <div className="font-bold text-white text-sm md:text-base">
                FinHealth AI-Powered RBAC & Zero-Trust Microservice Portal
              </div>
              <div className="text-xs text-slate-400">
                Spring Boot PEP (:8080) ↔ PostgreSQL 16 ↔ FastAPI AI-RBAC (:8000)
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="text-right">
              <div className="text-xs font-semibold text-white">
                {user.fullName} <span className="text-cyan-400">({user.role})</span>
              </div>
              <div className="text-[11px] text-slate-400">
                {user.department} • token v{user.tokenVersion}
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 text-slate-200 flex items-center gap-1.5"
            >
              <LogOut className="w-3.5 h-3.5" /> Đăng xuất
            </button>
          </div>
        </div>

        <div className="max-w-7xl mx-auto px-4 flex gap-2 border-t border-slate-800/70 pt-2">
          <button
            onClick={() => setActiveTab("portal")}
            className={`px-4 py-2 text-xs font-semibold rounded-t-lg flex items-center gap-1.5 border-b-2 transition ${
              activeTab === "portal"
                ? "border-cyan-400 text-cyan-300 bg-slate-800/50"
                : "border-transparent text-slate-400 hover:text-white"
            }`}
          >
            <LockKeyhole className="w-4 h-4" /> 1. Resource Portal & Zero-Trust PEP
          </button>
          <button
            onClick={() => setActiveTab("soc")}
            className={`px-4 py-2 text-xs font-semibold rounded-t-lg flex items-center gap-1.5 border-b-2 transition ${
              activeTab === "soc"
                ? "border-cyan-400 text-cyan-300 bg-slate-800/50"
                : "border-transparent text-slate-400 hover:text-white"
            }`}
          >
            <Users className="w-4 h-4" /> 2. Role Definition & Dynamic Sync (Pha 1 & 2)
          </button>
          <button
            onClick={() => setActiveTab("audit")}
            className={`px-4 py-2 text-xs font-semibold rounded-t-lg flex items-center gap-1.5 border-b-2 transition ${
              activeTab === "audit"
                ? "border-cyan-400 text-cyan-300 bg-slate-800/50"
                : "border-transparent text-slate-400 hover:text-white"
            }`}
          >
            <FileBarChart2 className="w-4 h-4" /> 3. PostgreSQL Audit Trail & Benchmark
          </button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6">
        {activeTab === "portal" && (
          <ResourcePortalTab
            token={token}
            user={user}
            mfaVerified={mfaVerified}
            onTokenUpgrade={(newTok, mfa) => {
              setToken(newTok);
              setMfaVerified(mfa);
            }}
            onSessionInvalidated={handleLogout}
          />
        )}
        {activeTab === "soc" && (
          <SocGovernanceTab token={token} onRefreshCurrentUser={handleRefreshMe} />
        )}
        {activeTab === "audit" && <AuditBenchmarkTab token={token} />}
      </main>
    </div>
  );
}

export default App;
