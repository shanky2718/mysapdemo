import React from 'react';

interface StatusBadgeProps {
  status: string;
  label?: string;
}

const VARIANT_MAP: Record<string, string> = {
  PASS: 'bg-[#159B72]/12 text-[#159B72] border-[#159B72]/30',
  within_limits: 'bg-[#159B72]/12 text-[#159B72] border-[#159B72]/30',
  approved: 'bg-[#159B72]/12 text-[#159B72] border-[#159B72]/30',
  connected: 'bg-[#159B72]/12 text-[#159B72] border-[#159B72]/30',
  esp32_hardware: 'bg-[#0875C9]/12 text-[#0875C9] border-[#0875C9]/30',
  WARNING: 'bg-[#E8A33B]/15 text-[#9C650C] border-[#E8A33B]/40',
  warning: 'bg-[#E8A33B]/15 text-[#9C650C] border-[#E8A33B]/40',
  pending: 'bg-[#E8A33B]/15 text-[#9C650C] border-[#E8A33B]/40',
  simulated: 'bg-slate-100 text-slate-700 border-slate-300',
  manual: 'bg-[#00B8A9]/12 text-[#007A70] border-[#00B8A9]/30',
  FAIL: 'bg-[#D9534F]/12 text-[#D9534F] border-[#D9534F]/30',
  critical: 'bg-[#D9534F]/12 text-[#D9534F] border-[#D9534F]/30',
  rejected: 'bg-[#D9534F]/12 text-[#D9534F] border-[#D9534F]/30',
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, label }) => {
  const cls = VARIANT_MAP[status] || 'bg-slate-100 text-slate-700 border-slate-300';
  const text = label || status.replace(/_/g, ' ').toUpperCase();
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded text-xs font-semibold border ${cls}`}>
      {text}
    </span>
  );
};
