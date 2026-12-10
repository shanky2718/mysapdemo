import React, { useEffect, useState } from 'react';
import { AlertTriangle, Play, Sliders } from 'lucide-react';
import { apiRequest } from '../services/api';
import { SimulationResult } from '../types';
import { CoolingTowerSchematic } from '../components/CoolingTowerSchematic';
import { MetricTooltip } from '../components/MetricTooltip';

export const SimulationPage: React.FC = () => {
  const [form, setForm] = useState({
    cooling_load_pct: 78,
    ambient_temp_c: 30,
    freshwater_input_l: 52000,
    wastewater_input_l: 44000,
    evaporation_rate_pct: 1.4,
    blowdown_rate_pct: 0.35,
    wastewater_tds_ppm: 560,
    wastewater_ph: 7.3,
    operating_duration_hr: 24,
  });

  const [result, setResult] = useState<SimulationResult | null>(null);
  const [history, setHistory] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchHistory = async () => {
    try {
      const rows = await apiRequest<Array<Record<string, unknown>>>('/simulation/history');
      setHistory(rows);
    } catch {
      // non-fatal
    }
  };

  useEffect(() => {
    runSimulation();
    fetchHistory();
  }, []);

  const runSimulation = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<SimulationResult>('/simulation/run', {
        method: 'POST',
        body: JSON.stringify(form),
      });
      setResult(res);
      await fetchHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Simulation failed');
    } finally {
      setLoading(false);
    }
  };

  const updateField = (key: keyof typeof form, val: number) => {
    setForm((prev) => ({ ...prev, [key]: val }));
  };

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Parameter Controls */}
        <form onSubmit={runSimulation} className="enterprise-card p-5 xl:col-span-4 space-y-4">
          <div className="flex items-center justify-between border-b border-slate-200 pb-3">
            <div className="flex items-center gap-2">
              <Sliders className="w-4 h-4 text-[#0875C9]" />
              <h2 className="text-sm font-semibold text-[#172B3A]">Simulation Parameters</h2>
            </div>
            <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-600 font-medium">
              Python Mass-Balance
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block font-medium text-slate-700 mb-1">
                Cooling Load (%)
              </label>
              <input
                type="number"
                step="1"
                min={10}
                max={100}
                value={form.cooling_load_pct}
                onChange={(e) => updateField('cooling_load_pct', Number(e.target.value))}
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">
                Ambient Temp (°C)
              </label>
              <input
                type="number"
                step="0.5"
                min={5}
                max={50}
                value={form.ambient_temp_c}
                onChange={(e) => updateField('ambient_temp_c', Number(e.target.value))}
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">
                Freshwater Input (L)
              </label>
              <input
                type="number"
                step="500"
                min={0}
                value={form.freshwater_input_l}
                onChange={(e) => updateField('freshwater_input_l', Number(e.target.value))}
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">
                Wastewater Input (L)
              </label>
              <input
                type="number"
                step="500"
                min={0}
                value={form.wastewater_input_l}
                onChange={(e) => updateField('wastewater_input_l', Number(e.target.value))}
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">
                Evaporation Rate (%)
                <MetricTooltip text="Fraction of circulating cooling water lost as latent evaporation." />
              </label>
              <input
                type="number"
                step="0.05"
                min={0.2}
                max={5}
                value={form.evaporation_rate_pct}
                onChange={(e) => updateField('evaporation_rate_pct', Number(e.target.value))}
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">
                Blowdown Rate (%)
                <MetricTooltip text="Fraction of circulating cooling water purged to prevent scaling." />
              </label>
              <input
                type="number"
                step="0.05"
                min={0.05}
                max={3}
                value={form.blowdown_rate_pct}
                onChange={(e) => updateField('blowdown_rate_pct', Number(e.target.value))}
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">
                Wastewater TDS (ppm)
              </label>
              <input
                type="number"
                step="10"
                min={50}
                max={5000}
                value={form.wastewater_tds_ppm}
                onChange={(e) => updateField('wastewater_tds_ppm', Number(e.target.value))}
                className="enterprise-input"
              />
            </div>
            <div>
              <label className="block font-medium text-slate-700 mb-1">
                Wastewater pH
              </label>
              <input
                type="number"
                step="0.1"
                min={2}
                max={12}
                value={form.wastewater_ph}
                onChange={(e) => updateField('wastewater_ph', Number(e.target.value))}
                className="enterprise-input"
              />
            </div>
            <div className="col-span-2">
              <label className="block font-medium text-slate-700 mb-1">
                Operating Duration (Hours)
              </label>
              <input
                type="number"
                step="1"
                min={1}
                max={168}
                value={form.operating_duration_hr}
                onChange={(e) => updateField('operating_duration_hr', Number(e.target.value))}
                className="enterprise-input"
              />
            </div>
          </div>

          {error && (
            <div className="p-2.5 rounded bg-[#D9534F]/10 border border-[#D9534F]/30 text-xs text-[#D9534F]">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-md bg-[#0875C9] hover:bg-[#0662aa] text-white text-xs font-semibold flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
          >
            <Play className="w-3.5 h-3.5" />
            {loading ? 'Calculating Mass Balance...' : 'RUN SIMULATION'}
          </button>
        </form>

        {/* Schematic + Outputs */}
        <div className="xl:col-span-8 space-y-5">
          <CoolingTowerSchematic data={result} />

          {result && (
            <div className="enterprise-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-sm font-semibold text-[#172B3A]">
                    Calculated Mass-Balance Results ({result.run_code})
                  </h3>
                  <p className="text-xs text-slate-500">
                    Computed on FastAPI backend | Residual error: {result.mass_balance_residual_l} L
                  </p>
                </div>
                <span className="px-2.5 py-1 rounded text-xs font-semibold bg-[#FFF6E5] text-[#9A5B00] border border-[#E8A33B]/40">
                  {result.data_label}
                </span>
              </div>

              <div className="p-3 rounded-md bg-slate-50 border border-slate-200 font-mono text-xs text-[#0B1F35]">
                {result.mass_balance_equation}
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
                {[
                  ['Total Water Input', `${result.total_water_input_l.toLocaleString()} L`],
                  ['Evaporation Loss', `${result.evaporation_loss_l.toLocaleString()} L`],
                  ['Blowdown Loss', `${result.blowdown_volume_l.toLocaleString()} L`],
                  ['Remaining Sump', `${result.remaining_water_l.toLocaleString()} L`],
                  ['Freshwater Req.', `${result.freshwater_requirement_l.toLocaleString()} L`],
                  ['Reuse Contribution', `${result.reuse_contribution_l.toLocaleString()} L (${result.reuse_share_pct}%)`],
                ].map(([label, val]) => (
                  <div key={label} className="p-3 rounded-md border border-slate-200 bg-white">
                    <div className="text-[11px] text-slate-500">{label}</div>
                    <div className="text-sm font-bold text-[#172B3A] mt-1 tabular-nums">{val}</div>
                  </div>
                ))}
              </div>

              {result.warnings.length > 0 && (
                <div className="p-3 rounded-md bg-[#FFF6E5] border border-[#E8A33B]/50 space-y-1">
                  {result.warnings.map((w, i) => (
                    <div key={i} className="flex items-start gap-2 text-xs text-[#9A5B00]">
                      <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                      <span>{w}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Simulation Run History */}
      <div className="enterprise-card overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-[#172B3A]">Persisted Simulation Runs</h3>
          <span className="text-xs text-slate-500">Stored in MySQL `simulation_runs`</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5">Run Code</th>
                <th className="px-4 py-2.5">Load / Temp</th>
                <th className="px-4 py-2.5">Total Input (L)</th>
                <th className="px-4 py-2.5">Evaporation (L)</th>
                <th className="px-4 py-2.5">Blowdown (L)</th>
                <th className="px-4 py-2.5">Reuse (L)</th>
                <th className="px-4 py-2.5">CoC</th>
                <th className="px-4 py-2.5">Sump TDS</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {history.map((h) => (
                <tr key={String(h.run_code)} className="hover:bg-slate-50">
                  <td className="px-4 py-2 font-semibold text-[#0875C9]">{String(h.run_code)}</td>
                  <td className="px-4 py-2">{String(h.cooling_load_pct)}% / {String(h.ambient_temp_c)}°C</td>
                  <td className="px-4 py-2 tabular-nums">{Number(h.total_water_input_l).toLocaleString()}</td>
                  <td className="px-4 py-2 tabular-nums">{Number(h.evaporation_loss_l).toLocaleString()}</td>
                  <td className="px-4 py-2 tabular-nums">{Number(h.blowdown_volume_l).toLocaleString()}</td>
                  <td className="px-4 py-2 tabular-nums text-[#007A70]">{Number(h.reuse_contribution_l).toLocaleString()}</td>
                  <td className="px-4 py-2 tabular-nums">{String(h.cycles_of_concentration)}x</td>
                  <td className="px-4 py-2 tabular-nums">{Number(h.sump_tds_ppm).toLocaleString()} ppm</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
