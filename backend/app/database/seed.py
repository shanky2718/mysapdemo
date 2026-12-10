"""Initial realistic demonstration data seeding for AquaOpt MySQL database."""

from datetime import date, datetime, timedelta, timezone
import numpy as np
from sqlalchemy.orm import Session

from app.models.db_models import (
    ActivityLog,
    CoolingTowerReading,
    DailyReport,
    OperatorApproval,
    OptimisationResult,
    ScenarioRun,
    SimulationRun,
    SystemSetting,
    User,
    WaterQualityReading,
)
from app.optimisation.engine import evaluate_baselines_b1_b2_b3, run_aquaopt_optimisation
from app.services.auth import hash_password
from app.simulation.water_balance import run_water_balance_simulation


def seed_initial_data(db: Session) -> None:
    """Populate initial demo users, settings, time-series, and workflow records if empty."""
    if db.query(User).count() == 0:
        users = [
            User(
                username="admin",
                full_name="Dr. Arjun Nair (Plant Admin)",
                email="admin@aquaopt.local",
                role="admin",
                hashed_password=hash_password("AquaOpt@2026"),
                is_active=True,
            ),
            User(
                username="operator",
                full_name="Priya Sharma (Shift Operator)",
                email="operator@aquaopt.local",
                role="operator",
                hashed_password=hash_password("Operator@2026"),
                is_active=True,
            ),
        ]
        db.add_all(users)
        db.commit()

    if db.query(SystemSetting).count() == 0:
        default_settings = [
            ("ph_min", "6.5", "pH", "water_quality", "Minimum allowable cooling loop pH"),
            ("ph_max", "8.5", "pH", "water_quality", "Maximum allowable cooling loop pH"),
            ("tds_warning_ppm", "1100", "ppm", "water_quality", "Sump TDS warning threshold"),
            ("tds_critical_ppm", "1500", "ppm", "water_quality", "Sump TDS critical scaling ceiling"),
            ("ec_warning_us_cm", "1800", "uS/cm", "water_quality", "Electrical conductivity warning threshold"),
            ("ec_critical_us_cm", "2400", "uS/cm", "water_quality", "Electrical conductivity critical threshold"),
            ("temp_warning_c", "34.0", "C", "water_quality", "Loop water temperature warning threshold"),
            ("temp_critical_c", "38.0", "C", "water_quality", "Loop water temperature critical threshold"),
            ("freshwater_price_inr_per_l", "0.085", "INR/L", "economics", "Municipal freshwater tariff"),
            ("treatment_cost_inr_per_l", "0.032", "INR/L", "economics", "UF/RO wastewater polishing cost"),
            ("electricity_cost_inr_per_kwh", "7.50", "INR/kWh", "economics", "Industrial grid electricity tariff"),
            ("sap_btp_mode", "demo", "mode", "integrations", "SAP BTP connection state (Planned / Demo Mode)"),
            ("esp32_mode", "simulated", "mode", "integrations", "ESP32 telemetry source mode"),
        ]
        for k, v, u, cat, desc in default_settings:
            db.add(
                SystemSetting(
                    setting_key=k,
                    setting_value=v,
                    unit=u,
                    category=cat,
                    description=desc,
                    updated_by="system_seed",
                )
            )
        db.commit()

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    if db.query(CoolingTowerReading).count() == 0:
        rng = np.random.default_rng(2026)
        readings = []
        for day_offset in range(13, -1, -1):
            ts = now - timedelta(days=day_offset)
            load = float(np.clip(74.0 + 7.5 * np.sin(day_offset * 0.55) + rng.normal(0, 1.5), 55.0, 94.0))
            amb = float(np.clip(29.0 + 2.4 * np.cos(day_offset * 0.45) + rng.normal(0, 0.6), 22.0, 38.0))
            wb = round(amb - 6.2, 1)
            sim = run_water_balance_simulation(
                cooling_load_pct=load,
                ambient_temp_c=amb,
                freshwater_input_l=48_000.0 + float(rng.normal(0, 2200)),
                wastewater_input_l=43_000.0 + float(rng.normal(0, 1800)),
                evaporation_rate_pct=1.4,
                blowdown_rate_pct=0.35,
                wastewater_tds_ppm=560.0,
                wastewater_ph=7.3,
                operating_duration_hr=24.0,
            )
            fw = max(25_000.0, sim.freshwater_requirement_l * 0.55)
            rw = max(20_000.0, sim.evaporation_loss_l + sim.blowdown_volume_l + sim.drift_loss_l - fw)
            cost = fw * 0.085 + rw * 0.032 + (180 + 420 * load / 100.0) * 7.5
            readings.append(
                CoolingTowerReading(
                    timestamp=ts,
                    tower_id="CT-01",
                    load_percent=round(load, 1),
                    ambient_temp_c=round(amb, 1),
                    wet_bulb_temp_c=wb,
                    freshwater_input_l=round(fw, 1),
                    recycled_water_l=round(rw, 1),
                    evaporation_loss_l=sim.evaporation_loss_l,
                    blowdown_volume_l=sim.blowdown_volume_l,
                    drift_loss_l=sim.drift_loss_l,
                    sump_volume_l=45_000.0,
                    operating_cost_inr=round(cost, 2),
                    data_source="simulated",
                )
            )
        db.add_all(readings)
        db.commit()

    if db.query(WaterQualityReading).count() == 0:
        wq_entries = []
        rng = np.random.default_rng(101)
        for day_offset in range(13, -1, -1):
            ts = now - timedelta(days=day_offset)
            # Tower sump trend
            tds = float(840 + 75 * np.sin(day_offset * 0.5) + rng.normal(0, 25))
            wq_entries.append(
                WaterQualityReading(
                    timestamp=ts,
                    source_stream="tower_sump",
                    ph=round(float(7.35 + rng.normal(0, 0.12)), 2),
                    tds_ppm=round(tds, 1),
                    ec_us_cm=round(tds * 1.54, 1),
                    temperature_c=round(float(28.5 + rng.normal(0, 0.9)), 1),
                    status="within_limits" if tds < 1100 else "warning",
                    data_source="simulated",
                    device_id="SIM-TOWER-SUMP",
                    notes="Simulated cooling tower basin composite",
                )
            )
        # Benchtop ESP32 comparison: Tap Water vs Salted Water
        wq_entries.extend(
            [
                WaterQualityReading(
                    timestamp=now - timedelta(hours=2),
                    source_stream="esp32_tap",
                    ph=7.18,
                    tds_ppm=215.0,
                    ec_us_cm=342.0,
                    temperature_c=25.2,
                    status="within_limits",
                    data_source="simulated",
                    device_id="ESP32-LAB-TAP (Simulated)",
                    notes="Simulated ESP32 tap water baseline benchmark",
                ),
                WaterQualityReading(
                    timestamp=now - timedelta(hours=1),
                    source_stream="esp32_salted",
                    ph=7.62,
                    tds_ppm=1640.0,
                    ec_us_cm=2580.0,
                    temperature_c=25.6,
                    status="critical",
                    data_source="simulated",
                    device_id="ESP32-LAB-SALT (Simulated)",
                    notes="Simulated ESP32 salted water stress test (>1500 ppm critical)",
                ),
                WaterQualityReading(
                    timestamp=now - timedelta(minutes=30),
                    source_stream="treated_wastewater",
                    ph=7.25,
                    tds_ppm=565.0,
                    ec_us_cm=885.0,
                    temperature_c=26.8,
                    status="within_limits",
                    data_source="simulated",
                    device_id="SIM-STP-RO-OUT",
                    notes="Simulated tertiary treated wastewater feed",
                ),
            ]
        )
        db.add_all(wq_entries)
        db.commit()

    admin_user = db.query(User).filter(User.username == "admin").first()
    operator_user = db.query(User).filter(User.username == "operator").first()

    if db.query(SimulationRun).count() == 0:
        sim = run_water_balance_simulation(75.0, 29.5, 52000.0, 44000.0, 1.4, 0.35, 560.0, 7.25, 24.0)
        db.add(
            SimulationRun(
                run_code="SIM-DEMO-001",
                created_by_user_id=admin_user.id if admin_user else None,
                cooling_load_pct=75.0,
                ambient_temp_c=29.5,
                freshwater_input_l=52000.0,
                wastewater_input_l=44000.0,
                evaporation_rate_pct=1.4,
                blowdown_rate_pct=0.35,
                wastewater_tds_ppm=560.0,
                wastewater_ph=7.25,
                operating_duration_hr=24.0,
                total_water_input_l=sim.total_water_input_l,
                evaporation_loss_l=sim.evaporation_loss_l,
                blowdown_volume_l=sim.blowdown_volume_l,
                drift_loss_l=sim.drift_loss_l,
                remaining_water_l=sim.remaining_water_l,
                freshwater_requirement_l=sim.freshwater_requirement_l,
                reuse_contribution_l=sim.reuse_contribution_l,
                cycles_of_concentration=sim.cycles_of_concentration,
                sump_tds_ppm=sim.sump_tds_ppm,
                mass_balance_residual_l=sim.mass_balance_residual_l,
                notes="Initial baseline cooling tower balance demonstration run",
            )
        )
        db.commit()

    if db.query(OptimisationResult).count() == 0:
        opt1 = run_aquaopt_optimisation(76.0, 29.5, 55000.0, 560.0, 7.25, 0.085, 0.032, 7.5)
        rec1 = OptimisationResult(
            recommendation_code="OPT-2026-001",
            created_by_user_id=admin_user.id if admin_user else None,
            cooling_load_pct=76.0,
            ambient_temp_c=29.5,
            available_wastewater_l=55000.0,
            wastewater_tds_ppm=560.0,
            wastewater_ph=7.25,
            freshwater_price_inr_per_l=0.085,
            treatment_cost_inr_per_l=0.032,
            electricity_cost_inr_per_kwh=7.5,
            recommended_reuse_l=opt1.recommended_reuse_l,
            recommended_freshwater_l=opt1.recommended_freshwater_l,
            recommended_blowdown_l=opt1.recommended_blowdown_l,
            estimated_treatment_cost_inr=opt1.estimated_treatment_cost_inr,
            estimated_freshwater_cost_inr=opt1.estimated_freshwater_cost_inr,
            estimated_electricity_cost_inr=opt1.estimated_electricity_cost_inr,
            estimated_total_cost_inr=opt1.estimated_total_cost_inr,
            water_quality_status=opt1.water_quality_status,
            feasible=opt1.feasible,
            solver_method=opt1.solver_method,
            solver_status=opt1.solver_status,
            explanation=opt1.explanation,
            fallback_used=opt1.fallback_used,
            approval_status="approved",
            data_label="SIMULATED DATA",
        )
        opt2 = run_aquaopt_optimisation(84.0, 34.0, 52000.0, 690.0, 7.4, 0.085, 0.032, 7.5)
        rec2 = OptimisationResult(
            recommendation_code="OPT-2026-002",
            created_by_user_id=operator_user.id if operator_user else None,
            cooling_load_pct=84.0,
            ambient_temp_c=34.0,
            available_wastewater_l=52000.0,
            wastewater_tds_ppm=690.0,
            wastewater_ph=7.4,
            freshwater_price_inr_per_l=0.085,
            treatment_cost_inr_per_l=0.032,
            electricity_cost_inr_per_kwh=7.5,
            recommended_reuse_l=opt2.recommended_reuse_l,
            recommended_freshwater_l=opt2.recommended_freshwater_l,
            recommended_blowdown_l=opt2.recommended_blowdown_l,
            estimated_treatment_cost_inr=opt2.estimated_treatment_cost_inr,
            estimated_freshwater_cost_inr=opt2.estimated_freshwater_cost_inr,
            estimated_electricity_cost_inr=opt2.estimated_electricity_cost_inr,
            estimated_total_cost_inr=opt2.estimated_total_cost_inr,
            water_quality_status=opt2.water_quality_status,
            feasible=opt2.feasible,
            solver_method=opt2.solver_method,
            solver_status=opt2.solver_status,
            explanation=opt2.explanation,
            fallback_used=opt2.fallback_used,
            approval_status="pending",
            data_label="SIMULATED DATA",
        )
        db.add_all([rec1, rec2])
        db.commit()
        db.refresh(rec1)

        db.add(
            OperatorApproval(
                optimisation_result_id=rec1.id,
                decision="approved",
                operator_user_id=operator_user.id if operator_user else None,
                operator_username="operator",
                operational_plan_json={
                    "reuse_setpoint_l_day": rec1.recommended_reuse_l,
                    "freshwater_setpoint_l_day": rec1.recommended_freshwater_l,
                    "blowdown_setpoint_l_day": rec1.recommended_blowdown_l,
                    "note": "Simulated operational plan only — manual operator execution required",
                },
            )
        )
        db.commit()

    if db.query(ScenarioRun).count() == 0:
        wb = run_water_balance_simulation(76.0, 29.5, 42000.0, 50000.0, 1.4, 0.35, 560.0, 7.25, 24.0)
        cmp = evaluate_baselines_b1_b2_b3(76.0, 29.5, 55000.0, 560.0, 7.25)
        db.add(
            ScenarioRun(
                scenario_name="Normal Operation Baseline",
                scenario_type="NORMAL_OPERATION",
                created_by_user_id=admin_user.id if admin_user else None,
                ambient_temp_c=29.5,
                cooling_load_pct=76.0,
                wastewater_tds_ppm=560.0,
                freshwater_price_inr_per_l=0.085,
                treatment_cost_inr_per_l=0.032,
                available_wastewater_l=55000.0,
                water_balance_json={
                    "evaporation_loss_l": wb.evaporation_loss_l,
                    "blowdown_volume_l": wb.blowdown_volume_l,
                    "drift_loss_l": wb.drift_loss_l,
                    "sump_tds_ppm": wb.sump_tds_ppm,
                },
                baseline_b1_json=cmp["b1_fixed_rule"],
                baseline_b2_json=cmp["b2_rule_based"],
                aquaopt_b3_json=cmp["b3_aquaopt"],
                operational_risks_json=["Nominal thermal load; all quality indicators within configured limits."],
            )
        )
        db.commit()

    if db.query(DailyReport).count() == 0:
        from app.reports.generator import build_daily_report

        build_daily_report(db, date.today(), admin_user.id if admin_user else None)

    if db.query(ActivityLog).count() == 0:
        db.add_all(
            [
                ActivityLog(
                    username="system",
                    action="SYSTEM_SEEDED",
                    module="System",
                    details="Initialized AquaOpt demo environment with simulated 14-day cooling tower dataset.",
                    severity="info",
                ),
                ActivityLog(
                    username="operator",
                    action="RECOMMENDATION_APPROVED",
                    module="Operator Approval",
                    entity_type="OptimisationResult",
                    entity_id="OPT-2026-001",
                    details="Approved simulated operational plan OPT-2026-001 (human-in-the-loop sign-off).",
                    severity="info",
                ),
            ]
        )
        db.commit()
