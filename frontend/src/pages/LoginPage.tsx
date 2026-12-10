import React, { useState } from 'react';
import { AlertCircle, Droplets, Lock, ShieldCheck, User as UserIcon } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('AquaOpt@2026');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(username, password);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F4F7FA] flex flex-col justify-center items-center p-4">
      <div className="w-full max-w-md bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden">
        <div className="bg-[#0B1F35] px-6 py-6 text-white">
          <div className="flex items-center gap-3 mb-2">
            <div className="w-10 h-10 rounded-lg bg-[#0875C9] flex items-center justify-center">
              <Droplets className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-wide">AQUAOPT</h1>
              <p className="text-xs text-[#00B8A9] font-medium">
                Intelligent Water Reuse & Cost Optimisation
              </p>
            </div>
          </div>
          <p className="text-xs text-slate-300 mt-2">
            Optimise Water. Protect Reliability. Enable Sustainable Cooling.
          </p>
        </div>

        <div className="p-6">
          <div className="mb-4 px-3 py-2 rounded bg-[#FFF6E5] border border-[#E8A33B]/40 text-xs text-[#9A5B00] font-medium flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 shrink-0" />
            <span>DEMO ENVIRONMENT | SIMULATED DATA — RBAC Protected</span>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded bg-[#D9534F]/10 border border-[#D9534F]/30 text-xs text-[#D9534F] flex items-center gap-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-[#172B3A] mb-1">Username</label>
              <div className="relative">
                <UserIcon className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="enterprise-input pl-9"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#172B3A] mb-1">Password</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="enterprise-input pl-9"
                  required
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 rounded-md bg-[#0875C9] hover:bg-[#0662aa] text-white text-sm font-semibold transition-colors disabled:opacity-60"
            >
              {submitting ? 'Signing in...' : 'Sign In to AquaOpt Console'}
            </button>
          </form>

          <div className="mt-5 pt-4 border-t border-slate-200">
            <div className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2">
              Demo Accounts (Quick Fill)
            </div>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => {
                  setUsername('admin');
                  setPassword('AquaOpt@2026');
                }}
                className="text-left p-2 rounded border border-slate-200 hover:border-[#0875C9] text-xs bg-slate-50"
              >
                <div className="font-semibold text-[#172B3A]">Admin Role</div>
                <div className="text-[11px] text-slate-500">admin / AquaOpt@2026</div>
              </button>
              <button
                type="button"
                onClick={() => {
                  setUsername('operator');
                  setPassword('Operator@2026');
                }}
                className="text-left p-2 rounded border border-slate-200 hover:border-[#00B8A9] text-xs bg-slate-50"
              >
                <div className="font-semibold text-[#172B3A]">Operator Role</div>
                <div className="text-[11px] text-slate-500">operator / Operator@2026</div>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
