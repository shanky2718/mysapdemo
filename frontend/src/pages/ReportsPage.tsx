import React, { useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText, Plus } from 'lucide-react';
import { apiRequest, downloadProtectedFile } from '../services/api';

interface DailyReportItem {
  id: number;
  report_code: string;
  report_date: string;
  total_water_consumption_l: number;
  freshwater_usage_l: number;
  recycled_water_usage_l: number;
  evaporation_loss_l: number;
  blowdown_volume_l: number;
  avg_ph: number;
  avg_tds_ppm: number;
  avg_ec_us_cm: number;
  avg_temp_c: number;
  total_operating_cost_inr: number;
  optimisation_runs_count: number;
  approved_count: number;
  rejected_count: number;
  created_at: string;
}

export const ReportsPage: React.FC = () => {
  const [reports, setReports] = useState<DailyReportItem[]>([]);
  const [selected, setSelected] = useState<DailyReportItem | null>(null);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [generating, setGenerating] = useState(false);

  const loadReports = async () => {
    const params = new URLSearchParams();
    if (startDate) params.set('start_date', startDate);
    if (endDate) params.set('end_date', endDate);
    const qs = params.toString() ? `?${params.toString()}` : '';
    const rows = await apiRequest<DailyReportItem[]>(`/reports${qs}`);
    setReports(rows);
    if (rows.length > 0 && !selected) setSelected(rows[0]);
  };

  useEffect(() => {
    loadReports();
  }, []);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      await apiRequest('/reports/generate', { method: 'POST', body: JSON.stringify({}) });
      await loadReports();
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Filter & Generate Bar */}
      <div className="enterprise-card p-4 flex flex-wrap items-end justify-between gap-4">
        <div className="flex flex-wrap items-end gap-3 text-xs">
          <div>
            <label className="block font-medium text-slate-700 mb-1">From Date</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="enterprise-input"
            />
          </div>
          <div>
            <label className="block font-medium text-slate-700 mb-1">To Date</label>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="enterprise-input"
            />
          </div>
          <button
            onClick={loadReports}
            className="px-3.5 py-2 rounded-md border border-slate-300 bg-white font-semibold hover:bg-slate-50"
          >
            Apply Date Filter
          </button>
        </div>

        <button
          onClick={handleGenerate}
          disabled={generating}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-md bg-[#0875C9] hover:bg-[#0662aa] text-white text-xs font-semibold disabled:opacity-60"
        >
          <Plus className="w-3.5 h-3.5" />
          {generating ? 'Generating...' : 'Generate Daily Report'}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Historical Reports List */}
        <div className="enterprise-card lg:col-span-5 overflow-hidden">
          <div className="px-4 py-3 border-b border-slate-200 font-semibold text-sm text-[#172B3A]">
            Historical Daily Reports
          </div>
          <div className="divide-y divide-slate-100 max-h-[520px] overflow-y-auto">
            {reports.map((r) => (
              <div
                key={r.id}
                onClick={() => setSelected(r)}
                className={`p-4 cursor-pointer transition-colors ${
                  selected?.id === r.id ? 'bg-[#EBF5FF]/70' : 'hover:bg-slate-50'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-[#0B1F35]">{r.report_code}</span>
                  <span className="text-xs text-slate-500">{r.report_date}</span>
                </div>
                <div className="mt-1.5 flex items-center justify-between text-xs text-slate-600">
                  <span>Total: {r.total_water_consumption_l.toLocaleString()} L/d</span>
                  <span className="font-semibold text-[#159B72]">
                    ₹{r.total_operating_cost_inr.toLocaleString()}/d
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Selected Report Preview & Export */}
        <div className="enterprise-card p-5 lg:col-span-7 space-y-5">
          {selected ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <FileText className="w-4 h-4 text-[#0875C9]" />
                    <h3 className="text-sm font-bold text-[#172B3A]">{selected.report_code}</h3>
                  </div>
                  <p className="text-xs text-slate-500">
                    AquaOpt Daily Operational Report | Date: {selected.report_date} | SIMULATED DATA
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={() =>
                      downloadProtectedFile(
                        `/reports/${selected.id}/export/csv`,
                        `${selected.report_code}.csv`
                      )
                    }
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md border border-slate-300 bg-white text-xs font-semibold hover:bg-slate-50"
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5 text-[#159B72]" />
                    Export CSV
                  </button>
                  <button
                    onClick={() =>
                      downloadProtectedFile(
                        `/reports/${selected.id}/export/pdf`,
                        `${selected.report_code}.pdf`
                      )
                    }
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-[#0B1F35] hover:bg-[#133254] text-white text-xs font-semibold"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Export PDF
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                {[
                  ['Total Water Consumption', `${selected.total_water_consumption_l.toLocaleString()} L/d`],
                  ['Freshwater Usage', `${selected.freshwater_usage_l.toLocaleString()} L/d`],
                  ['Recycled Water Usage', `${selected.recycled_water_usage_l.toLocaleString()} L/d`],
                  ['Evaporation Loss', `${selected.evaporation_loss_l.toLocaleString()} L/d`],
                  ['Blowdown Volume', `${selected.blowdown_volume_l.toLocaleString()} L/d`],
                  ['Operating Cost', `₹${selected.total_operating_cost_inr.toLocaleString()}/d`],
                  ['Average pH', `${selected.avg_ph.toFixed(2)}`],
                  ['Average TDS', `${selected.avg_tds_ppm.toLocaleString()} ppm`],
                  ['Approved / Rejected', `${selected.approved_count} / ${selected.rejected_count}`],
                ].map(([label, val]) => (
                  <div key={label} className="p-3 rounded bg-slate-50 border border-slate-200">
                    <div className="text-slate-500">{label}</div>
                    <div className="font-bold text-[#172B3A] mt-0.5 tabular-nums">{val}</div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="py-16 text-center text-xs text-slate-500">
              No report selected. Generate a daily report to inspect and export CSV/PDF.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
