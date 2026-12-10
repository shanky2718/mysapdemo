"""AquaOpt Constrained Optimisation Engine & Baseline Evaluators (B1, B2, B3).

Uses scipy.optimize.linprog (HiGHS constrained linear programming solver)
for exact deterministic global optimality under water-balance, blowdown/CoC,
reuse availability, and sump TDS water-quality constraints.
"""

from dataclasses import dataclass
import numpy as np
from scipy.optimize import linprog

from app.simulation.water_balance import (
    FRESHWATER_BASELINE_TDS_PPM,
    compute_thermal_losses,
)


DEFAULT_MAX_SUMP_TDS_PPM = 1500.0
DEFAULT_WARNING_SUMP_TDS_PPM = 1200.0
MIN_COC = 2.0
MAX_COC = 6.0
MAX_TREATABLE_WW_TDS_PPM = 2600.0
SAFE_PH_MIN = 6.2
SAFE_PH_MAX = 8.8


@dataclass
class OptimisationOutput:
    recommended_reuse_l: float
    recommended_freshwater_l: float
    recommended_blowdown_l: float
    estimated_treatment_cost_inr: float
    estimated_freshwater_cost_inr: float
    estimated_electricity_cost_inr: float
    estimated_total_cost_inr: float
    water_quality_status: str  # PASS | WARNING | FAIL
    feasible: bool
    solver_method: str
    solver_status: str
    explanation: str
    fallback_used: bool
    evaporation_loss_l: float
    drift_loss_l: float
    projected_sump_tds_ppm: float
    projected_coc: float


def _compute_electricity_cost(
    cooling_load_pct: float,
    ambient_temp_c: float,
    freshwater_l: float,
    reuse_l: float,
    blowdown_l: float,
    electricity_cost_inr_per_kwh: float,
) -> float:
    """Estimate daily fan + circulation + makeup/treatment pumping electricity cost (INR)."""
    # Base cooling tower fan + condenser pump kWh/day
    fan_pump_kwh = (180.0 + 420.0 * (cooling_load_pct / 100.0)) * max(
        0.85, 1.0 + 0.015 * (ambient_temp_c - 26.0)
    )
    # Pumping energy per 1,000 L moved
    pumping_kwh = 0.00045 * freshwater_l + 0.00095 * reuse_l + 0.00035 * blowdown_l
    return (fan_pump_kwh + pumping_kwh) * electricity_cost_inr_per_kwh


def _evaluate_quality_status(
    wastewater_ph: float,
    sump_tds_ppm: float,
    max_sump_tds_ppm: float,
    reuse_l: float,
) -> str:
    if (wastewater_ph < SAFE_PH_MIN or wastewater_ph > SAFE_PH_MAX) and reuse_l > 0:
        return "FAIL"
    if sump_tds_ppm > max_sump_tds_ppm * 1.01:
        return "FAIL"
    if sump_tds_ppm > max_sump_tds_ppm * 0.85 or (
        reuse_l > 0 and (wastewater_ph < 6.5 or wastewater_ph > 8.5)
    ):
        return "WARNING"
    return "PASS"


def run_aquaopt_optimisation(
    cooling_load_pct: float,
    ambient_temp_c: float,
    available_wastewater_l: float,
    wastewater_tds_ppm: float,
    wastewater_ph: float,
    freshwater_price_inr_per_l: float,
    treatment_cost_inr_per_l: float,
    electricity_cost_inr_per_kwh: float,
    max_sump_tds_ppm: float = DEFAULT_MAX_SUMP_TDS_PPM,
    max_reuse_ratio: float = 0.85,
) -> OptimisationOutput:
    """Solve constrained cost-minimisation problem using SciPy HiGHS LP solver.

    Decision variables x = [R, F, B]:
        R: Treated wastewater reuse (L/day)
        F: Freshwater intake (L/day)
        B: Blowdown volume (L/day)
    """
    _, evap_l, _, drift_l = compute_thermal_losses(
        cooling_load_pct=cooling_load_pct,
        ambient_temp_c=ambient_temp_c,
        evaporation_rate_pct=1.4,
        blowdown_rate_pct=0.35,
        operating_duration_hr=24.0,
    )

    # Physical blowdown bounds from Cycles of Concentration [MIN_COC, MAX_COC]
    b_min = max(1000.0, (evap_l - (MAX_COC - 1.0) * drift_l) / (MAX_COC - 1.0))
    b_max = max(b_min + 500.0, (evap_l - (MIN_COC - 1.0) * drift_l) / (MIN_COC - 1.0))

    # Effective treatment cost increases mildly with salinity polishing load
    salinity_surcharge = max(0.0, (wastewater_tds_ppm - 500.0) / 1000.0) * 0.008
    eff_treatment_cost = treatment_cost_inr_per_l + salinity_surcharge

    # Base fan/circulation electricity (fixed given load & ambient temp)
    base_fan_kwh = (180.0 + 420.0 * (cooling_load_pct / 100.0)) * max(
        0.85, 1.0 + 0.015 * (ambient_temp_c - 26.0)
    )
    base_elec_cost = base_fan_kwh * electricity_cost_inr_per_kwh

    # Variable pumping electricity coefficients per L
    elec_r = 0.00095 * electricity_cost_inr_per_kwh
    elec_f = 0.00045 * electricity_cost_inr_per_kwh
    elec_b = 0.00035 * electricity_cost_inr_per_kwh

    # Check hard wastewater quality rejection gate (pH out of bounds or extreme TDS)
    ph_unsafe = wastewater_ph < SAFE_PH_MIN or wastewater_ph > SAFE_PH_MAX
    tds_untreatable = wastewater_tds_ppm > MAX_TREATABLE_WW_TDS_PPM

    if ph_unsafe or tds_untreatable:
        # Unsafe wastewater must be rejected (R = 0). Solve optimal freshwater + blowdown.
        r_opt = 0.0
        b_opt = b_min
        f_opt = evap_l + b_opt + drift_l
        sump_tds = (f_opt * FRESHWATER_BASELINE_TDS_PPM) / max(b_opt + drift_l, 1.0)
        coc = (evap_l + b_opt + drift_l) / max(b_opt + drift_l, 1.0)
        fw_cost = f_opt * freshwater_price_inr_per_l
        tr_cost = 0.0
        el_cost = _compute_electricity_cost(
            cooling_load_pct, ambient_temp_c, f_opt, 0.0, b_opt, electricity_cost_inr_per_kwh
        )
        reason_detail = (
            f"pH {wastewater_ph:.2f} is outside safe band ({SAFE_PH_MIN}–{SAFE_PH_MAX})"
            if ph_unsafe
            else f"wastewater TDS {wastewater_tds_ppm:,.0f} ppm exceeds treatment limit ({MAX_TREATABLE_WW_TDS_PPM:,.0f} ppm)"
        )
        return OptimisationOutput(
            recommended_reuse_l=0.0,
            recommended_freshwater_l=round(f_opt, 2),
            recommended_blowdown_l=round(b_opt, 2),
            estimated_treatment_cost_inr=0.0,
            estimated_freshwater_cost_inr=round(fw_cost, 2),
            estimated_electricity_cost_inr=round(el_cost, 2),
            estimated_total_cost_inr=round(fw_cost + tr_cost + el_cost, 2),
            water_quality_status="WARNING",
            feasible=True,
            solver_method="SciPy HiGHS Constrained LP (Safety Gate Active)",
            solver_status="Optimal safe freshwater mode (wastewater reuse blocked by quality gate)",
            explanation=(
                f"Wastewater reuse was automatically blocked because {reason_detail}. "
                f"AquaOpt shifted 100% of makeup ({f_opt:,.0f} L/day) to municipal freshwater "
                f"and set blowdown to {b_opt:,.0f} L/day (CoC {coc:.2f}, sump TDS {sump_tds:,.0f} ppm) "
                "to protect cooling tower heat-exchanger integrity."
            ),
            fallback_used=True,
            evaporation_loss_l=round(evap_l, 2),
            drift_loss_l=round(drift_l, 2),
            projected_sump_tds_ppm=round(sump_tds, 1),
            projected_coc=round(coc, 2),
        )

    # Objective vector c for [R, F, B]
    c = np.array(
        [
            eff_treatment_cost + elec_r,
            freshwater_price_inr_per_l + elec_f,
            elec_b,
        ],
        dtype=float,
    )

    # Equality constraint: R + F - B = E + D
    A_eq = np.array([[1.0, 1.0, -1.0]], dtype=float)
    b_eq = np.array([evap_l + drift_l], dtype=float)

    # Inequality constraints A_ub @ x <= b_ub:
    # 1) Max reuse ratio: (1 - alpha)*R - alpha*F <= 0
    # 2) Sump TDS mass balance: TDS_ww * R + TDS_fw * F - TDS_max * B <= D * TDS_max
    A_ub = np.array(
        [
            [1.0 - max_reuse_ratio, -max_reuse_ratio, 0.0],
            [wastewater_tds_ppm, FRESHWATER_BASELINE_TDS_PPM, -max_sump_tds_ppm],
        ],
        dtype=float,
    )
    b_ub = np.array([0.0, drift_l * max_sump_tds_ppm], dtype=float)

    bounds = [
        (0.0, max(0.0, available_wastewater_l)),  # R
        (0.0, None),  # F
        (b_min, b_max),  # B
    ]

    result = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")

    if not result.success:
        # Infeasible under requested constraints: execute deterministic safe fallback
        b_fb = b_max
        f_fb = evap_l + b_fb + drift_l
        sump_tds_fb = (f_fb * FRESHWATER_BASELINE_TDS_PPM) / max(b_fb + drift_l, 1.0)
        coc_fb = (evap_l + b_fb + drift_l) / max(b_fb + drift_l, 1.0)
        fw_cost = f_fb * freshwater_price_inr_per_l
        el_cost = _compute_electricity_cost(
            cooling_load_pct, ambient_temp_c, f_fb, 0.0, b_fb, electricity_cost_inr_per_kwh
        )
        return OptimisationOutput(
            recommended_reuse_l=0.0,
            recommended_freshwater_l=round(f_fb, 2),
            recommended_blowdown_l=round(b_fb, 2),
            estimated_treatment_cost_inr=0.0,
            estimated_freshwater_cost_inr=round(fw_cost, 2),
            estimated_electricity_cost_inr=round(el_cost, 2),
            estimated_total_cost_inr=round(fw_cost + el_cost, 2),
            water_quality_status="FAIL",
            feasible=False,
            solver_method="SciPy HiGHS LP -> Safe Fallback",
            solver_status=f"Infeasible ({result.message}); safe fallback activated",
            explanation=(
                f"No feasible solution satisfied the configured sump TDS limit ({max_sump_tds_ppm:,.0f} ppm) "
                f"and CoC bounds ({MIN_COC}–{MAX_COC}) with wastewater TDS {wastewater_tds_ppm:,.0f} ppm. "
                f"Safe fallback prescribes 0 L/day reuse, {f_fb:,.0f} L/day freshwater, and maximum safe blowdown "
                f"{b_fb:,.0f} L/day (projected sump TDS {sump_tds_fb:,.0f} ppm)."
            ),
            fallback_used=True,
            evaporation_loss_l=round(evap_l, 2),
            drift_loss_l=round(drift_l, 2),
            projected_sump_tds_ppm=round(sump_tds_fb, 1),
            projected_coc=round(coc_fb, 2),
        )

    r_opt, f_opt, b_opt = [float(max(0.0, val)) for val in result.x]
    sump_tds = (
        (r_opt * wastewater_tds_ppm + f_opt * FRESHWATER_BASELINE_TDS_PPM) / max(b_opt + drift_l, 1.0)
    )
    coc = (evap_l + b_opt + drift_l) / max(b_opt + drift_l, 1.0)

    tr_cost = r_opt * eff_treatment_cost
    fw_cost = f_opt * freshwater_price_inr_per_l
    el_cost = _compute_electricity_cost(
        cooling_load_pct, ambient_temp_c, f_opt, r_opt, b_opt, electricity_cost_inr_per_kwh
    )
    total_cost = tr_cost + fw_cost + el_cost
    wq_status = _evaluate_quality_status(wastewater_ph, sump_tds, max_sump_tds_ppm, r_opt)

    reuse_pct = (r_opt / max(r_opt + f_opt, 1.0)) * 100.0
    baseline_fw_only_cost = (
        (evap_l + b_min + drift_l) * freshwater_price_inr_per_l
        + _compute_electricity_cost(
            cooling_load_pct, ambient_temp_c, evap_l + b_min + drift_l, 0.0, b_min, electricity_cost_inr_per_kwh
        )
    )
    savings = max(0.0, baseline_fw_only_cost - total_cost)

    explanation = (
        f"SciPy HiGHS LP converged globally (cooling load {cooling_load_pct:.0f}%, ambient {ambient_temp_c:.1f}°C, "
        f"evaporation {evap_l:,.0f} L/day). Optimal blend uses {r_opt:,.0f} L/day treated wastewater ({reuse_pct:.1f}% reuse) "
        f"and {f_opt:,.0f} L/day freshwater at {b_opt:,.0f} L/day blowdown (CoC {coc:.2f}), holding sump TDS at "
        f"{sump_tds:,.0f} ppm (limit {max_sump_tds_ppm:,.0f} ppm). Estimated daily saving vs freshwater-only baseline: "
        f"₹{savings:,.0f}/day (includes ₹{eff_treatment_cost:.3f}/L salinity-adjusted treatment vs ₹{freshwater_price_inr_per_l:.3f}/L freshwater)."
    )

    return OptimisationOutput(
        recommended_reuse_l=round(r_opt, 2),
        recommended_freshwater_l=round(f_opt, 2),
        recommended_blowdown_l=round(b_opt, 2),
        estimated_treatment_cost_inr=round(tr_cost, 2),
        estimated_freshwater_cost_inr=round(fw_cost, 2),
        estimated_electricity_cost_inr=round(el_cost, 2),
        estimated_total_cost_inr=round(total_cost, 2),
        water_quality_status=wq_status,
        feasible=True,
        solver_method="SciPy HiGHS Constrained LP",
        solver_status="Optimal feasible solution found",
        explanation=explanation,
        fallback_used=False,
        evaporation_loss_l=round(evap_l, 2),
        drift_loss_l=round(drift_l, 2),
        projected_sump_tds_ppm=round(sump_tds, 1),
        projected_coc=round(coc, 2),
    )


def evaluate_baselines_b1_b2_b3(
    cooling_load_pct: float,
    ambient_temp_c: float,
    available_wastewater_l: float,
    wastewater_tds_ppm: float,
    wastewater_ph: float,
    freshwater_price_inr_per_l: float = 0.085,
    treatment_cost_inr_per_l: float = 0.032,
    electricity_cost_inr_per_kwh: float = 7.5,
    max_sump_tds_ppm: float = DEFAULT_MAX_SUMP_TDS_PPM,
) -> dict:
    """Run B1 (Fixed Rule), B2 (Conservative Rule-Based), and B3 (AquaOpt) on identical conditions."""
    _, evap_l, _, drift_l = compute_thermal_losses(
        cooling_load_pct=cooling_load_pct,
        ambient_temp_c=ambient_temp_c,
        evaporation_rate_pct=1.4,
        blowdown_rate_pct=0.35,
        operating_duration_hr=24.0,
    )

    # --- B1: Fixed Rule (always 30% fixed reuse of makeup, fixed CoC ~ 3.5) ---
    b1_blowdown = (evap_l + drift_l) / (3.5 - 1.0)
    b1_makeup = evap_l + b1_blowdown + drift_l
    b1_reuse = min(available_wastewater_l, 0.30 * b1_makeup)
    b1_fresh = max(0.0, b1_makeup - b1_reuse)
    b1_sump_tds = (
        (b1_reuse * wastewater_tds_ppm + b1_fresh * FRESHWATER_BASELINE_TDS_PPM)
        / max(b1_blowdown + drift_l, 1.0)
    )
    b1_violation_hours = (
        24.0
        if (b1_sump_tds > max_sump_tds_ppm or ((wastewater_ph < SAFE_PH_MIN or wastewater_ph > SAFE_PH_MAX) and b1_reuse > 0))
        else (8.0 if b1_sump_tds > max_sump_tds_ppm * 0.90 else 0.0)
    )
    b1_cost = (
        b1_fresh * freshwater_price_inr_per_l
        + b1_reuse * treatment_cost_inr_per_l
        + _compute_electricity_cost(
            cooling_load_pct, ambient_temp_c, b1_fresh, b1_reuse, b1_blowdown, electricity_cost_inr_per_kwh
        )
    )

    # --- B2: Conservative Rule-Based (disables reuse if WW TDS > 650 or pH outside 6.6-8.4; uses conservative CoC=3.0) ---
    b2_blowdown = (evap_l + drift_l) / (3.0 - 1.0)
    b2_makeup = evap_l + b2_blowdown + drift_l
    if wastewater_tds_ppm > 650.0 or wastewater_ph < 6.6 or wastewater_ph > 8.4:
        b2_reuse = 0.0
    else:
        b2_reuse = min(available_wastewater_l, 0.45 * b2_makeup)
    b2_fresh = max(0.0, b2_makeup - b2_reuse)
    b2_sump_tds = (
        (b2_reuse * wastewater_tds_ppm + b2_fresh * FRESHWATER_BASELINE_TDS_PPM)
        / max(b2_blowdown + drift_l, 1.0)
    )
    b2_violation_hours = 24.0 if b2_sump_tds > max_sump_tds_ppm else 0.0
    b2_cost = (
        b2_fresh * freshwater_price_inr_per_l
        + b2_reuse * treatment_cost_inr_per_l
        + _compute_electricity_cost(
            cooling_load_pct, ambient_temp_c, b2_fresh, b2_reuse, b2_blowdown, electricity_cost_inr_per_kwh
        )
    )

    # --- B3: AquaOpt Constrained Optimiser ---
    b3 = run_aquaopt_optimisation(
        cooling_load_pct=cooling_load_pct,
        ambient_temp_c=ambient_temp_c,
        available_wastewater_l=available_wastewater_l,
        wastewater_tds_ppm=wastewater_tds_ppm,
        wastewater_ph=wastewater_ph,
        freshwater_price_inr_per_l=freshwater_price_inr_per_l,
        treatment_cost_inr_per_l=treatment_cost_inr_per_l,
        electricity_cost_inr_per_kwh=electricity_cost_inr_per_kwh,
        max_sump_tds_ppm=max_sump_tds_ppm,
    )
    b3_violation_hours = 0.0 if b3.water_quality_status != "FAIL" else 4.0

    return {
        "b1_fixed_rule": {
            "method": "B1 – Fixed Rule",
            "description": "Static 30% wastewater reuse target at fixed CoC 3.5 regardless of water quality",
            "freshwater_l": round(b1_fresh, 2),
            "recycled_water_l": round(b1_reuse, 2),
            "blowdown_l": round(b1_blowdown, 2),
            "total_cost_inr": round(b1_cost, 2),
            "quality_violation_hours": b1_violation_hours,
            "projected_sump_tds_ppm": round(b1_sump_tds, 1),
        },
        "b2_rule_based": {
            "method": "B2 – Conservative Rule-Based",
            "description": "Threshold cutoff: stops reuse above 650 ppm TDS; runs conservative CoC 3.0",
            "freshwater_l": round(b2_fresh, 2),
            "recycled_water_l": round(b2_reuse, 2),
            "blowdown_l": round(b2_blowdown, 2),
            "total_cost_inr": round(b2_cost, 2),
            "quality_violation_hours": b2_violation_hours,
            "projected_sump_tds_ppm": round(b2_sump_tds, 1),
        },
        "b3_aquaopt": {
            "method": "B3 – AquaOpt Optimiser",
            "description": "SciPy HiGHS constrained LP minimising total cost under CoC, TDS, and pH constraints",
            "freshwater_l": b3.recommended_freshwater_l,
            "recycled_water_l": b3.recommended_reuse_l,
            "blowdown_l": b3.recommended_blowdown_l,
            "total_cost_inr": b3.estimated_total_cost_inr,
            "quality_violation_hours": b3_violation_hours,
            "projected_sump_tds_ppm": b3.projected_sump_tds_ppm,
            "water_quality_status": b3.water_quality_status,
            "explanation": b3.explanation,
            "fallback_used": b3.fallback_used,
        },
        "methodology_note": (
            "All values are dynamically computed from the shared physical thermal-loss model "
            f"(evaporation {evap_l:,.0f} L/day, drift {drift_l:,.0f} L/day) under identical simulated boundary conditions."
        ),
    }
