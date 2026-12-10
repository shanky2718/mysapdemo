import React, { useEffect, useState } from 'react';
import { CheckCircle2, ShieldCheck, XCircle } from 'lucide-react';
import { apiRequest } from '../services/api';
import { StatusBadge } from '../components/StatusBadge';

interface ApprovalItem {
  id: number;
  recommendation_code: string;
  created_at: string;
  cooling_load_pct: number;
  ambient_temp_c: number;
  recommended_reuse_l: number;
  recommended_freshwater_l: number;
  recommended_blowdown_l: number;
  water_quality_status: string;
  estimated_total_cost_inr: number;
  approval_status: string;
  explanation: string;
  decision_record: {
    decision: string;
    operator_username: string;
    rejection_reason?: string | null;
    fallback_plan?: Record<string, unknown> | null;
    operational_plan?: Record<string, unknown> | null;
    decided_at: string;
  } | null;
}

interface OperatorApprovalPageProps {
  onDecisionMade: () => void;
}

export const OperatorApprovalPage: React.FC<OperatorApprovalPageProps> = ({ onDecisionMade }) => {
  const [items, setItems] = useState<ApprovalItem[]>([]);
  const [notice, setNotice] = useState('');
  const [loading, setLoading] = useState(true);
  const [rejectingId, setRejectingId] = useState<number | null>(null);
  const [rejectReason, setRejectReason] = useState('');
  const [bannerMsg, setBannerMsg] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [lastFallback, setLastFallback] = useState<Record<string, unknown> | null>(null);

  const loadApprovals = async () => {
    setLoading(true);
    try {
      const res = await apiRequest<{ items: ApprovalItem[]; human_in_the_loop_notice: string }>('/approvals');
      setItems(res.items);
      setNotice(res.human_in_the_loop_notice);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadApprovals();
  }, []);

  const handleApprove = async (item: ApprovalItem) => {
    if (!window.confirm(`Confirm operator approval for ${item.recommendation_code}?`)) return;
    setBannerMsg(null);
    setLastFallback(null);
    try {
      const res = await apiRequest<{ recommendation_code: string; operator: string }>(
        `/approvals/${item.id}/decide`,
        {
          method: 'POST',
          body: JSON.stringify({ decision: 'approved' }),
        }
      );
      setBannerMsg({
        type: 'success',
        text: `Approved ${res.recommendation_code} by ${res.operator}. Simulated operational plan updated & logged.`,
      });
      await loadApprovals();
      onDecisionMade();
    } catch (err) {
      setBannerMsg({ type: 'error', text: err instanceof Error ? err.message : 'Approval failed' });
    }
  };

  const handleRejectSubmit = async (item: ApprovalItem) => {
    if (!rejectReason.trim()) {
      setBannerMsg({ type: 'error', text: 'Please enter a rejection reason before submitting.' });
      return;
    }
    setBannerMsg(null);
    try {
      const res = await apiRequest<{
        recommendation_code: string;
        fallback_plan: Record<string, unknown>;
      }>(`/approvals/${item.id}/decide`, {
        method: 'POST',
        body: JSON.stringify({ decision: 'rejected', rejection_reason: rejectReason }),
      });
      setRejectingId(null);
      setRejectReason('');
      setLastFallback(res.fallback_plan);
      setBannerMsg({
        type: 'success',
        text: `Rejected ${res.recommendation_code}. Safe conservative rule-based fallback (B2) activated.`,
      });
      await loadApprovals();
      onDecisionMade();
    } catch (err) {
      setBannerMsg({ type: 'error', text: err instanceof Error ? err.message : 'Rejection failed' });
    }
  };

  if (loading && items.length === 0) {
    return <div className="enterprise-card p-6 h-64 animate-pulse bg-slate-100" />;
  }

  return (
    <div className="space-y-5">
      <div className="enterprise-card p-4 bg-[#EBF5FF]/60 border-[#0875C9]/30 flex items-center gap-3 text-xs text-[#0B1F35]">
        <ShieldCheck className="w-5 h-5 text-[#0875C9] shrink-0" />
        <div>
          <span className="font-bold">Human-in-the-Loop Decision Support: </span>
          {notice || 'Every optimisation recommendation requires explicit operator sign-off. No physical control valves are actuated automatically.'}
        </div>
      </div>

      {bannerMsg && (
        <div
          className={`p-3 rounded-md text-xs font-medium border ${
            bannerMsg.type === 'success'
              ? 'bg-[#159B72]/10 border-[#159B72]/30 text-[#159B72]'
              : 'bg-[#D9534F]/10 border-[#D9534F]/30 text-[#D9534F]'
          }`}
        >
          {bannerMsg.text}
        </div>
      )}

      {lastFallback && (
        <div className="enterprise-card p-4 border-[#E8A33B]/50 bg-[#FFF6E5]/70 space-y-2 text-xs">
          <div className="font-bold text-[#9A5B00]">Active Safe Rule-Based Fallback Plan (B2)</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div>Freshwater: <span className="font-bold">{Number(lastFallback.freshwater_l_day).toLocaleString()} L/d</span></div>
            <div>Recycled: <span className="font-bold">{Number(lastFallback.recycled_water_l_day).toLocaleString()} L/d</span></div>
            <div>Blowdown: <span className="font-bold">{Number(lastFallback.blowdown_l_day).toLocaleString()} L/d</span></div>
            <div>Cost: <span className="font-bold">₹{Number(lastFallback.estimated_cost_inr_day).toLocaleString()}/d</span></div>
          </div>
        </div>
      )}

      <div className="space-y-4">
        {items.map((item) => (
          <div key={item.id} className="enterprise-card p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
              <div>
                <div className="flex items-center gap-2.5">
                  <span className="text-sm font-bold text-[#0B1F35]">{item.recommendation_code}</span>
                  <StatusBadge status={item.approval_status} />
                  <StatusBadge status={item.water_quality_status} label={`Quality: ${item.water_quality_status}`} />
                </div>
                <div className="text-xs text-slate-500 mt-0.5">
                  Generated: {new Date(item.created_at).toLocaleString()} | Load {item.cooling_load_pct}% | Ambient {item.ambient_temp_c}°C
                </div>
              </div>

              {item.approval_status === 'pending' && (
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleApprove(item)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md bg-[#159B72] hover:bg-[#11805d] text-white text-xs font-semibold"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    APPROVE RECOMMENDATION
                  </button>
                  <button
                    onClick={() => {
                      setRejectingId(item.id);
                      setRejectReason('');
                    }}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md bg-[#D9534F] hover:bg-[#c0423e] text-white text-xs font-semibold"
                  >
                    <XCircle className="w-3.5 h-3.5" />
                    REJECT RECOMMENDATION
                  </button>
                </div>
              )}
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                <div className="text-slate-500">Recommended Reuse</div>
                <div className="font-bold text-[#007A70] text-sm tabular-nums">
                  {item.recommended_reuse_l.toLocaleString()} L/day
                </div>
              </div>
              <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                <div className="text-slate-500">Freshwater Requirement</div>
                <div className="font-bold text-[#0875C9] text-sm tabular-nums">
                  {item.recommended_freshwater_l.toLocaleString()} L/day
                </div>
              </div>
              <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                <div className="text-slate-500">Blowdown Setpoint</div>
                <div className="font-bold text-[#172B3A] text-sm tabular-nums">
                  {item.recommended_blowdown_l.toLocaleString()} L/day
                </div>
              </div>
              <div className="p-2.5 rounded bg-slate-50 border border-slate-200">
                <div className="text-slate-500">Estimated Cost</div>
                <div className="font-bold text-[#159B72] text-sm tabular-nums">
                  ₹{item.estimated_total_cost_inr.toLocaleString()}/day
                </div>
              </div>
            </div>

            <p className="text-xs text-slate-600 leading-relaxed">{item.explanation}</p>

            {/* Rejection Reason Prompt */}
            {rejectingId === item.id && (
              <div className="p-3.5 rounded-md bg-[#D9534F]/5 border border-[#D9534F]/30 space-y-2">
                <label className="block text-xs font-semibold text-[#D9534F]">
                  Specify Rejection Reason (triggers Safe Rule-Based Fallback):
                </label>
                <textarea
                  rows={2}
                  value={rejectReason}
                  onChange={(e) => setRejectReason(e.target.value)}
                  placeholder="e.g., Operator observed turbidity spike in STP outlet; holding conservative freshwater fallback."
                  className="enterprise-input"
                />
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleRejectSubmit(item)}
                    className="px-3.5 py-1.5 rounded bg-[#D9534F] text-white text-xs font-semibold"
                  >
                    Confirm Rejection & Activate Fallback
                  </button>
                  <button
                    onClick={() => setRejectingId(null)}
                    className="px-3 py-1.5 rounded border border-slate-300 text-xs"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}

            {/* Existing Decision Audit Record */}
            {item.decision_record && (
              <div className="p-3 rounded bg-slate-50 border border-slate-200 text-xs space-y-1">
                <div className="font-semibold text-[#172B3A]">
                  Decision: {item.decision_record.decision.toUpperCase()} by {item.decision_record.operator_username} at{' '}
                  {new Date(item.decision_record.decided_at).toLocaleString()}
                </div>
                {item.decision_record.rejection_reason && (
                  <div className="text-[#D9534F]">Reason: {item.decision_record.rejection_reason}</div>
                )}
                {item.decision_record.fallback_plan && (
                  <div className="text-[#9A5B00]">
                    Fallback Activated: {String(item.decision_record.fallback_plan.mode)} — Freshwater{' '}
                    {Number(item.decision_record.fallback_plan.freshwater_l_day).toLocaleString()} L/d, Reuse{' '}
                    {Number(item.decision_record.fallback_plan.recycled_water_l_day).toLocaleString()} L/d
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
