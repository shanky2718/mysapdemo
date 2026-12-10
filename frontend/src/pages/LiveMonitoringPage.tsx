import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, BrainCircuit, Radio, RefreshCw } from 'lucide-react';
import { apiRequest } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

interface MonitoringPayload {
  data_label: string;
  tower_readings: Array<{
    id: number;
    timestamp: string;
    tower_id: string;
    load_percent: number;
    ambient_temp_c: number;
    freshwater_input_l: number;
    recycled_water_l: number;
    evaporation_loss_l: number;
    blowdown_volume_l: number;
    operating_cost_inr: number;
    data_source: string;
  }>;
  anomaly_report: {
    model_name: string;
    model_status: string;
    evaluated_records: number;
    anomaly_count: number;
    data_origin: string;
    accuracy_disclaimer: string;
    anomalies: Array<{
      id: number;
      timestamp: string;
      source_stream: string;
      ph: number;
      tds_ppm: number;
      ec_us_cm: number;
      temperature_c: number;
      anomaly_score: number;
      reason: string;
    }>;
  };
}

interface MLInsightsPayload {
  forecast: {
    model_name: string;
    model_status: string;
    training_samples: number;
    data_origin: string;
    accuracy_disclaimer: string;
    historical: Array<{ date: string; actual_consumption_l: number }>;
    forecast: Array<{
      date: string;
      forecast_consumption_l: number;
      lower_band_l: number;
      upper_band_l: number;
    }>;
  };
}

export const LiveMonitoringPage: React.FC = () => {
  const [monitoring, setMonitoring] = useState<MonitoringPayload | null>(null);
  const [mlData, setMlData] = useState<MLInsightsPayload | null>(null);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const [mon, ml] = await Promise.all([
        apiRequest<MonitoringPayload>('/monitoring/live'),
        apiRequest<MLInsightsPayload>('/ml/insights'),
      ]);
      setMonitoring(mon);
      setMlData(ml);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading && !monitoring) {
    return <div className="enterprise-card p-6 h-64 animate-pulse bg-slate-100" />;
  }

  const forecastCombined = mlData
    ? [
        ...mlData.forecast.historical.slice(-10).map((h) => ({
          date: h.date.slice(0, 10),
          actual: h.actual_consumption_l,
          forecast: null as number | null,
        })),
        ...mlData.forecast.forecast.map((f) => ({
          date: f.date,
          actual: null as number | null,
          forecast: f.forecast_consumption_l,
        })),
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <Radio className="w-4 h-4 text-[#00B8A9]" />
          <span className="text-sm font-semibold text-[#172B3A]">
            Cooling Tower Telemetry & ML Forecasting Stream
          </span>
          <span className="px-2 py-0.5 text-[11px] font-semibold rounded bg-slate-100 border border-slate-300 text-slate-700">
            {monitoring?.data_label || 'SIMULATED TELEMETRY'}
          </span>
        </div>
        <button
          onClick={loadData}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-slate-300 bg-white text-xs font-semibold hover:bg-slate-50"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Telemetry
        </button>
      </div>

      {/* ML Forecasting & Anomaly Detection Row */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="enterprise-card p-5 lg:col-span-7">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <BrainCircuit className="w-4 h-4 text-[#0875C9]" />
              <h3 className="text-sm font-semibold text-[#172B3A]">
                7-Day Water Demand Forecast (Scikit-learn Ridge)
              </h3>
            </div>
            <span className="text-[11px] px-2 py-0.5 rounded bg-[#0875C9]/10 text-[#0875C9] font-semibold">
              {mlData?.forecast.data_origin}
            </span>
          </div>
          <p className="text-xs text-slate-500 mb-3">{mlData?.forecast.accuracy_disclaimer}</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={forecastCombined}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Area
                  type="monotone"
                  dataKey="actual"
                  name="Historical Intake (L/d)"
                  stroke="#0875C9"
                  fill="#0875C9"
                  fillOpacity={0.14}
                />
                <Area
                  type="monotone"
                  dataKey="forecast"
                  name="ML Forecast (L/d)"
                  stroke="#00B8A9"
                  strokeDasharray="5 4"
                  fill="#00B8A9"
                  fillOpacity={0.14}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="enterprise-card p-5 lg:col-span-5 flex flex-col">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-[#E8A33B]" />
              <h3 className="text-sm font-semibold text-[#172B3A]">
                Anomaly Detection (IsolationForest)
              </h3>
            </div>
            <span className="text-xs font-semibold text-slate-600">
              {monitoring?.anomaly_report.anomaly_count || 0} flagged
            </span>
          </div>
          <p className="text-xs text-slate-500 mb-3">
            {monitoring?.anomaly_report.accuracy_disclaimer}
          </p>
          <div className="space-y-2.5 overflow-y-auto max-h-60 pr-1">
            {monitoring?.anomaly_report.anomalies.length ? (
              monitoring.anomaly_report.anomalies.map((a) => (
                <div
                  key={`${a.id}-${a.timestamp}`}
                  className="p-3 rounded-md bg-[#FFF6E5]/80 border border-[#E8A33B]/40 text-xs space-y-1"
                >
                  <div className="flex items-center justify-between font-semibold text-[#9A5B00]">
                    <span>Stream: {a.source_stream}</span>
                    <span>Score: {a.anomaly_score}</span>
                  </div>
                  <div className="text-slate-700">{a.reason}</div>
                  <div className="text-[11px] text-slate-500">
                    pH {a.ph} | TDS {a.tds_ppm} ppm | {new Date(a.timestamp).toLocaleString()}
                  </div>
                </div>
              ))
            ) : (
              <div className="text-xs text-slate-500 p-4 bg-slate-50 rounded border border-slate-200">
                No multivariate anomalies detected across recent simulated readings.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Telemetry Readings Table */}
      <div className="enterprise-card overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-[#172B3A]">Recent Cooling Tower Telemetry Log</h3>
          <span className="text-xs text-slate-500">All values explicitly tagged by origin</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5 font-semibold">Timestamp</th>
                <th className="px-4 py-2.5 font-semibold">Tower</th>
                <th className="px-4 py-2.5 font-semibold">Load</th>
                <th className="px-4 py-2.5 font-semibold">Ambient</th>
                <th className="px-4 py-2.5 font-semibold">Freshwater (L)</th>
                <th className="px-4 py-2.5 font-semibold">Recycled (L)</th>
                <th className="px-4 py-2.5 font-semibold">Evap (L)</th>
                <th className="px-4 py-2.5 font-semibold">Blowdown (L)</th>
                <th className="px-4 py-2.5 font-semibold">Cost (₹)</th>
                <th className="px-4 py-2.5 font-semibold">Origin</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {monitoring?.tower_readings.map((r) => (
                <tr key={r.id} className="hover:bg-slate-50/70">
                  <td className="px-4 py-2.5 whitespace-nowrap">{new Date(r.timestamp).toLocaleString()}</td>
                  <td className="px-4 py-2.5 font-medium">{r.tower_id}</td>
                  <td className="px-4 py-2.5 tabular-nums">{r.load_percent}%</td>
                  <td className="px-4 py-2.5 tabular-nums">{r.ambient_temp_c}°C</td>
                  <td className="px-4 py-2.5 tabular-nums">{r.freshwater_input_l.toLocaleString()}</td>
                  <td className="px-4 py-2.5 tabular-nums text-[#007A70] font-medium">
                    {r.recycled_water_l.toLocaleString()}
                  </td>
                  <td className="px-4 py-2.5 tabular-nums">{r.evaporation_loss_l.toLocaleString()}</td>
                  <td className="px-4 py-2.5 tabular-nums">{r.blowdown_volume_l.toLocaleString()}</td>
                  <td className="px-4 py-2.5 tabular-nums font-medium">₹{r.operating_cost_inr.toLocaleString()}</td>
                  <td className="px-4 py-2.5">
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
