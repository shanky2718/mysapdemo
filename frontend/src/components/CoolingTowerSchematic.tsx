import React from 'react';
import { SimulationResult } from '../types';

interface CoolingTowerSchematicProps {
  data: SimulationResult | null;
}

export const CoolingTowerSchematic: React.FC<CoolingTowerSchematicProps> = ({ data }) => {
  const fw = data ? `${data.freshwater_input_l.toLocaleString()} L` : '52,000 L';
  const ww = data ? `${data.reuse_contribution_l.toLocaleString()} L` : '44,000 L';
  const evap = data ? `${data.evaporation_loss_l.toLocaleString()} L` : '75,600 L';
  const blow = data ? `${data.blowdown_volume_l.toLocaleString()} L` : '18,900 L';
  const drift = data ? `${data.drift_loss_l.toLocaleString()} L` : '270 L';
  const sump = data ? `${data.remaining_water_l.toLocaleString()} L` : '46,230 L';
  const circ = data ? `${(data.circulating_flow_l / 1000).toLocaleString(undefined, { maximumFractionDigits: 0 })} m³` : '5,400 m³';
  const coc = data ? `${data.cycles_of_concentration.toFixed(2)}x` : '4.94x';
  const tds = data ? `${data.sump_tds_ppm.toLocaleString()} ppm` : '945 ppm';

  return (
    <div className="enterprise-card p-5">
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className="text-sm font-semibold text-[#172B3A]">
            Industrial Cooling Tower Mass-Balance Schematic
          </h3>
          <p className="text-xs text-slate-500">
            Process flow diagram — Simulated state (CT-01 Closed-Loop Condenser Circuit)
          </p>
        </div>
        <span className="text-xs font-medium px-2.5 py-1 rounded bg-slate-100 text-slate-700 border border-slate-200">
          CoC: {coc} | Sump TDS: {tds}
        </span>
      </div>

      <div className="w-full overflow-x-auto">
        <svg viewBox="0 0 820 355" className="w-full min-w-[680px] h-auto select-none">
          <defs>
            <marker id="arrowBlue" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
              <path d="M0,0 L8,4 L0,8 Z" fill="#0875C9" />
            </marker>
            <marker id="arrowTeal" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
              <path d="M0,0 L8,4 L0,8 Z" fill="#00B8A9" />
            </marker>
            <marker id="arrowAmber" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
              <path d="M0,0 L8,4 L0,8 Z" fill="#E8A33B" />
            </marker>
            <marker id="arrowDark" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">
              <path d="M0,0 L8,4 L0,8 Z" fill="#172B3A" />
            </marker>
          </defs>

          {/* Background grid frame */}
          <rect x="4" y="4" width="812" height="347" rx="8" fill="#F8FAFC" stroke="#E2E8F0" />

          {/* Evaporation Plume Output */}
          <path d="M 380 86 L 380 42" stroke="#E8A33B" strokeWidth="3" markerEnd="url(#arrowAmber)" />
          <rect x="295" y="14" width="170" height="24" rx="4" fill="#FFF8EB" stroke="#E8A33B" />
          <text x="380" y="30" textAnchor="middle" fontSize="11" fontWeight="600" fill="#9C650C">
            Evaporation Loss: {evap}
          </text>

          {/* Drift Loss */}
          <path d="M 455 86 L 515 48" stroke="#94A3B8" strokeWidth="2" strokeDasharray="4 3" markerEnd="url(#arrowDark)" />
          <rect x="522" y="28" width="142" height="24" rx="4" fill="#F1F5F9" stroke="#CBD5E1" />
          <text x="593" y="44" textAnchor="middle" fontSize="10.5" fontWeight="600" fill="#475569">
            Drift Loss: {drift}
          </text>

          {/* Cooling Tower Shell */}
          <polygon
            points="310,88 470,88 495,250 285,250"
            fill="#FFFFFF"
            stroke="#0B1F35"
            strokeWidth="2.5"
          />
          {/* Induced-draft fan stack */}
          <rect x="338" y="72" width="104" height="16" rx="2" fill="#0B1F35" />
          <text x="390" y="83" textAnchor="middle" fontSize="9" fontWeight="600" fill="#FFFFFF">
            INDUCED DRAFT FAN
          </text>

          {/* Fill media & spray nozzles inside tower */}
          <line x1="322" y1="120" x2="458" y2="120" stroke="#0875C9" strokeWidth="2" strokeDasharray="5 4" />
          <rect x="318" y="138" width="144" height="46" rx="3" fill="#E6F2FB" stroke="#93C5FD" />
          <text x="390" y="158" textAnchor="middle" fontSize="11" fontWeight="600" fill="#0B1F35">
            Heat-Exchange Fill Media
          </text>
          <text x="390" y="174" textAnchor="middle" fontSize="10" fill="#0875C9">
            Recirculation: {circ}
          </text>

          {/* Sump Basin */}
          <rect x="292" y="210" width="196" height="36" rx="3" fill="#00B8A9" fillOpacity="0.18" stroke="#00B8A9" strokeWidth="1.5" />
          <text x="390" y="226" textAnchor="middle" fontSize="10.5" fontWeight="700" fill="#0B1F35">
            Tower Basin / Sump
          </text>
          <text x="390" y="240" textAnchor="middle" fontSize="10" fontWeight="600" fill="#007A70">
            Stored Inventory: {sump}
          </text>

          {/* Freshwater Intake (Left Top) */}
          <rect x="24" y="138" width="184" height="40" rx="5" fill="#EBF5FF" stroke="#0875C9" strokeWidth="1.5" />
          <text x="116" y="155" textAnchor="middle" fontSize="11" fontWeight="600" fill="#0B1F35">
            Municipal Freshwater Input
          </text>
          <text x="116" y="170" textAnchor="middle" fontSize="11" fontWeight="700" fill="#0875C9">
            {fw}
          </text>
          <path d="M 208 158 L 296 158 L 296 218" fill="none" stroke="#0875C9" strokeWidth="2.5" markerEnd="url(#arrowBlue)" />

          {/* Treated Wastewater Reuse (Left Bottom) */}
          <rect x="24" y="210" width="184" height="40" rx="5" fill="#E6F8F6" stroke="#00B8A9" strokeWidth="1.5" />
          <text x="116" y="227" textAnchor="middle" fontSize="11" fontWeight="600" fill="#0B1F35">
            Treated Wastewater Reuse
          </text>
          <text x="116" y="242" textAnchor="middle" fontSize="11" fontWeight="700" fill="#007A70">
            {ww}
          </text>
          <path d="M 208 230 L 288 230" fill="none" stroke="#00B8A9" strokeWidth="2.5" markerEnd="url(#arrowTeal)" />

          {/* Recirculation Loop to Data Centre Heat Exchanger (Right) */}
          <rect x="598" y="132" width="194" height="58" rx="5" fill="#FFFFFF" stroke="#0B1F35" strokeWidth="1.8" />
          <text x="695" y="152" textAnchor="middle" fontSize="11" fontWeight="700" fill="#0B1F35">
            Data Centre Chiller / CDU
          </text>
          <text x="695" y="168" textAnchor="middle" fontSize="10" fill="#475569">
            Cooling Tower Output & Return
          </text>
          <text x="695" y="182" textAnchor="middle" fontSize="10" fontWeight="600" fill="#0875C9">
            Load: {data ? `${data.cooling_load_pct}%` : '75%'} | Amb: {data ? `${data.ambient_temp_c}°C` : '29.5°C'}
          </text>

          {/* Cold supply to DC */}
          <path d="M 488 228 L 695 228 L 695 193" fill="none" stroke="#0875C9" strokeWidth="2.5" markerEnd="url(#arrowBlue)" />
          <text x="588" y="221" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#0875C9">
            Cold Supply
          </text>

          {/* Warm return to Tower top */}
          <path d="M 695 132 L 695 112 L 474 112" fill="none" stroke="#D9534F" strokeWidth="2.5" markerEnd="url(#arrowDark)" />
          <text x="588" y="105" textAnchor="middle" fontSize="9.5" fontWeight="600" fill="#D9534F">
            Warm Condenser Return
          </text>

          {/* Blowdown Purge (Bottom) */}
          <path d="M 390 250 L 390 296 L 520 296" fill="none" stroke="#172B3A" strokeWidth="2.5" markerEnd="url(#arrowDark)" />
          <rect x="524" y="276" width="218" height="40" rx="5" fill="#F1F5F9" stroke="#64748B" strokeWidth="1.5" />
          <text x="633" y="293" textAnchor="middle" fontSize="11" fontWeight="600" fill="#172B3A">
            Controlled Blowdown Purge
          </text>
          <text x="633" y="308" textAnchor="middle" fontSize="11" fontWeight="700" fill="#D9534F">
            {blow}
          </text>

          {/* Mass-balance footer note */}
          <text x="24" y="335" fontSize="10.5" fontWeight="600" fill="#475569">
            Balance: Water Input + Reuse = Evaporation + Blowdown + Drift + ΔStored Water
          </text>
        </svg>
      </div>
    </div>
  );
};
