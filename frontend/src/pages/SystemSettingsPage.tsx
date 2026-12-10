import React, { useEffect, useState } from 'react';
import { Cpu, Save, Server, Shield } from 'lucide-react';
import { apiRequest } from '../services/api';
import { useAuth } from '../hooks/useAuth';
import { StatusBadge } from '../components/StatusBadge';

interface SettingsResponse {
  settings: Array<{
    setting_key: string;
    setting_value: string;
    unit: string | null;
    category: string;
    description: string;
    updated_by: string;
  }>;
  sap_btp: {
    status_label: string;
    mode: string;
    planned_endpoint: string;
    supported_services: Array<{ service: string; purpose: string; state: string }>;
  };
  esp32: {
    hardware_status: string;
    ingest_endpoint: string;
    required_header: string;
    supported_probes: string[];
  };
  activity_logs: Array<{
    id: number;
    username: string;
    action: string;
    module: string;
    details: string;
    severity: string;
    created_at: string;
  }>;
}

export const SystemSettingsPage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<SettingsResponse | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const loadSettings = async () => {
    const res = await apiRequest<SettingsResponse>('/settings');
    setData(res);
    const map: Record<string, string> = {};
    res.settings.forEach((s) => {
      map[s.setting_key] = s.setting_value;
    });
    setValues(map);
  };

  useEffect(() => {
    loadSettings();
  }, []);

  const handleSave = async () => {
    setMsg(null);
    setErr(null);
    try {
      const payload = {
        settings: Object.entries(values).map(([setting_key, setting_value]) => ({
          setting_key,
          setting_value,
        })),
      };
      await apiRequest('/settings', { method: 'PUT', body: JSON.stringify(payload) });
      setMsg('System settings persisted to MySQL database.');
      await loadSettings();
    } catch (error) {
      setErr(error instanceof Error ? error.message : 'Failed to update settings');
    }
  };

  if (!data) return <div className="enterprise-card p-6 h-64 animate-pulse bg-slate-100" />;

  const isAdmin = user?.role === 'admin';

  return (
    <div className="space-y-6">
      {msg && (
        <div className="p-3 rounded bg-[#159B72]/10 border border-[#159B72]/30 text-xs font-medium text-[#159B72]">
          {msg}
        </div>
      )}
      {err && (
        <div className="p-3 rounded bg-[#D9534F]/10 border border-[#D9534F]/30 text-xs font-medium text-[#D9534F]">
          {err}
        </div>
      )}

      {/* SAP BTP + ESP32 Readiness Panels */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="enterprise-card p-5 space-y-3">
          <div className="flex items-center justify-between border-b border-slate-200 pb-2.5">
            <div className="flex items-center gap-2">
              <Server className="w-4 h-4 text-[#0875C9]" />
              <h3 className="text-sm font-semibold text-[#172B3A]">SAP BTP Integration Readiness</h3>
            </div>
            <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-[#FFF6E5] text-[#9A5B00] border border-[#E8A33B]/40">
              {data.sap_btp.status_label}
            </span>
          </div>
          <div className="space-y-2 text-xs">
            {data.sap_btp.supported_services.map((srv) => (
              <div key={srv.service} className="p-2.5 rounded bg-slate-50 border border-slate-200 flex justify-between gap-2">
                <div>
                  <div className="font-semibold text-[#172B3A]">{srv.service}</div>
                  <div className="text-slate-500">{srv.purpose}</div>
                </div>
                <span className="text-[11px] font-semibold text-[#0875C9] whitespace-nowrap">{srv.state}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="enterprise-card p-5 space-y-3">
          <div className="flex items-center justify-between border-b border-slate-200 pb-2.5">
            <div className="flex items-center gap-2">
              <Cpu className="w-4 h-4 text-[#00B8A9]" />
              <h3 className="text-sm font-semibold text-[#172B3A]">ESP32 Hardware Ingestion Architecture</h3>
            </div>
            <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-slate-100 text-slate-700 border border-slate-300">
              Simulated Mode Active
            </span>
          </div>
          <div className="text-xs space-y-2 text-slate-600">
            <div><span className="font-semibold text-[#172B3A]">Status:</span> {data.esp32.hardware_status}</div>
            <div><span className="font-semibold text-[#172B3A]">Endpoint:</span> <code className="text-[#0875C9]">POST {data.esp32.ingest_endpoint}</code></div>
            <div><span className="font-semibold text-[#172B3A]">Auth Header:</span> {data.esp32.required_header}</div>
            <div><span className="font-semibold text-[#172B3A]">Supported Probes:</span> {data.esp32.supported_probes.join(', ')}</div>
          </div>
        </div>
      </div>

      {/* System Settings Table */}
      <div className="enterprise-card p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3">
          <div className="flex items-center gap-2">
            <Shield className="w-4 h-4 text-[#0875C9]" />
            <div>
              <h3 className="text-sm font-semibold text-[#172B3A]">Plant Configuration & Tariffs</h3>
              <p className="text-xs text-slate-500">
                {isAdmin ? 'Admin RBAC active — changes persist to MySQL' : 'Operator view (Admin role required to edit global parameters)'}
              </p>
            </div>
          </div>
          {isAdmin && (
            <button
              onClick={handleSave}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md bg-[#0875C9] hover:bg-[#0662aa] text-white text-xs font-semibold"
            >
              <Save className="w-3.5 h-3.5" />
              Save Settings
            </button>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2">Parameter Key</th>
                <th className="px-4 py-2">Category</th>
                <th className="px-4 py-2">Value</th>
                <th className="px-4 py-2">Unit</th>
                <th className="px-4 py-2">Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.settings.map((s) => (
                <tr key={s.setting_key}>
                  <td className="px-4 py-2 font-mono font-semibold text-[#0B1F35]">{s.setting_key}</td>
                  <td className="px-4 py-2 uppercase text-[11px] text-slate-500">{s.category}</td>
                  <td className="px-4 py-2 w-40">
                    <input
                      type="text"
                      disabled={!isAdmin}
                      value={values[s.setting_key] ?? s.setting_value}
                      onChange={(e) => setValues({ ...values, [s.setting_key]: e.target.value })}
                      className="enterprise-input py-1 disabled:bg-slate-100"
                    />
                  </td>
                  <td className="px-4 py-2 text-slate-500">{s.unit || '-'}</td>
                  <td className="px-4 py-2 text-slate-600">{s.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Audit Activity Log */}
      <div className="enterprise-card overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-200 font-semibold text-sm text-[#172B3A]">
          Operational Audit & Activity Log
        </div>
        <div className="overflow-x-auto max-h-80">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2">Timestamp</th>
                <th className="px-4 py-2">User</th>
                <th className="px-4 py-2">Module</th>
                <th className="px-4 py-2">Action</th>
                <th className="px-4 py-2">Severity</th>
                <th className="px-4 py-2">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.activity_logs.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2 whitespace-nowrap">{new Date(l.created_at).toLocaleString()}</td>
                  <td className="px-4 py-2 font-semibold">{l.username}</td>
                  <td className="px-4 py-2">{l.module}</td>
                  <td className="px-4 py-2 font-mono text-[11px]">{l.action}</td>
                  <td className="px-4 py-2"><StatusBadge status={l.severity} /></td>
                  <td className="px-4 py-2 text-slate-600">{l.details}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
