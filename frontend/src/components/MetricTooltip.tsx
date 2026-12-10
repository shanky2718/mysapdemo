import React, { useState } from 'react';
import { HelpCircle } from 'lucide-react';

interface MetricTooltipProps {
  text: string;
}

export const MetricTooltip: React.FC<MetricTooltipProps> = ({ text }) => {
  const [open, setOpen] = useState(false);
  return (
    <span
      className="relative inline-flex items-center ml-1.5 align-middle"
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="text-slate-400 hover:text-[#0875C9] focus:outline-none"
        aria-label="Metric explanation"
      >
        <HelpCircle className="w-3.5 h-3.5" />
      </button>
      {open && (
        <span className="absolute z-40 bottom-full left-1/2 -translate-x-1/2 mb-2 w-60 rounded-md bg-[#0B1F35] text-white text-xs leading-relaxed p-2.5 shadow-lg pointer-events-none">
          {text}
        </span>
      )}
    </span>
  );
};
