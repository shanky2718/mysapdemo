import React, { useEffect, useState } from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Cpu, FlaskConical, PlusCircle, Save } from 'lucide-react';
import { apiRequest } from '../services/api';
import { WaterQualityReading } from '../types';
import { StatusBadge } from '../components/StatusBadge';

interface WaterQualityResponse {
  limits: Record<string, number>;
  readings: WaterQualityReading[];
  current_sump: WaterQualityReading | null;
  esp32_comparison: {
    tap_water: WaterQualityReading | null;
    salted_water: WaterQualityReading | null;
  };
  esp32_architecture: {
    hardware_status: string;
    ingest_endpoint: string;
    experimental_setup: string;
    supported_probes: string[];
  };
}

export const WaterQualityPage: React.FC = () => {
  const [data, setData] = useState<WaterQualityResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const [entry, setEntry] = useState({
    source_stream: 'esp32_tap',
    ph: 7.2,
    tds_ppm: 220,
    ec_us_cm: 350,
    temperature_c: 25.5,
    data_source: 'manual',
    device_id: 'ESP32-BENCH-01',
    notes: 'Manual benchtop probe reading',
  });

  const [limitsForm, setLimitsForm] = useState({
    ph_min: 6.5,
    ph_max: 8.5,
    tds_warning_ppm: 1100,
    tds_critical_ppm: 1500,
    ec_warning_us_cm: 1800,
    ec_critical_us_cm: 2400,
    temp_warning_c: 34,
    temp_critical_c: 38,
  });

  const loadData = async () => {
    setLoading(true);
    try {
      const res = await apiRequest<WaterQualityResponse>('/water-quality/readings');
      setData(res);
      setLimitsForm({
        ph_min: res.limits.ph_min ?? 6.5,
        ph_max: res.limits.ph_max ?? 8.5,
        tds_warning_ppm: res.limits.tds_warning_ppm ?? 1100,
        tds_critical_ppm: res.limits.tds_critical_ppm ?? 1500,
        ec_warning_us_cm: res.limits.ec_warning_us_cm ?? 1800,
        ec_critical_us_cm: res.limits.ec_critical_us_cm ?? 2400,
        temp_warning_c: res.limits.temp_warning_c ?? 34,
        temp_critical_c: res.limits.temp_critical_c ?? 38,
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const submitReading = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setErr(null);
    try {
      await apiRequest('/water-quality/readings', {
        method: 'POST',
        body: JSON.stringify(entry),
      });
      setMsg(`Recorded ${entry.data_source} reading for ${entry.source_stream}.`);
      await loadData();
    } catch (error) {
      setErr(error instanceof Error ? error.message : 'Failed to log reading');
    }
  };

  const saveLimits = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setErr(null);
    try {
      await apiRequest('/water-quality/limits', {
        method: 'PUT',
        body: JSON.stringify(limitsForm),
      });
      setMsg('Configurable water-quality thresholds updated.');
      await loadData();
    } catch (error) {
      setErr(error instanceof Error ? error.message : 'Failed to save limits');
    }
  };

  if (loading && !data) {
    return <div className="enterprise-card p-6 h-64 animate-pulse bg-slate-100" />;
  }

  const sump = data?.current_sump;
  const tap = data?.esp32_comparison.tap_water;
  const salted = data?.esp32_comparison.salted_water;

  const chartSeries = (data?.readings || [])
    .slice(0, 16)
    .reverse()
    .map((r) => ({
      time: new Date(r.timestamp).toLocaleDateString(),
      tds_ppm: r.tds_ppm,
      ec_us_cm: r.ec_us_cm,
      ph: r.ph,
    }));

  return (
    <div className="space-y-6">
      {msg && (
        <div className="p-3 rounded-md bg-[#159B72]/10 border border-[#159B72]/30 text-xs font-medium text-[#159B72]">
          {msg}
        </div>
      )}
      {err && (
        <div className="p-3 rounded-md bg-[#D9534F]/10 border border-[#D9534F]/30 text-xs font-medium text-[#D9534F]">
          {err}
        </div>
      )}

      {/* Current Sump Water Quality Parameters */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            label: 'Cooling Sump pH',
            value: sump ? sump.ph.toFixed(2) : '7.35',
            limit: `Limits: ${limitsForm.ph_min} – ${limitsForm.ph_max}`,
            status: sump?.status || 'within_limits',
          },
          {
            label: 'Total Dissolved Solids (TDS)',
            value: sump ? `${sump.tds_ppm.toLocaleString()} ppm` : '860 ppm',
            limit: `Warn: ${limitsForm.tds_warning_ppm} | Crit: ${limitsForm.tds_critical_ppm} ppm`,
            status: sump?.status || 'within_limits',
          },
          {
            label: 'Electrical Conductivity (EC)',
            value: sump ? `${sump.ec_us_cm.toLocaleString()} µS/cm` : '1,320 µS/cm',
            limit: `Warn: ${limitsForm.ec_warning_us_cm} | Crit: ${limitsForm.ec_critical_us_cm}`,
            status: sump?.status || 'within_limits',
          },
          {
            label: 'Loop Temperature',
            value: sump ? `${sump.temperature_c.toFixed(1)} °C` : '28.6 °C',
            limit: `Warn: ${limitsForm.temp_warning_c}°C | Crit: ${limitsForm.temp_critical_c}°C`,
            status: sump?.status || 'within_limits',
          },
        ].map((card) => (
          <div key={card.label} className="enterprise-card p-4 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500">{card.label}</span>
              <StatusBadge status={card.status} />
            </div>
            <div className="text-xl font-bold text-[#172B3A] tabular-nums">{card.value}</div>
            <div className="text-[11px] text-slate-500">{card.limit}</div>
          </div>
        ))}
      </div>

      {/* ESP32 Tap Water vs Salted Water Comparison + Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="enterprise-card p-5 lg:col-span-5 space-y-4">
          <div className="flex items-center justify-between border-b border-slate-200 pb-3">
            <div className="flex items-center gap-2">
              <Cpu className="w-4 h-4 text-[#0875C9]" />
              <div>
                <h3 className="text-sm font-semibold text-[#172B3A]">
                  ESP32 Benchtop Setup: TAP WATER vs SALTED WATER
                </h3>
                <p className="text-[11px] text-slate-500">
                  {data?.esp32_architecture.hardware_status}
                </p>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            {/* Tap Water Card */}
            <div className="p-3.5 rounded-lg border border-[#0875C9]/30 bg-[#EBF5FF]/50 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-[#0B1F35]">TAP WATER</span>
                <StatusBadge status={tap?.status || 'within_limits'} />
              </div>
              <div className="space-y-1 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-600">pH:</span>
                  <span className="font-semibold tabular-nums">{tap?.ph ?? '7.18'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-600">TDS:</span>
                  <span className="font-semibold tabular-nums">{tap?.tds_ppm ?? 215} ppm</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-600">EC:</span>
                  <span className="font-semibold tabular-nums">{tap?.ec_us_cm ?? 342} µS/cm</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-600">Temp:</span>
                  <span className="font-semibold tabular-nums">{tap?.temperature_c ?? 25.2} °C</span>
                </div>
              </div>
              <div className="pt-1 border-t border-slate-200/70">
                <StatusBadge status={tap?.data_source || 'simulated'} />
              </div>
            </div>

            {/* Salted Water Card */}
            <div className="p-3.5 rounded-lg border border-[#D9534F]/30 bg-[#D9534F]/5 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-[#0B1F35]">SALTED WATER</span>
                <StatusBadge status={salted?.status || 'critical'} />
              </div>
              <div className="space-y-1 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-600">pH:</span>
                  <span className="font-semibold tabular-nums">{salted?.ph ?? '7.62'}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-600">TDS:</span>
                  <span className="font-semibold tabular-nums text-[#D9534F]">
                    {salted?.tds_ppm ?? 1640} ppm
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-600">EC:</span>
                  <span className="font-semibold tabular-nums">{salted?.ec_us_cm ?? 2580} µS/cm</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-600">Temp:</span>
                  <span className="font-semibold tabular-nums">{salted?.temperature_c ?? 25.6} °C</span>
                </div>
              </div>
              <div className="pt-1 border-t border-slate-200/70">
                <StatusBadge status={salted?.data_source || 'simulated'} />
              </div>
            </div>
          </div>

          <div className="p-3 rounded bg-slate-50 border border-slate-200 text-[11px] text-slate-600 space-y-1">
            <div className="font-semibold text-[#172B3A]">ESP32 Hardware Ingestion Endpoint</div>
            <div className="font-mono text-[#0875C9]">POST {data?.esp32_architecture.ingest_endpoint}</div>
            <div>Probes: {data?.esp32_architecture.supported_probes.join(' • ')}</div>
          </div>
        </div>

        <div className="enterprise-card p-5 lg:col-span-7">
          <h3 className="text-sm font-semibold text-[#172B3A]">Water Quality Trend Chart</h3>
          <p className="text-xs text-slate-500 mb-3">
            Historical TDS (ppm) and Electrical Conductivity (µS/cm) across simulated & manual logs
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartSeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="time" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="monotone" dataKey="tds_ppm" name="TDS (ppm)" stroke="#0875C9" strokeWidth={2} />
                <Line type="monotone" dataKey="ec_us_cm" name="EC (µS/cm)" stroke="#00B8A9" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Manual Sensor Entry + Configurable Quality Limits */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <form onSubmit={submitReading} className="enterprise-card p-5 space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-200 pb-2.5">
            <PlusCircle className="w-4 h-4 text-[#00B8A9]" />
            <h3 className="text-sm font-semibold text-[#172B3A]">
              Log Manual / Simulated Sensor Reading
            </h3>
          </div>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block font-medium text-slate-700 mb-1">Stream</label>
              <select
                value={entry.source_stream}
                onChange={(e) => setEntry({ ...entry, source_stream: e.target.value })}
                className="enterprise-input"
              >
                <option value="esp32_tap">ESP32 Tap Water</option>
                <option value="esp32_salted">ESP32 Salted Water</option>
                <option value="tower_sump">Cooling Tower Sump</option>
                <option value="treated_wastewater">Treated Wastewater Feed</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Reading Origin</label>
              <select
                value={entry.data_source}
                onChange={(e) => setEntry({ ...entry, data_source: e.target.value })}
                className="enterprise-input"
              >
                <option value="manual">Manual Bench Entry</option>
                <option value="simulated">Simulated Reading</option>
              </select>
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">pH</label>
              <input
                type="number"
                step="0.01"
                value={entry.ph}
                onChange={(e) => setEntry({ ...entry, ph: Number(e.target.value) })}
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">TDS (ppm)</label>
              <input
                type="number"
                step="1"
                value={entry.tds_ppm}
                onChange={(e) => setEntry({ ...entry, tds_ppm: Number(e.target.value) })}
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">EC (µS/cm)</label>
              <input
                type="number"
                step="1"
                value={entry.ec_us_cm}
                onChange={(e) => setEntry({ ...entry, ec_us_cm: Number(e.target.value) })}
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">Temperature (°C)</label>
              <input
                type="number"
                step="0.1"
                value={entry.temperature_c}
                onChange={(e) => setEntry({ ...entry, temperature_c: Number(e.target.value) })}
                className="enterprise-input"
              />
            </div>
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-md bg-[#00B8A9] hover:bg-[#009c8f] text-white text-xs font-semibold"
          >
            Submit Water Quality Reading
          </button>
        </form>

        <form onSubmit={saveLimits} className="enterprise-card p-5 space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-200 pb-2.5">
            <FlaskConical className="w-4 h-4 text-[#0875C9]" />
            <h3 className="text-sm font-semibold text-[#172B3A]">Configurable Water Quality Limits</h3>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            {[
              ['pH Min', 'ph_min', 0.1],
              ['pH Max', 'ph_max', 0.1],
              ['TDS Warn (ppm)', 'tds_warning_ppm', 50],
              ['TDS Crit (ppm)', 'tds_critical_ppm', 50],
              ['EC Warn (µS)', 'ec_warning_us_cm', 50],
              ['EC Crit (µS)', 'ec_critical_us_cm', 50],
              ['Temp Warn (°C)', 'temp_warning_c', 0.5],
              ['Temp Crit (°C)', 'temp_critical_c', 0.5],
            ].map(([lbl, key, step]) => (
              <div key={String(key)}>
                <label className="block font-medium text-slate-700 mb-1">{lbl}</label>
                <input
                  type="number"
                  step={Number(step)}
                  value={limitsForm[key as keyof typeof limitsForm]}
                  onChange={(e) =>
                    setLimitsForm({ ...limitsForm, [key]: Number(e.target.value) })
                  }
                  className="enterprise-input"
                />
              </div>
            ))}
          </div>
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md bg-[#0875C9] hover:bg-[#0662aa] text-white text-xs font-semibold"
          >
            <Save className="w-3.5 h-3.5" />
            Save Thresholds
          </button>
        </form>
      </div>

      {/* Readings Audit Table */}
      <div className="enterprise-card overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-[#172B3A]">Water Quality Measurement Ledger</h3>
          <span className="text-xs text-slate-500">Origin clearly separated: Simulated vs Manual vs Hardware</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5">Timestamp</th>
                <th className="px-4 py-2.5">Stream</th>
                <th className="px-4 py-2.5">pH</th>
                <th className="px-4 py-2.5">TDS (ppm)</th>
                <th className="px-4 py-2.5">EC (µS/cm)</th>
                <th className="px-4 py-2.5">Temp (°C)</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Data Source</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data?.readings.slice(0, 15).map((r) => (
                <tr key={r.id} className="hover:bg-slate-50">
                  <td className="px-4 py-2 whitespace-nowrap">{new Date(r.timestamp).toLocaleString()}</td>
                  <td className="px-4 py-2 font-medium">{r.source_stream}</td>
                  <td className="px-4 py-2 tabular-nums">{r.ph.toFixed(2)}</td>
                  <td className="px-4 py-2 tabular-nums">{r.tds_ppm.toLocaleString()}</td>
                  <td className="px-4 py-2 tabular-nums">{r.ec_us_cm.toLocaleString()}</td>
                  <td className="px-4 py-2 tabular-nums">{r.temperature_c.toFixed(1)}</td>
                  <td className="px-4 py-2">
                    <StatusBadge status={r.status} />
                  </td>
                  <td className="px-4 py-2">
                    <StatusBadge status={r.data_source} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
