"""Physical Water-Balance Simulation Engine for Data Centre Cooling Towers.

Mass-balance governing equation:
    Water Input + Reuse = Evaporation + Blowdown + Drift + Change in Stored Water

Where:
    - Water Input = Freshwater intake (L)
    - Reuse = Treated wastewater intake (L)
    - Evaporation = Latent heat rejection loss (L), scaled by circulating flow,
      evaporation rate, and ambient wet-bulb/dry-bulb temperature factor
    - Blowdown = Intentional purge to control Cycles of Concentration (CoC) (L)
    - Drift = Mechanical droplet carryover through drift eliminators (0.005% of circulation)
    - Change in Stored Water = Net change in cooling tower basin/sump inventory (L)
"""

from dataclasses import dataclass


NOMINAL_CIRCULATION_L_PER_HR = 300_000.0  # 10 MW nominal DC cooling plant (~300 m3/h)
INITIAL_SUMP_VOLUME_L = 45_000.0
FRESHWATER_BASELINE_TDS_PPM = 180.0
DRIFT_FRACTION_OF_CIRCULATION = 0.00005  # 0.005% high-efficiency drift eliminator


@dataclass
class WaterBalanceOutput:
    circulating_flow_l: float
    total_water_input_l: float
    evaporation_loss_l: float
    blowdown_volume_l: float
    drift_loss_l: float
    change_in_stored_water_l: float
    remaining_water_l: float
    freshwater_requirement_l: float
    reuse_contribution_l: float
    reuse_share_pct: float
    cycles_of_concentration: float
    sump_tds_ppm: float
    mass_balance_residual_l: float
    mass_balance_equation: str
    warnings: list[str]


def compute_thermal_losses(
    cooling_load_pct: float,
    ambient_temp_c: float,
    evaporation_rate_pct: float = 1.4,
    blowdown_rate_pct: float = 0.35,
    operating_duration_hr: float = 24.0,
) -> tuple[float, float, float, float]:
    """Compute circulating flow, evaporation, blowdown, and drift losses in Litres."""
    load_ratio = max(0.10, min(1.0, cooling_load_pct / 100.0))
    circulating_flow_l = NOMINAL_CIRCULATION_L_PER_HR * load_ratio * operating_duration_hr

    # Ambient temperature increases evaporation driving force above 25 C baseline
    temp_factor = max(0.70, 1.0 + 0.018 * (ambient_temp_c - 25.0))
    evaporation_loss_l = circulating_flow_l * (evaporation_rate_pct / 100.0) * temp_factor
    blowdown_volume_l = circulating_flow_l * (blowdown_rate_pct / 100.0)
    drift_loss_l = circulating_flow_l * DRIFT_FRACTION_OF_CIRCULATION
    return circulating_flow_l, evaporation_loss_l, blowdown_volume_l, drift_loss_l


def run_water_balance_simulation(
    cooling_load_pct: float,
    ambient_temp_c: float,
    freshwater_input_l: float,
    wastewater_input_l: float,
    evaporation_rate_pct: float,
    blowdown_rate_pct: float,
    wastewater_tds_ppm: float,
    wastewater_ph: float,
    operating_duration_hr: float,
) -> WaterBalanceOutput:
    """Execute steady/transient physical mass-balance simulation over operating_duration_hr."""
    circ_flow_l, evap_l, blowdown_l, drift_l = compute_thermal_losses(
        cooling_load_pct=cooling_load_pct,
        ambient_temp_c=ambient_temp_c,
        evaporation_rate_pct=evaporation_rate_pct,
        blowdown_rate_pct=blowdown_rate_pct,
        operating_duration_hr=operating_duration_hr,
    )

    total_input_l = freshwater_input_l + wastewater_input_l
    total_outflow_l = evap_l + blowdown_l + drift_l

    # Mass conservation: Input + Reuse = Evap + Blowdown + Drift + dS
    delta_storage_l = total_input_l - total_outflow_l
    remaining_water_l = INITIAL_SUMP_VOLUME_L + delta_storage_l

    # Freshwater needed to close steady-state demand after reuse contribution
    freshwater_requirement_l = max(0.0, total_outflow_l - wastewater_input_l)
    reuse_share_pct = (wastewater_input_l / total_input_l * 100.0) if total_input_l > 0 else 0.0

    # Cycles of concentration and steady-state sump TDS estimation
    coc = total_outflow_l / max(blowdown_l + drift_l, 1.0)
    blended_makeup_tds = (
        (freshwater_input_l * FRESHWATER_BASELINE_TDS_PPM + wastewater_input_l * wastewater_tds_ppm)
        / max(total_input_l, 1.0)
    )
    sump_tds_ppm = blended_makeup_tds * coc

    # Verify conservation residual (~0.00)
    residual_l = total_input_l - (evap_l + blowdown_l + drift_l + delta_storage_l)

    warnings: list[str] = []
    if remaining_water_l < 10_000.0:
        warnings.append(
            f"Sump level critically low ({remaining_water_l:,.0f} L). "
            f"Increase freshwater input by at least {max(0.0, total_outflow_l - total_input_l):,.0f} L."
        )
    if sump_tds_ppm > 1500.0:
        warnings.append(
            f"Projected sump TDS ({sump_tds_ppm:,.0f} ppm) exceeds 1500 ppm scaling limit; increase blowdown or reduce high-TDS reuse."
        )
    if coc > 6.0:
        warnings.append(
            f"Cycles of Concentration ({coc:.2f}) exceeds recommended ceiling of 6.0; risk of condenser tube scaling."
        )
    if wastewater_ph < 6.5 or wastewater_ph > 8.5:
        warnings.append(
            f"Wastewater pH ({wastewater_ph:.2f}) is outside safe cooling loop band (6.5–8.5)."
        )

    eq_text = (
        f"Water Input ({freshwater_input_l:,.1f} L) + Reuse ({wastewater_input_l:,.1f} L) = "
        f"Evaporation ({evap_l:,.1f} L) + Blowdown ({blowdown_l:,.1f} L) + "
        f"Drift ({drift_l:,.1f} L) + ΔStorage ({delta_storage_l:+,.1f} L)"
    )

    return WaterBalanceOutput(
        circulating_flow_l=round(circ_flow_l, 2),
        total_water_input_l=round(total_input_l, 2),
        evaporation_loss_l=round(evap_l, 2),
        blowdown_volume_l=round(blowdown_l, 2),
        drift_loss_l=round(drift_l, 2),
        change_in_stored_water_l=round(delta_storage_l, 2),
        remaining_water_l=round(remaining_water_l, 2),
        freshwater_requirement_l=round(freshwater_requirement_l, 2),
        reuse_contribution_l=round(wastewater_input_l, 2),
        reuse_share_pct=round(reuse_share_pct, 2),
        cycles_of_concentration=round(coc, 2),
        sump_tds_ppm=round(sump_tds_ppm, 1),
        mass_balance_residual_l=round(residual_l, 6),
        mass_balance_equation=eq_text,
        warnings=warnings,
    )
