import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  Activity,
  CheckCircle2,
  Cpu,
  Database,
  Droplet,
  Flame,
  IndianRupee,
  Play,
  Recycle,
  RefreshCw,
  Server,
  Waves,
} from 'lucide-react';
import { apiRequest } from '../services/api';
import { DashboardResponse } from '../types';
import { MetricTooltip } from '../components/MetricTooltip';

interface ExecutiveOverviewPageProps {
  refreshSignal: number;
  onAnalysisCompleted: () => void;
}

export const ExecutiveOverviewPage: React.FC<ExecutiveOverviewPageProps> = ({
  refreshSignal,
  onAnalysisCompleted,
}) => {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<DashboardResponse>('/dashboard');
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, [refreshSignal]);

  const handleRunAnalysis = async () => {
    setRunning(true);
    setMessage(null);
    setError(null);
    try {
      const res = await apiRequest<{ message: string; recommendation_code: string }>(
        '/dashboard/run-analysis',
        { method: 'POST' }
      );
      setMessage(`${res.message} — Recommendation ${res.recommendation_code} queued for Operator Approval.`);
      await loadDashboard();
      onAnalysisCompleted();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to run analysis');
    } finally {
      setRunning(false);
    }
  };

  if (loading && !data) {
    return (
      <div className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-3 xl:grid-cols-6 gap-4">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div key={idx} className="enterprise-card p-4 h-28 animate-pulse bg-slate-100" />
          ))}
        </div>
        <div className="enterprise-card p-6 h-80 animate-pulse bg-slate-100" />
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="enterprise-card p-6 border-[#D9534F]/40 bg-[#D9534F]/5 text-[#D9534F] text-sm">
        {error}
      </div>
    );
  }

  if (!data) return null;

  const { kpis, system_health } = data;

  const kpiCards = [
    {
      label: 'Daily Freshwater',
      value: `${kpis.daily_freshwater_l.toLocaleString()} L/d`,
      sub: 'Municipal makeup intake',
      icon: Droplet,
      accent: 'text-[#0875C9] bg-[#0875C9]/10',
      tooltip: 'Simulated daily municipal freshwater draw required after treated wastewater reuse.',
    },
    {
      label: 'Recycled Water Usage',
      value: `${kpis.recycled_water_l.toLocaleString()} L/d`,
      sub: `${kpis.reuse_share_pct}% reuse share`,
      icon: Recycle,
      accent: 'text-[#00B8A9] bg-[#00B8A9]/10',
      tooltip: 'Simulated tertiary treated wastewater substituted into cooling tower makeup.',
    },
    {
      label: 'Cooling Tower Load',
      value: `${kpis.cooling_tower_load_pct}%`,
      sub: 'CT-01 thermal demand',
      icon: Activity,
      accent: 'text-[#159B72] bg-[#159B72]/10',
      tooltip: 'Current simulated heat rejection percentage relative to 10 MW nominal capacity.',
    },
    {
      label: 'Evaporation Loss',
      value: `${kpis.evaporation_loss_l.toLocaleString()} L/d`,
      sub: 'Latent heat rejection',
      icon: Flame,
      accent: 'text-[#E8A33B] bg-[#E8A33B]/15',
      tooltip: 'Pure water vapour lost to atmosphere during evaporative cooling.',
    },
    {
      label: 'Blowdown Volume',
      value: `${kpis.blowdown_volume_l.toLocaleString()} L/d`,
      sub: 'Mineral purge stream',
      icon: Waves,
      accent: 'text-[#172B3A] bg-slate-200',
      tooltip: 'Intentional sump purge to keep dissolved solids (TDS) below scaling thresholds.',
    },
    {
      label: 'Estimated Operating Cost',
      value: `₹${kpis.estimated_operating_cost_inr.toLocaleString()}`,
      sub: 'Per day (water + power)',
      icon: IndianRupee,
      accent: 'text-[#0875C9] bg-[#0875C9]/10',
      tooltip: 'Combined freshwater tariff, wastewater polishing, and cooling fan/pump power cost.',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Action & Timestamp Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-[#172B3A]">
            Plant Water Stewardship & Cooling Telemetry Overview
          </h2>
          <p className="text-xs text-slate-500">
            Simulated reading timestamp: {new Date(kpis.last_updated).toLocaleString()} | Source: Simulated Plant Model
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={loadDashboard}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-md border border-slate-300 bg-white text-xs font-semibold text-[#172B3A] hover:bg-slate-50"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
          <button
            onClick={handleRunAnalysis}
            disabled={running}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-[#0875C9] hover:bg-[#0662aa] text-white text-xs font-semibold shadow-sm transition-colors disabled:opacity-60"
          >
            <Play className="w-3.5 h-3.5" />
            {running ? 'Running Analysis...' : 'RUN NEW ANALYSIS'}
          </button>
        </div>
      </div>

      {message && (
        <div className="p-3 rounded-md bg-[#159B72]/10 border border-[#159B72]/30 text-xs font-medium text-[#159B72]">
          {message}
        </div>
      )}

      {/* 6 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        {kpiCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="enterprise-card p-4 flex flex-col justify-between">
              <div className="flex items-start justify-between gap-2">
                <span className="text-xs font-medium text-slate-500 flex items-center">
                  {card.label}
                  <MetricTooltip text={card.tooltip} />
                </span>
                <span className={`p-1.5 rounded-md ${card.accent}`}>
                  <Icon className="w-4 h-4" />
                </span>
              </div>
              <div className="mt-3">
                <div className="text-lg font-bold text-[#172B3A] tabular-nums">{card.value}</div>
                <div className="text-[11px] text-slate-500 mt-0.5">{card.sub}</div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Charts Row 1: A (Water Consumption) & B (Freshwater vs Recycled) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="enterprise-card p-5">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-[#172B3A]">A. Water Consumption Over Time</h3>
              <p className="text-xs text-slate-500">Total intake, evaporation loss & blowdown (L/day, simulated)</p>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.water_consumption_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Area type="monotone" dataKey="total_l" name="Total Intake (L)" stroke="#0875C9" fill="#0875C9" fillOpacity={0.14} />
                <Area type="monotone" dataKey="evaporation_l" name="Evaporation (L)" stroke="#E8A33B" fill="#E8A33B" fillOpacity={0.12} />
                <Area type="monotone" dataKey="blowdown_l" name="Blowdown (L)" stroke="#172B3A" fill="#172B3A" fillOpacity={0.08} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="enterprise-card p-5">
          <div className="mb-3">
            <h3 className="text-sm font-semibold text-[#172B3A]">B. Freshwater vs Recycled Water</h3>
            <p className="text-xs text-slate-500">Daily source mix (L/day, simulated)</p>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.freshwater_vs_recycled_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="freshwater_l" name="Freshwater (L)" stackId="a" fill="#0875C9" radius={[0, 0, 0, 0]} />
                <Bar dataKey="recycled_l" name="Recycled Wastewater (L)" stackId="a" fill="#00B8A9" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2: C (Cooling Load), D (Water Quality), E (Daily Cost) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="enterprise-card p-5">
          <h3 className="text-sm font-semibold text-[#172B3A]">C. Cooling Load & Ambient Temp</h3>
          <p className="text-xs text-slate-500 mb-3">Simulated tower demand (%) vs °C</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.cooling_load_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="load_pct" name="Load (%)" stroke="#0875C9" strokeWidth={2} dot={false} />
                <Line type="monotone" dataKey="ambient_temp_c" name="Ambient (°C)" stroke="#E8A33B" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="enterprise-card p-5">
          <h3 className="text-sm font-semibold text-[#172B3A]">D. Water Quality Trends (Sump TDS)</h3>
          <p className="text-xs text-slate-500 mb-3">Simulated dissolved solids (ppm)</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.water_quality_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="tds_ppm" name="Sump TDS (ppm)" stroke="#00B8A9" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="enterprise-card p-5">
          <h3 className="text-sm font-semibold text-[#172B3A]">E. Daily Operational Cost</h3>
          <p className="text-xs text-slate-500 mb-3">Simulated total daily expenditure (₹)</p>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.daily_cost_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="cost_inr" name="Cost (₹/day)" fill="#159B72" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom Row: Water Distribution Summary + System Health */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="enterprise-card p-5 lg:col-span-5">
          <h3 className="text-sm font-semibold text-[#172B3A]">Water Distribution Summary</h3>
          <p className="text-xs text-slate-500 mb-2">Daily mass-balance stream allocation (L/day)</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 items-center gap-3">
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.water_distribution}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={42}
                    outerRadius={70}
                    paddingAngle={3}
                  >
                    {data.water_distribution.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-2 text-xs">
              {data.water_distribution.map((item) => (
                <div key={item.name} className="flex items-center justify-between border-b border-slate-100 pb-1.5">
                  <span className="flex items-center gap-2 text-slate-600">
                    <span className="w-2.5 h-2.5 rounded-sm" style={{ backgroundColor: item.color }} />
                    {item.name}
                  </span>
                  <span className="font-semibold text-[#172B3A] tabular-nums">
                    {item.value.toLocaleString()} L
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="enterprise-card p-5 lg:col-span-7">
          <h3 className="text-sm font-semibold text-[#172B3A] mb-3">Platform & Integration System Health</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded-md bg-slate-50 border border-slate-200 flex items-start gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-[#159B72] shrink-0 mt-0.5" />
              <div>
                <div className="font-semibold text-[#172B3A]">Water Quality Status</div>
                <div className="text-slate-600">{system_health.water_quality_status}</div>
              </div>
            </div>
            <div className="p-3 rounded-md bg-slate-50 border border-slate-200 flex items-start gap-2.5">
              <Cpu className="w-4 h-4 text-[#0875C9] shrink-0 mt-0.5" />
              <div>
                <div className="font-semibold text-[#172B3A]">Optimisation Engine</div>
                <div className="text-slate-600">{system_health.optimisation_engine_status}</div>
              </div>
            </div>
            <div className="p-3 rounded-md bg-slate-50 border border-slate-200 flex items-start gap-2.5">
              <Database className="w-4 h-4 text-[#159B72] shrink-0 mt-0.5" />
              <div>
                <div className="font-semibold text-[#172B3A]">Database Connection</div>
                <div className="text-slate-600">
                  {system_health.database_status} ({system_health.database_details})
                </div>
              </div>
            </div>
            <div className="p-3 rounded-md bg-slate-50 border border-slate-200 flex items-start gap-2.5">
              <Activity className="w-4 h-4 text-[#00B8A9] shrink-0 mt-0.5" />
              <div>
                <div className="font-semibold text-[#172B3A]">ESP32 Sensor Connection</div>
                <div className="text-slate-600">{system_health.sensor_connection_status}</div>
              </div>
            </div>
            <div className="p-3 rounded-md bg-[#FFF6E5]/70 border border-[#E8A33B]/40 flex items-start gap-2.5 sm:col-span-2">
              <Server className="w-4 h-4 text-[#9A5B00] shrink-0 mt-0.5" />
              <div>
                <div className="font-semibold text-[#172B3A]">Enterprise Integration Status</div>
                <div className="text-[#9A5B00] font-medium">{system_health.sap_integration_status}</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
