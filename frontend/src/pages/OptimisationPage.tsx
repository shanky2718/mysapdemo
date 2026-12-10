import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Cpu, GitCompare, Play, ShieldAlert } from 'lucide-react';
import { apiRequest } from '../services/api';
import { BaselineComparison, OptimisationResult } from '../types';
import { StatusBadge } from '../components/StatusBadge';
import { MetricTooltip } from '../components/MetricTooltip';

interface OptimisationPageProps {
  onOptimisationCreated: () => void;
}

export const OptimisationPage: React.FC<OptimisationPageProps> = ({ onOptimisationCreated }) => {
  const [form, setForm] = useState({
    cooling_load_pct: 78,
    ambient_temp_c: 30,
    available_wastewater_l: 55000,
    wastewater_tds_ppm: 560,
    wastewater_ph: 7.25,
    freshwater_price_inr_per_l: 0.085,
    treatment_cost_inr_per_l: 0.032,
    electricity_cost_inr_per_kwh: 7.5,
    max_sump_tds_ppm: 1500,
  });

  const [result, setResult] = useState<OptimisationResult | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [scenarioKey, setScenarioKey] = useState<'normal' | 'hot_high_load' | 'poor_wastewater'>('normal');
  const [comparison, setComparison] = useState<(BaselineComparison & { scenario_label: string }) | null>(null);
  const [cmpLoading, setCmpLoading] = useState(false);

  const loadComparison = async (key: 'normal' | 'hot_high_load' | 'poor_wastewater') => {
    setCmpLoading(true);
    try {
      const res = await apiRequest<BaselineComparison & { scenario_label: string }>('/baselines/compare', {
        method: 'POST',
        body: JSON.stringify({ scenario_key: key }),
      });
      setComparison(res);
    } finally {
      setCmpLoading(false);
    }
  };

  useEffect(() => {
    loadComparison(scenarioKey);
  }, [scenarioKey]);

  const handleRunOptimisation = async (e: React.FormEvent) => {
    e.preventDefault();
    setRunning(true);
    setError(null);
    try {
      const res = await apiRequest<OptimisationResult>('/optimisation/run', {
        method: 'POST',
        body: JSON.stringify(form),
      });
      setResult(res);
      onOptimisationCreated();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Optimisation failed');
    } finally {
      setRunning(false);
    }
  };

  const chartData = comparison
    ? [
        {
          name: 'B1 Fixed Rule',
          freshwater_l: comparison.b1_fixed_rule.freshwater_l,
          recycled_l: comparison.b1_fixed_rule.recycled_water_l,
          cost_inr: comparison.b1_fixed_rule.total_cost_inr,
        },
        {
          name: 'B2 Rule-Based',
          freshwater_l: comparison.b2_rule_based.freshwater_l,
          recycled_l: comparison.b2_rule_based.recycled_water_l,
          cost_inr: comparison.b2_rule_based.total_cost_inr,
        },
        {
          name: 'B3 AquaOpt',
          freshwater_l: comparison.b3_aquaopt.freshwater_l,
          recycled_l: comparison.b3_aquaopt.recycled_water_l,
          cost_inr: comparison.b3_aquaopt.total_cost_inr,
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      {/* Constrained Optimiser Section */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        <form onSubmit={handleRunOptimisation} className="enterprise-card p-5 xl:col-span-5 space-y-4">
          <div className="flex items-center justify-between border-b border-slate-200 pb-3">
            <div className="flex items-center gap-2">
              <Cpu className="w-4 h-4 text-[#0875C9]" />
              <h2 className="text-sm font-semibold text-[#172B3A]">
                Constrained Cost Optimiser Inputs
              </h2>
            </div>
            <span className="text-[11px] px-2 py-0.5 rounded bg-[#0875C9]/10 text-[#0875C9] font-semibold">
              SciPy HiGHS LP
            </span>
          </div>

          <div className="grid grid-cols-2 gap-3 text-xs">
            {[
              ['Cooling Load (%)', 'cooling_load_pct', 1],
              ['Ambient Temp (°C)', 'ambient_temp_c', 0.5],
              ['Available Wastewater (L/d)', 'available_wastewater_l', 1000],
              ['Wastewater TDS (ppm)', 'wastewater_tds_ppm', 10],
              ['Wastewater pH', 'wastewater_ph', 0.05],
              ['Freshwater Price (₹/L)', 'freshwater_price_inr_per_l', 0.005],
              ['Treatment Cost (₹/L)', 'treatment_cost_inr_per_l', 0.002],
              ['Electricity Tariff (₹/kWh)', 'electricity_cost_inr_per_kwh', 0.25],
              ['Max Sump TDS Limit (ppm)', 'max_sump_tds_ppm', 50],
            ].map(([label, key, step]) => (
              <div key={String(key)}>
                <label className="block font-medium text-slate-700 mb-1">{label}</label>
                <input
                  type="number"
                  step={Number(step)}
                  value={form[key as keyof typeof form]}
                  onChange={(e) =>
                    setForm({ ...form, [key]: Number(e.target.value) })
                  }
                  className="enterprise-input"
                />
              </div>
            ))}
          </div>

          {error && (
            <div className="p-2.5 rounded bg-[#D9534F]/10 border border-[#D9534F]/30 text-xs text-[#D9534F]">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={running}
            className="w-full py-3 rounded-md bg-[#0875C9] hover:bg-[#0662aa] text-white text-xs font-bold tracking-wide flex items-center justify-center gap-2 shadow-sm transition-colors disabled:opacity-60"
          >
            <Play className="w-4 h-4" />
            {running ? 'SOLVING CONSTRAINED MODEL...' : 'RUN AQUAOPT OPTIMISATION'}
          </button>
        </form>

        {/* Result Panel */}
        <div className="enterprise-card p-5 xl:col-span-7 flex flex-col justify-between space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3">
            <div>
              <h3 className="text-sm font-bold text-[#172B3A] tracking-wide">OPTIMISATION RESULT</h3>
              <p className="text-xs text-slate-500">
                {result
                  ? `${result.recommendation_code} | ${result.solver_method}`
                  : 'Execute the optimiser to generate a constrained decision recommendation'}
              </p>
            </div>
            {result && (
              <div className="flex items-center gap-2">
                <StatusBadge status={result.water_quality_status} label={`Water Quality: ${result.water_quality_status}`} />
                <StatusBadge status={result.approval_status} />
              </div>
            )}
          </div>

          {result ? (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-3.5 rounded-lg bg-[#E6F8F6] border border-[#00B8A9]/30">
                  <div className="text-[11px] font-medium text-slate-600">Recommended Reuse</div>
                  <div className="text-lg font-bold text-[#007A70] mt-1 tabular-nums">
                    {result.recommended_reuse_l.toLocaleString()} L/d
                  </div>
                </div>
                <div className="p-3.5 rounded-lg bg-[#EBF5FF] border border-[#0875C9]/30">
                  <div className="text-[11px] font-medium text-slate-600">Freshwater Requirement</div>
                  <div className="text-lg font-bold text-[#0875C9] mt-1 tabular-nums">
                    {result.recommended_freshwater_l.toLocaleString()} L/d
                  </div>
                </div>
                <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200">
                  <div className="text-[11px] font-medium text-slate-600">Recommended Blowdown</div>
                  <div className="text-lg font-bold text-[#172B3A] mt-1 tabular-nums">
                    {result.recommended_blowdown_l.toLocaleString()} L/d
                  </div>
                </div>
                <div className="p-3.5 rounded-lg bg-[#159B72]/10 border border-[#159B72]/30">
                  <div className="text-[11px] font-medium text-slate-600">Estimated Total Cost</div>
                  <div className="text-lg font-bold text-[#159B72] mt-1 tabular-nums">
                    ₹{result.estimated_total_cost_inr.toLocaleString()}/d
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3 text-xs">
                <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                  <span className="text-slate-500">Treatment Cost:</span>{' '}
                  <span className="font-semibold">₹{result.estimated_treatment_cost_inr.toLocaleString()}</span>
                </div>
                <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                  <span className="text-slate-500">Freshwater Cost:</span>{' '}
                  <span className="font-semibold">₹{result.estimated_freshwater_cost_inr.toLocaleString()}</span>
                </div>
                <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                  <span className="text-slate-500">Power Cost:</span>{' '}
                  <span className="font-semibold">₹{result.estimated_electricity_cost_inr.toLocaleString()}</span>
                </div>
              </div>

              <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 space-y-1.5">
                <div className="text-xs font-semibold text-[#172B3A] flex items-center gap-1.5">
                  Recommendation Explanation
                  <MetricTooltip text="Generated directly from SciPy HiGHS dual/primal solution and constraint margins." />
                </div>
                <p className="text-xs leading-relaxed text-slate-700">{result.explanation}</p>
                {result.fallback_used && (
                  <div className="pt-1.5 flex items-center gap-1.5 text-xs font-semibold text-[#9A5B00]">
                    <ShieldAlert className="w-4 h-4" />
                    Safe fallback logic activated due to water-quality or feasibility constraint.
                  </div>
                )}
              </div>

              <div className="flex items-center justify-between text-[11px] text-slate-500 border-t border-slate-200 pt-2">
                <span>Label: {result.data_label} (Simulated)</span>
                <span>Queued in Operator Approval as Pending Sign-Off</span>
              </div>
            </>
          ) : (
            <div className="py-14 text-center text-xs text-slate-500">
              Adjust operational tariffs or wastewater quality on the left and click{' '}
              <span className="font-semibold text-[#0875C9]">RUN AQUAOPT OPTIMISATION</span>.
            </div>
          )}
        </div>
      </div>

      {/* Baseline Comparison: B1 vs B2 vs B3 */}
      <div className="enterprise-card p-5 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-3">
          <div className="flex items-center gap-2">
            <GitCompare className="w-4 h-4 text-[#00B8A9]" />
            <div>
              <h3 className="text-sm font-semibold text-[#172B3A]">
                Experimental Evaluation: B1 (Fixed Rule) vs B2 (Rule-Based) vs B3 (AquaOpt)
              </h3>
              <p className="text-xs text-slate-500">
                All three methods evaluated under identical simulated plant boundary conditions
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {[
              ['normal', '1. Normal Conditions'],
              ['hot_high_load', '2. Hot & High Load'],
              ['poor_wastewater', '3. Poor Wastewater Quality'],
            ].map(([key, label]) => (
              <button
                key={key}
                onClick={() => setScenarioKey(key as 'normal' | 'hot_high_load' | 'poor_wastewater')}
                className={`px-3 py-1.5 rounded-md text-xs font-semibold border transition-colors ${
                  scenarioKey === key
                    ? 'bg-[#0B1F35] text-white border-[#0B1F35]'
                    : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {cmpLoading || !comparison ? (
          <div className="h-48 animate-pulse bg-slate-100 rounded" />
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {[comparison.b1_fixed_rule, comparison.b2_rule_based, comparison.b3_aquaopt].map((m) => (
                <div key={m.method} className="p-4 rounded-lg border border-slate-200 bg-slate-50/70 space-y-2">
                  <div className="text-xs font-bold text-[#0B1F35]">{m.method}</div>
                  <p className="text-[11px] text-slate-500 leading-snug">{m.description}</p>
                  <div className="grid grid-cols-2 gap-2 pt-1 text-xs">
                    <div>
                      <span className="text-slate-500">Total Cost:</span>
                      <div className="font-bold text-[#172B3A]">₹{m.total_cost_inr.toLocaleString()}</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Freshwater:</span>
                      <div className="font-bold text-[#0875C9]">{m.freshwater_l.toLocaleString()} L</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Recycled:</span>
                      <div className="font-bold text-[#007A70]">{m.recycled_water_l.toLocaleString()} L</div>
                    </div>
                    <div>
                      <span className="text-slate-500">Violation Hrs:</span>
                      <div
                        className={`font-bold ${
                          m.quality_violation_hours > 0 ? 'text-[#D9534F]' : 'text-[#159B72]'
                        }`}
                      >
                        {m.quality_violation_hours} hrs/d
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="h-64">
                <div className="text-xs font-semibold text-slate-600 mb-2">
                  Water Source Mix Comparison (L/day)
                </div>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend wrapperStyle={{ fontSize: 11 }} />
                    <Bar dataKey="freshwater_l" name="Freshwater (L)" fill="#0875C9" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="recycled_l" name="Recycled Water (L)" fill="#00B8A9" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="h-64">
                <div className="text-xs font-semibold text-slate-600 mb-2">
                  Daily Operating Cost Comparison (₹/day)
                </div>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="cost_inr" name="Operating Cost (₹/day)" fill="#159B72" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border border-slate-200">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-2.5">Approach</th>
                    <th className="px-4 py-2.5">Freshwater (L/d)</th>
                    <th className="px-4 py-2.5">Recycled (L/d)</th>
                    <th className="px-4 py-2.5">Blowdown (L/d)</th>
                    <th className="px-4 py-2.5">Sump TDS (ppm)</th>
                    <th className="px-4 py-2.5">Violation Hours</th>
                    <th className="px-4 py-2.5">Total Cost (₹/d)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {[comparison.b1_fixed_rule, comparison.b2_rule_based, comparison.b3_aquaopt].map((m) => (
                    <tr key={m.method}>
                      <td className="px-4 py-2.5 font-semibold">{m.method}</td>
                      <td className="px-4 py-2.5 tabular-nums">{m.freshwater_l.toLocaleString()}</td>
                      <td className="px-4 py-2.5 tabular-nums">{m.recycled_water_l.toLocaleString()}</td>
                      <td className="px-4 py-2.5 tabular-nums">{m.blowdown_l.toLocaleString()}</td>
                      <td className="px-4 py-2.5 tabular-nums">{m.projected_sump_tds_ppm.toLocaleString()}</td>
                      <td className="px-4 py-2.5 tabular-nums">{m.quality_violation_hours}</td>
                      <td className="px-4 py-2.5 tabular-nums font-bold">₹{m.total_cost_inr.toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="text-[11px] text-slate-500">{comparison.methodology_note}</p>
          </>
        )}
      </div>
    </div>
  );
};
