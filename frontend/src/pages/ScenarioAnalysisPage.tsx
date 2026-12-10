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
import { AlertTriangle, GitCompare, Play } from 'lucide-react';
import { apiRequest } from '../services/api';
import { BaselineComparison } from '../types';
import { StatusBadge } from '../components/StatusBadge';

const PRESETS = [
  {
    key: 'NORMAL_OPERATION',
    label: 'NORMAL OPERATION',
    ambient_temp_c: 29,
    cooling_load_pct: 75,
    wastewater_tds_ppm: 550,
    wastewater_ph: 7.3,
    freshwater_price_inr_per_l: 0.085,
    treatment_cost_inr_per_l: 0.032,
    available_wastewater_l: 55000,
  },
  {
    key: 'HIGH_TEMPERATURE',
    label: 'HIGH TEMPERATURE',
    ambient_temp_c: 41,
    cooling_load_pct: 84,
    wastewater_tds_ppm: 640,
    wastewater_ph: 7.4,
    freshwater_price_inr_per_l: 0.085,
    treatment_cost_inr_per_l: 0.032,
    available_wastewater_l: 55000,
  },
  {
    key: 'HIGH_COOLING_LOAD',
    label: 'HIGH COOLING LOAD',
    ambient_temp_c: 32,
    cooling_load_pct: 96,
    wastewater_tds_ppm: 600,
    wastewater_ph: 7.3,
    freshwater_price_inr_per_l: 0.085,
    treatment_cost_inr_per_l: 0.032,
    available_wastewater_l: 62000,
  },
  {
    key: 'POOR_WASTEWATER_QUALITY',
    label: 'POOR WASTEWATER QUALITY',
    ambient_temp_c: 31,
    cooling_load_pct: 78,
    wastewater_tds_ppm: 1480,
    wastewater_ph: 8.7,
    freshwater_price_inr_per_l: 0.085,
    treatment_cost_inr_per_l: 0.038,
    available_wastewater_l: 55000,
  },
  {
    key: 'WATER_SHORTAGE',
    label: 'WATER SHORTAGE',
    ambient_temp_c: 35,
    cooling_load_pct: 85,
    wastewater_tds_ppm: 680,
    wastewater_ph: 7.4,
    freshwater_price_inr_per_l: 0.145,
    treatment_cost_inr_per_l: 0.032,
    available_wastewater_l: 22000,
  },
];

interface ScenarioOutput {
  id: number;
  scenario_name: string;
  scenario_type: string;
  data_label: string;
  water_balance: {
    evaporation_loss_l: number;
    blowdown_volume_l: number;
    drift_loss_l: number;
    freshwater_requirement_l: number;
    cycles_of_concentration: number;
    sump_tds_ppm: number;
    mass_balance_equation: string;
  };
  comparison: BaselineComparison;
  operational_risks: string[];
}

export const ScenarioAnalysisPage: React.FC = () => {
  const [selectedKey, setSelectedKey] = useState('NORMAL_OPERATION');
  const [form, setForm] = useState({
    scenario_name: 'Normal Operation',
    scenario_type: 'NORMAL_OPERATION',
    ambient_temp_c: 29,
    cooling_load_pct: 75,
    wastewater_tds_ppm: 550,
    wastewater_ph: 7.3,
    freshwater_price_inr_per_l: 0.085,
    treatment_cost_inr_per_l: 0.032,
    available_wastewater_l: 55000,
  });

  const [output, setOutput] = useState<ScenarioOutput | null>(null);
  const [running, setRunning] = useState(false);

  const executeScenario = async (payload = form) => {
    setRunning(true);
    try {
      const res = await apiRequest<ScenarioOutput>('/scenarios/execute', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      setOutput(res);
    } finally {
      setRunning(false);
    }
  };

  useEffect(() => {
    executeScenario();
  }, []);

  const applyPreset = (p: (typeof PRESETS)[number]) => {
    setSelectedKey(p.key);
    const updated = {
      scenario_name: p.label,
      scenario_type: p.key,
      ambient_temp_c: p.ambient_temp_c,
      cooling_load_pct: p.cooling_load_pct,
      wastewater_tds_ppm: p.wastewater_tds_ppm,
      wastewater_ph: p.wastewater_ph,
      freshwater_price_inr_per_l: p.freshwater_price_inr_per_l,
      treatment_cost_inr_per_l: p.treatment_cost_inr_per_l,
      available_wastewater_l: p.available_wastewater_l,
    };
    setForm(updated);
    executeScenario(updated);
  };

  const chartData = output
    ? [
        {
          method: 'B1 Fixed',
          cost_inr: output.comparison.b1_fixed_rule.total_cost_inr,
          freshwater_l: output.comparison.b1_fixed_rule.freshwater_l,
          recycled_l: output.comparison.b1_fixed_rule.recycled_water_l,
        },
        {
          method: 'B2 Rule',
          cost_inr: output.comparison.b2_rule_based.total_cost_inr,
          freshwater_l: output.comparison.b2_rule_based.freshwater_l,
          recycled_l: output.comparison.b2_rule_based.recycled_water_l,
        },
        {
          method: 'B3 AquaOpt',
          cost_inr: output.comparison.b3_aquaopt.total_cost_inr,
          freshwater_l: output.comparison.b3_aquaopt.freshwater_l,
          recycled_l: output.comparison.b3_aquaopt.recycled_water_l,
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      {/* Preset Scenario Selector Bar */}
      <div className="enterprise-card p-4">
        <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2.5">
          Predefined Industrial Stress Scenarios
        </div>
        <div className="flex flex-wrap gap-2">
          {PRESETS.map((p) => (
            <button
              key={p.key}
              onClick={() => applyPreset(p)}
              className={`px-3 py-2 rounded-md text-xs font-semibold border transition-colors ${
                selectedKey === p.key
                  ? 'bg-[#0875C9] text-white border-[#0875C9]'
                  : 'bg-white text-[#172B3A] border-slate-300 hover:bg-slate-50'
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Parameters Panel */}
        <div className="enterprise-card p-5 xl:col-span-4 space-y-4">
          <div className="flex items-center gap-2 border-b border-slate-200 pb-3">
            <GitCompare className="w-4 h-4 text-[#0875C9]" />
            <h2 className="text-sm font-semibold text-[#172B3A]">What-If Boundary Conditions</h2>
          </div>

          <div className="space-y-3 text-xs">
            <div>
              <label className="block font-medium text-slate-700 mb-1">Scenario Title</label>
              <input
                type="text"
                value={form.scenario_name}
                onChange={(e) => setForm({ ...form, scenario_name: e.target.value })}
                className="enterprise-input"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-medium text-slate-700 mb-1">Ambient Temp (°C)</label>
                <input
                  type="number"
                  step="0.5"
                  value={form.ambient_temp_c}
                  onChange={(e) => setForm({ ...form, ambient_temp_c: Number(e.target.value) })}
                  className="enterprise-input"
                />
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Cooling Load (%)</label>
                <input
                  type="number"
                  step="1"
                  value={form.cooling_load_pct}
                  onChange={(e) => setForm({ ...form, cooling_load_pct: Number(e.target.value) })}
                  className="enterprise-input"
                />
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Wastewater TDS (ppm)</label>
                <input
                  type="number"
                  step="25"
                  value={form.wastewater_tds_ppm}
                  onChange={(e) => setForm({ ...form, wastewater_tds_ppm: Number(e.target.value) })}
                  className="enterprise-input"
                />
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Wastewater pH</label>
                <input
                  type="number"
                  step="0.1"
                  value={form.wastewater_ph}
                  onChange={(e) => setForm({ ...form, wastewater_ph: Number(e.target.value) })}
                  className="enterprise-input"
                />
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Freshwater Price (₹/L)</label>
                <input
                  type="number"
                  step="0.005"
                  value={form.freshwater_price_inr_per_l}
                  onChange={(e) => setForm({ ...form, freshwater_price_inr_per_l: Number(e.target.value) })}
                  className="enterprise-input"
                />
              </div>
              <div>
                <label className="block font-medium text-slate-700 mb-1">Treatment Cost (₹/L)</label>
                <input
                  type="number"
                  step="0.002"
                  value={form.treatment_cost_inr_per_l}
                  onChange={(e) => setForm({ ...form, treatment_cost_inr_per_l: Number(e.target.value) })}
                  className="enterprise-input"
                />
              </div>
              <div className="col-span-2">
                <label className="block font-medium text-slate-700 mb-1">
                  Available Treated Wastewater (L/day)
                </label>
                <input
                  type="number"
                  step="1000"
                  value={form.available_wastewater_l}
                  onChange={(e) => setForm({ ...form, available_wastewater_l: Number(e.target.value) })}
                  className="enterprise-input"
                />
              </div>
            </div>
          </div>

          <button
            onClick={() => executeScenario(form)}
            disabled={running}
            className="w-full py-2.5 rounded-md bg-[#0875C9] hover:bg-[#0662aa] text-white text-xs font-bold flex items-center justify-center gap-2 transition-colors disabled:opacity-60"
          >
            <Play className="w-3.5 h-3.5" />
            {running ? 'Executing Scenario...' : 'EXECUTE SCENARIO'}
          </button>
        </div>

        {/* Scenario Outputs */}
        <div className="xl:col-span-8 space-y-5">
          {output && (
            <>
              <div className="enterprise-card p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-bold text-[#172B3A]">
                      Scenario Outcome: {output.scenario_name}
                    </h3>
                    <p className="text-xs text-slate-500">
                      Backend physical balance + B1/B2/B3 solver evaluation
                    </p>
                  </div>
                  <StatusBadge
                    status={output.comparison.b3_aquaopt.water_quality_status || 'PASS'}
                    label={`AquaOpt Quality: ${output.comparison.b3_aquaopt.water_quality_status || 'PASS'}`}
                  />
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div className="p-3 rounded bg-slate-50 border border-slate-200">
                    <div className="text-slate-500">Evaporation Loss</div>
                    <div className="text-base font-bold mt-0.5 tabular-nums">
                      {output.water_balance.evaporation_loss_l.toLocaleString()} L/d
                    </div>
                  </div>
                  <div className="p-3 rounded bg-[#E6F8F6] border border-[#00B8A9]/30">
                    <div className="text-slate-600">AquaOpt Reuse</div>
                    <div className="text-base font-bold text-[#007A70] mt-0.5 tabular-nums">
                      {output.comparison.b3_aquaopt.recycled_water_l.toLocaleString()} L/d
                    </div>
                  </div>
                  <div className="p-3 rounded bg-[#EBF5FF] border border-[#0875C9]/30">
                    <div className="text-slate-600">AquaOpt Freshwater</div>
                    <div className="text-base font-bold text-[#0875C9] mt-0.5 tabular-nums">
                      {output.comparison.b3_aquaopt.freshwater_l.toLocaleString()} L/d
                    </div>
                  </div>
                  <div className="p-3 rounded bg-[#159B72]/10 border border-[#159B72]/30">
                    <div className="text-slate-600">AquaOpt Cost</div>
                    <div className="text-base font-bold text-[#159B72] mt-0.5 tabular-nums">
                      ₹{output.comparison.b3_aquaopt.total_cost_inr.toLocaleString()}/d
                    </div>
                  </div>
                </div>

                <div className="p-3.5 rounded bg-slate-50 border border-slate-200 text-xs text-slate-700">
                  <span className="font-semibold text-[#172B3A]">AquaOpt Recommendation: </span>
                  {output.comparison.b3_aquaopt.explanation}
                </div>

                {/* Operational Risks */}
                <div className="p-3.5 rounded bg-[#FFF6E5] border border-[#E8A33B]/40 space-y-1.5">
                  <div className="text-xs font-bold text-[#9A5B00] flex items-center gap-1.5">
                    <AlertTriangle className="w-4 h-4" />
                    Identified Operational Risks
                  </div>
                  <ul className="list-disc pl-5 text-xs text-[#7D4B00] space-y-1">
                    {output.operational_risks.map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Charts */}
              <div className="enterprise-card p-5 grid grid-cols-1 md:grid-cols-2 gap-5">
                <div className="h-56">
                  <div className="text-xs font-semibold text-slate-600 mb-2">
                    Water Allocation Across B1 / B2 / B3 (L/day)
                  </div>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="method" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Bar dataKey="freshwater_l" name="Freshwater (L)" fill="#0875C9" />
                      <Bar dataKey="recycled_l" name="Recycled (L)" fill="#00B8A9" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>

                <div className="h-56">
                  <div className="text-xs font-semibold text-slate-600 mb-2">
                    Operating Cost Across B1 / B2 / B3 (₹/day)
                  </div>
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="method" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="cost_inr" name="Total Cost (₹/day)" fill="#159B72" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
