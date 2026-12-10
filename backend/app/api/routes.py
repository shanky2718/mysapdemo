"""FastAPI route definitions for all AquaOpt operational modules."""

from datetime import date, datetime, timedelta, timezone
import uuid
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.connection import check_db_health, get_db
from app.integrations.esp32_sensor import (
    classify_water_quality,
    get_esp32_architecture_info,
    get_water_quality_limits,
)
from app.integrations.sap_btp import SAPBTPIntegrationService
from app.ml.forecaster import detect_anomalies, forecast_water_consumption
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
from app.reports.generator import build_daily_report, export_report_csv, export_report_pdf
from app.schemas.schemas import (
    ApprovalActionRequest,
    BaselineCompareRequest,
    DashboardResponse,
    ESP32IngestPayload,
    LoginRequest,
    OptimisationRequest,
    OptimisationResultOut,
    ReportGenerateRequest,
    ScenarioExecuteRequest,
    SettingsBulkUpdateRequest,
    SimulationRequest,
    SimulationResponse,
    TokenResponse,
    UserOut,
    WaterQualityLimitsUpdate,
    WaterQualityReadingCreate,
    WaterQualityReadingOut,
)
from app.services.audit import log_activity
from app.services.auth import create_access_token, get_current_user, require_roles, verify_password
from app.simulation.water_balance import run_water_balance_simulation

router = APIRouter(prefix="/api")
settings = get_settings()
sap_service = SAPBTPIntegrationService()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# Health & Authentication
# ---------------------------------------------------------------------------
@router.get("/health")
def health_check():
    db_status = check_db_health()
    return {
        "status": "ok" if db_status.get("connected") else "degraded",
        "app": settings.app_name,
        "environment": settings.app_env,
        "simulation_mode": settings.simulation_mode,
        "banner": "DEMO ENVIRONMENT | SIMULATED DATA",
        "database": db_status,
        "sap_btp": sap_service.get_connection_status(),
    }


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive")

    token = create_access_token({"sub": user.username, "role": user.role})
    log_activity(
        db,
        username=user.username,
        user_id=user.id,
        action="USER_LOGIN",
        module="Authentication",
        details=f"User {user.username} ({user.role}) signed into AquaOpt.",
    )
    db.commit()
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


# ---------------------------------------------------------------------------
# Executive Overview Dashboard & Live Monitoring
# ---------------------------------------------------------------------------
@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    ct_rows = db.query(CoolingTowerReading).order_by(CoolingTowerReading.timestamp.asc()).all()[-14:]
    wq_rows = (
        db.query(WaterQualityReading)
        .filter(WaterQualityReading.source_stream == "tower_sump")
        .order_by(WaterQualityReading.timestamp.asc())
        .all()[-14:]
    )
    if not wq_rows:
        wq_rows = db.query(WaterQualityReading).order_by(WaterQualityReading.timestamp.asc()).all()[-14:]

    latest_ct = ct_rows[-1] if ct_rows else None
    latest_wq = wq_rows[-1] if wq_rows else None

    fw = latest_ct.freshwater_input_l if latest_ct else 48500.0
    rw = latest_ct.recycled_water_l if latest_ct else 43200.0
    total_w = fw + rw

    kpis = {
        "daily_freshwater_l": round(fw, 1),
        "recycled_water_l": round(rw, 1),
        "cooling_tower_load_pct": round(latest_ct.load_percent, 1) if latest_ct else 76.0,
        "evaporation_loss_l": round(latest_ct.evaporation_loss_l, 1) if latest_ct else 76200.0,
        "blowdown_volume_l": round(latest_ct.blowdown_volume_l, 1) if latest_ct else 18900.0,
        "estimated_operating_cost_inr": round(latest_ct.operating_cost_inr, 2) if latest_ct else 9240.0,
        "reuse_share_pct": round((rw / total_w * 100.0) if total_w > 0 else 0.0, 1),
        "last_updated": latest_ct.timestamp if latest_ct else _utcnow(),
        "data_label": "DEMO ENVIRONMENT | SIMULATED DATA",
    }

    water_consumption_series = [
        {
            "date": r.timestamp.strftime("%d %b"),
            "total_l": round(r.freshwater_input_l + r.recycled_water_l, 0),
            "evaporation_l": round(r.evaporation_loss_l, 0),
            "blowdown_l": round(r.blowdown_volume_l, 0),
        }
        for r in ct_rows
    ]
    freshwater_vs_recycled_series = [
        {
            "date": r.timestamp.strftime("%d %b"),
            "freshwater_l": round(r.freshwater_input_l, 0),
            "recycled_l": round(r.recycled_water_l, 0),
        }
        for r in ct_rows
    ]
    cooling_load_series = [
        {
            "date": r.timestamp.strftime("%d %b"),
            "load_pct": round(r.load_percent, 1),
            "ambient_temp_c": round(r.ambient_temp_c, 1),
        }
        for r in ct_rows
    ]
    water_quality_series = [
        {
            "date": r.timestamp.strftime("%d %b"),
            "tds_ppm": round(r.tds_ppm, 1),
            "ph": round(r.ph, 2),
            "ec_us_cm": round(r.ec_us_cm, 1),
        }
        for r in wq_rows
    ]
    daily_cost_series = [
        {
            "date": r.timestamp.strftime("%d %b"),
            "cost_inr": round(r.operating_cost_inr, 0),
        }
        for r in ct_rows
    ]

    evap_v = latest_ct.evaporation_loss_l if latest_ct else 76200.0
    blow_v = latest_ct.blowdown_volume_l if latest_ct else 18900.0
    drift_v = latest_ct.drift_loss_l if latest_ct else 270.0
    water_distribution = [
        {"name": "Freshwater Input", "value": round(fw, 0), "color": "#0875C9"},
        {"name": "Recycled Wastewater", "value": round(rw, 0), "color": "#00B8A9"},
        {"name": "Evaporation Loss", "value": round(evap_v, 0), "color": "#E8A33B"},
        {"name": "Blowdown Purge", "value": round(blow_v + drift_v, 0), "color": "#172B3A"},
    ]

    db_health = check_db_health()
    wq_status_label = (
        "Within Configured Limits (Simulated)"
        if (latest_wq is None or latest_wq.status == "within_limits")
        else f"{latest_wq.status.replace('_', ' ').title()} (Simulated)"
    )

    recent_logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(6).all()
    alerts = [
        {
            "id": log.id,
            "action": log.action,
            "module": log.module,
            "details": log.details,
            "severity": log.severity,
            "created_at": log.created_at.isoformat(),
        }
        for log in recent_logs
    ]

    return DashboardResponse(
        kpis=kpis,
        water_consumption_series=water_consumption_series,
        freshwater_vs_recycled_series=freshwater_vs_recycled_series,
        cooling_load_series=cooling_load_series,
        water_quality_series=water_quality_series,
        daily_cost_series=daily_cost_series,
        water_distribution=water_distribution,
        system_health={
            "water_quality_status": wq_status_label,
            "optimisation_engine_status": "SciPy HiGHS Solver Ready",
            "database_status": "Connected" if db_health.get("connected") else "Disconnected",
            "database_details": f"MySQL {db_health.get('version', '8.4')}",
            "sensor_connection_status": "ESP32 Simulated / Manual Ready",
            "sap_integration_status": "SAP BTP integration: Planned / Demo Mode",
            "ml_engine_status": "Scikit-learn Ridge & IsolationForest Ready",
        },
        recent_alerts=alerts,
    )


@router.post("/dashboard/run-analysis")
def run_new_analysis(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Run a fresh simulated operating cycle + optimisation recommendation."""
    latest = db.query(CoolingTowerReading).order_by(CoolingTowerReading.timestamp.desc()).first()
    load = min(92.0, max(58.0, (latest.load_percent if latest else 75.0) + 1.8))
    amb = min(37.0, max(24.0, (latest.ambient_temp_c if latest else 29.5) + 0.4))

    opt = run_aquaopt_optimisation(
        cooling_load_pct=load,
        ambient_temp_c=amb,
        available_wastewater_l=56_000.0,
        wastewater_tds_ppm=575.0,
        wastewater_ph=7.3,
        freshwater_price_inr_per_l=0.085,
        treatment_cost_inr_per_l=0.032,
        electricity_cost_inr_per_kwh=7.5,
    )
    now = _utcnow()
    new_reading = CoolingTowerReading(
        timestamp=now,
        tower_id="CT-01",
        load_percent=round(load, 1),
        ambient_temp_c=round(amb, 1),
        wet_bulb_temp_c=round(amb - 6.0, 1),
        freshwater_input_l=opt.recommended_freshwater_l,
        recycled_water_l=opt.recommended_reuse_l,
        evaporation_loss_l=opt.evaporation_loss_l,
        blowdown_volume_l=opt.recommended_blowdown_l,
        drift_loss_l=opt.drift_loss_l,
        sump_volume_l=45_000.0,
        operating_cost_inr=opt.estimated_total_cost_inr,
        data_source="simulated",
    )
    db.add(new_reading)

    rec_code = f"OPT-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"
    opt_row = OptimisationResult(
        recommendation_code=rec_code,
        created_by_user_id=current_user.id,
        cooling_load_pct=round(load, 1),
        ambient_temp_c=round(amb, 1),
        available_wastewater_l=56_000.0,
        wastewater_tds_ppm=575.0,
        wastewater_ph=7.3,
        freshwater_price_inr_per_l=0.085,
        treatment_cost_inr_per_l=0.032,
        electricity_cost_inr_per_kwh=7.5,
        recommended_reuse_l=opt.recommended_reuse_l,
        recommended_freshwater_l=opt.recommended_freshwater_l,
        recommended_blowdown_l=opt.recommended_blowdown_l,
        estimated_treatment_cost_inr=opt.estimated_treatment_cost_inr,
        estimated_freshwater_cost_inr=opt.estimated_freshwater_cost_inr,
        estimated_electricity_cost_inr=opt.estimated_electricity_cost_inr,
        estimated_total_cost_inr=opt.estimated_total_cost_inr,
        water_quality_status=opt.water_quality_status,
        feasible=opt.feasible,
        solver_method=opt.solver_method,
        solver_status=opt.solver_status,
        explanation=opt.explanation,
        fallback_used=opt.fallback_used,
        approval_status="pending",
        data_label="SIMULATED DATA",
    )
    db.add(opt_row)
    log_activity(
        db,
        username=current_user.username,
        user_id=current_user.id,
        action="NEW_ANALYSIS_EXECUTED",
        module="Executive Overview",
        entity_type="OptimisationResult",
        entity_id=rec_code,
        details=f"Executed new plant analysis cycle; generated pending recommendation {rec_code}.",
    )
    db.commit()
    return {"message": "New simulated plant analysis complete", "recommendation_code": rec_code}


@router.get("/monitoring/live")
def get_live_monitoring(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    ct_rows = db.query(CoolingTowerReading).order_by(CoolingTowerReading.timestamp.desc()).limit(24).all()
    wq_rows = db.query(WaterQualityReading).order_by(WaterQualityReading.timestamp.desc()).limit(20).all()
    anomalies = detect_anomalies(ct_rows, wq_rows)
    return {
        "data_label": "DEMO ENVIRONMENT | SIMULATED TELEMETRY",
        "tower_readings": [
            {
                "id": r.id,
                "timestamp": r.timestamp.isoformat(),
                "tower_id": r.tower_id,
                "load_percent": r.load_percent,
                "ambient_temp_c": r.ambient_temp_c,
                "wet_bulb_temp_c": r.wet_bulb_temp_c,
                "freshwater_input_l": r.freshwater_input_l,
                "recycled_water_l": r.recycled_water_l,
                "evaporation_loss_l": r.evaporation_loss_l,
                "blowdown_volume_l": r.blowdown_volume_l,
                "drift_loss_l": r.drift_loss_l,
                "sump_volume_l": r.sump_volume_l,
                "operating_cost_inr": r.operating_cost_inr,
                "data_source": r.data_source,
            }
            for r in ct_rows
        ],
        "latest_water_quality": [WaterQualityReadingOut.model_validate(w) for w in wq_rows[:10]],
        "anomaly_report": anomalies,
    }


# ---------------------------------------------------------------------------
# Cooling Tower Physical Simulation
# ---------------------------------------------------------------------------
@router.post("/simulation/run", response_model=SimulationResponse)
def run_simulation(
    payload: SimulationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sim = run_water_balance_simulation(
        cooling_load_pct=payload.cooling_load_pct,
        ambient_temp_c=payload.ambient_temp_c,
        freshwater_input_l=payload.freshwater_input_l,
        wastewater_input_l=payload.wastewater_input_l,
        evaporation_rate_pct=payload.evaporation_rate_pct,
        blowdown_rate_pct=payload.blowdown_rate_pct,
        wastewater_tds_ppm=payload.wastewater_tds_ppm,
        wastewater_ph=payload.wastewater_ph,
        operating_duration_hr=payload.operating_duration_hr,
    )
    run_code = f"SIM-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"
    row = SimulationRun(
        run_code=run_code,
        created_by_user_id=current_user.id,
        cooling_load_pct=payload.cooling_load_pct,
        ambient_temp_c=payload.ambient_temp_c,
        freshwater_input_l=payload.freshwater_input_l,
        wastewater_input_l=payload.wastewater_input_l,
        evaporation_rate_pct=payload.evaporation_rate_pct,
        blowdown_rate_pct=payload.blowdown_rate_pct,
        wastewater_tds_ppm=payload.wastewater_tds_ppm,
        wastewater_ph=payload.wastewater_ph,
        operating_duration_hr=payload.operating_duration_hr,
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
        notes=payload.notes,
    )
    db.add(row)
    log_activity(
        db,
        username=current_user.username,
        user_id=current_user.id,
        action="SIMULATION_EXECUTED",
        module="Cooling Tower Simulation",
        entity_type="SimulationRun",
        entity_id=run_code,
        details=f"Executed water-balance simulation {run_code} (Load {payload.cooling_load_pct}%, Ambient {payload.ambient_temp_c}°C).",
    )
    db.commit()
    db.refresh(row)

    return SimulationResponse(
        id=row.id,
        run_code=run_code,
        cooling_load_pct=payload.cooling_load_pct,
        ambient_temp_c=payload.ambient_temp_c,
        freshwater_input_l=payload.freshwater_input_l,
        wastewater_input_l=payload.wastewater_input_l,
        evaporation_rate_pct=payload.evaporation_rate_pct,
        blowdown_rate_pct=payload.blowdown_rate_pct,
        wastewater_tds_ppm=payload.wastewater_tds_ppm,
        wastewater_ph=payload.wastewater_ph,
        operating_duration_hr=payload.operating_duration_hr,
        circulating_flow_l=sim.circulating_flow_l,
        total_water_input_l=sim.total_water_input_l,
        evaporation_loss_l=sim.evaporation_loss_l,
        blowdown_volume_l=sim.blowdown_volume_l,
        drift_loss_l=sim.drift_loss_l,
        remaining_water_l=sim.remaining_water_l,
        change_in_stored_water_l=sim.change_in_stored_water_l,
        freshwater_requirement_l=sim.freshwater_requirement_l,
        reuse_contribution_l=sim.reuse_contribution_l,
        reuse_share_pct=sim.reuse_share_pct,
        cycles_of_concentration=sim.cycles_of_concentration,
        sump_tds_ppm=sim.sump_tds_ppm,
        mass_balance_residual_l=sim.mass_balance_residual_l,
        mass_balance_equation=sim.mass_balance_equation,
        warnings=sim.warnings,
        created_at=row.created_at,
    )


@router.get("/simulation/history")
def list_simulations(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(SimulationRun).order_by(SimulationRun.created_at.desc()).limit(20).all()
    return [
        {
            "id": r.id,
            "run_code": r.run_code,
            "cooling_load_pct": r.cooling_load_pct,
            "ambient_temp_c": r.ambient_temp_c,
            "total_water_input_l": r.total_water_input_l,
            "evaporation_loss_l": r.evaporation_loss_l,
            "blowdown_volume_l": r.blowdown_volume_l,
            "remaining_water_l": r.remaining_water_l,
            "freshwater_requirement_l": r.freshwater_requirement_l,
            "reuse_contribution_l": r.reuse_contribution_l,
            "cycles_of_concentration": r.cycles_of_concentration,
            "sump_tds_ppm": r.sump_tds_ppm,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Water Quality & ESP32 Sensor Integration
# ---------------------------------------------------------------------------
@router.get("/water-quality/readings")
def get_water_quality_overview(
    source_stream: str | None = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    limits = get_water_quality_limits(db)
    query = db.query(WaterQualityReading)
    if source_stream:
        query = query.filter(WaterQualityReading.source_stream == source_stream)
    readings = query.order_by(WaterQualityReading.timestamp.desc()).limit(50).all()

    tap_latest = (
        db.query(WaterQualityReading)
        .filter(WaterQualityReading.source_stream == "esp32_tap")
        .order_by(WaterQualityReading.timestamp.desc())
        .first()
    )
    salted_latest = (
        db.query(WaterQualityReading)
        .filter(WaterQualityReading.source_stream == "esp32_salted")
        .order_by(WaterQualityReading.timestamp.desc())
        .first()
    )
    sump_latest = (
        db.query(WaterQualityReading)
        .filter(WaterQualityReading.source_stream == "tower_sump")
        .order_by(WaterQualityReading.timestamp.desc())
        .first()
    )

    return {
        "limits": limits,
        "readings": [WaterQualityReadingOut.model_validate(r) for r in readings],
        "current_sump": WaterQualityReadingOut.model_validate(sump_latest) if sump_latest else None,
        "esp32_comparison": {
            "tap_water": WaterQualityReadingOut.model_validate(tap_latest) if tap_latest else None,
            "salted_water": WaterQualityReadingOut.model_validate(salted_latest) if salted_latest else None,
        },
        "esp32_architecture": get_esp32_architecture_info(),
    }


@router.post("/water-quality/readings", response_model=WaterQualityReadingOut)
def create_water_quality_reading(
    payload: WaterQualityReadingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    limits = get_water_quality_limits(db)
    status_val = classify_water_quality(payload.ph, payload.tds_ppm, payload.ec_us_cm, payload.temperature_c, limits)
    row = WaterQualityReading(
        timestamp=_utcnow(),
        source_stream=payload.source_stream,
        ph=payload.ph,
        tds_ppm=payload.tds_ppm,
        ec_us_cm=payload.ec_us_cm,
        temperature_c=payload.temperature_c,
        status=status_val,
        data_source=payload.data_source,
        device_id=payload.device_id,
        notes=payload.notes,
    )
    db.add(row)
    log_activity(
        db,
        username=current_user.username,
        user_id=current_user.id,
        action="WATER_QUALITY_RECORDED",
        module="Water Quality",
        entity_type="WaterQualityReading",
        details=f"Logged {payload.data_source} reading for {payload.source_stream}: pH={payload.ph}, TDS={payload.tds_ppm} ppm ({status_val}).",
        severity="warning" if status_val == "warning" else ("critical" if status_val == "critical" else "info"),
    )
    db.commit()
    db.refresh(row)
    return WaterQualityReadingOut.model_validate(row)


@router.put("/water-quality/limits")
def update_water_quality_limits(
    payload: WaterQualityLimitsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "operator")),
):
    mapping = payload.model_dump()
    for key, val in mapping.items():
        setting = db.query(SystemSetting).filter(SystemSetting.setting_key == key).first()
        if setting:
            setting.setting_value = str(val)
            setting.updated_by = current_user.username
    log_activity(
        db,
        username=current_user.username,
        user_id=current_user.id,
        action="WQ_LIMITS_UPDATED",
        module="Water Quality",
        details=f"Updated water quality threshold limits (TDS critical={payload.tds_critical_ppm} ppm).",
    )
    db.commit()
    return {"message": "Water quality limits updated", "limits": get_water_quality_limits(db)}


@router.post("/sensors/esp32/ingest", response_model=WaterQualityReadingOut)
def ingest_esp32_sensor_reading(
    payload: ESP32IngestPayload,
    x_esp32_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Hardware-ready telemetry endpoint for ESP32 water-quality nodes."""
    if x_esp32_key != settings.esp32_ingest_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid ESP32 ingest key")

    limits = get_water_quality_limits(db)
    status_val = classify_water_quality(payload.ph, payload.tds, payload.conductivity, payload.temperature, limits)
    row = WaterQualityReading(
        timestamp=payload.timestamp.replace(tzinfo=None) if payload.timestamp else _utcnow(),
        source_stream=payload.source_stream,
        ph=payload.ph,
        tds_ppm=payload.tds,
        ec_us_cm=payload.conductivity,
        temperature_c=payload.temperature,
        status=status_val,
        data_source=payload.reading_origin,
        device_id=payload.device_id,
        notes=f"Ingested via ESP32 API ({payload.reading_origin})",
    )
    db.add(row)
    log_activity(
        db,
        username=payload.device_id,
        action="ESP32_TELEMETRY_INGESTED",
        module="ESP32 Sensor Integration",
        details=f"Device {payload.device_id} ({payload.reading_origin}) reported {payload.source_stream}: TDS={payload.tds} ppm, pH={payload.ph}.",
        severity="critical" if status_val == "critical" else "info",
    )
    db.commit()
    db.refresh(row)
    return WaterQualityReadingOut.model_validate(row)


# ---------------------------------------------------------------------------
# AquaOpt Constrained Optimisation Engine
# ---------------------------------------------------------------------------
@router.post("/optimisation/run", response_model=OptimisationResultOut)
def run_optimisation(
    payload: OptimisationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    limits = get_water_quality_limits(db)
    max_sump_tds = payload.max_sump_tds_ppm or limits["tds_critical_ppm"]

    opt = run_aquaopt_optimisation(
        cooling_load_pct=payload.cooling_load_pct,
        ambient_temp_c=payload.ambient_temp_c,
        available_wastewater_l=payload.available_wastewater_l,
        wastewater_tds_ppm=payload.wastewater_tds_ppm,
        wastewater_ph=payload.wastewater_ph,
        freshwater_price_inr_per_l=payload.freshwater_price_inr_per_l,
        treatment_cost_inr_per_l=payload.treatment_cost_inr_per_l,
        electricity_cost_inr_per_kwh=payload.electricity_cost_inr_per_kwh,
        max_sump_tds_ppm=max_sump_tds,
        max_reuse_ratio=payload.max_reuse_ratio,
    )

    rec_code = f"OPT-{_utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"
    row = OptimisationResult(
        recommendation_code=rec_code,
        created_by_user_id=current_user.id,
        cooling_load_pct=payload.cooling_load_pct,
        ambient_temp_c=payload.ambient_temp_c,
        available_wastewater_l=payload.available_wastewater_l,
        wastewater_tds_ppm=payload.wastewater_tds_ppm,
        wastewater_ph=payload.wastewater_ph,
        freshwater_price_inr_per_l=payload.freshwater_price_inr_per_l,
        treatment_cost_inr_per_l=payload.treatment_cost_inr_per_l,
        electricity_cost_inr_per_kwh=payload.electricity_cost_inr_per_kwh,
        recommended_reuse_l=opt.recommended_reuse_l,
        recommended_freshwater_l=opt.recommended_freshwater_l,
        recommended_blowdown_l=opt.recommended_blowdown_l,
        estimated_treatment_cost_inr=opt.estimated_treatment_cost_inr,
        estimated_freshwater_cost_inr=opt.estimated_freshwater_cost_inr,
        estimated_electricity_cost_inr=opt.estimated_electricity_cost_inr,
        estimated_total_cost_inr=opt.estimated_total_cost_inr,
        water_quality_status=opt.water_quality_status,
        feasible=opt.feasible,
        solver_method=opt.solver_method,
        solver_status=opt.solver_status,
        explanation=opt.explanation,
        fallback_used=opt.fallback_used,
        approval_status="pending",
        data_label="SIMULATED DATA",
    )
    db.add(row)
    log_activity(
        db,
        username=current_user.username,
        user_id=current_user.id,
        action="OPTIMISATION_EXECUTED",
        module="Optimisation Engine",
        entity_type="OptimisationResult",
        entity_id=rec_code,
        details=f"Computed optimisation {rec_code}: Reuse={opt.recommended_reuse_l:,.0f} L, FW={opt.recommended_freshwater_l:,.0f} L, Cost=₹{opt.estimated_total_cost_inr:,.0f}/day (Pending Approval).",
        severity="warning" if opt.fallback_used else "info",
    )
    db.commit()
    db.refresh(row)
    return OptimisationResultOut.model_validate(row)


@router.get("/optimisation/history", response_model=list[OptimisationResultOut])
def list_optimisations(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(OptimisationResult).order_by(OptimisationResult.created_at.desc()).limit(30).all()
    return [OptimisationResultOut.model_validate(r) for r in rows]


# ---------------------------------------------------------------------------
# Baseline Comparison (B1 vs B2 vs B3) & What-If Scenario Analysis
# ---------------------------------------------------------------------------
@router.post("/baselines/compare")
def compare_baselines(
    payload: BaselineCompareRequest,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    scenarios = {
        "normal": {
            "label": "Normal Operating Conditions",
            "cooling_load_pct": 75.0,
            "ambient_temp_c": 29.0,
            "available_wastewater_l": 55_000.0,
            "wastewater_tds_ppm": 550.0,
            "wastewater_ph": 7.3,
        },
        "hot_high_load": {
            "label": "Hot Weather & High Cooling Load",
            "cooling_load_pct": 94.0,
            "ambient_temp_c": 38.5,
            "available_wastewater_l": 65_000.0,
            "wastewater_tds_ppm": 620.0,
            "wastewater_ph": 7.4,
        },
        "poor_wastewater": {
            "label": "Poor Wastewater Quality",
            "cooling_load_pct": 78.0,
            "ambient_temp_c": 31.0,
            "available_wastewater_l": 55_000.0,
            "wastewater_tds_ppm": 1350.0,
            "wastewater_ph": 8.6,
        },
    }
    cfg = scenarios[payload.scenario_key]
    limits = get_water_quality_limits(db)
    comparison = evaluate_baselines_b1_b2_b3(
        cooling_load_pct=cfg["cooling_load_pct"],
        ambient_temp_c=cfg["ambient_temp_c"],
        available_wastewater_l=cfg["available_wastewater_l"],
        wastewater_tds_ppm=cfg["wastewater_tds_ppm"],
        wastewater_ph=cfg["wastewater_ph"],
        max_sump_tds_ppm=limits["tds_critical_ppm"],
    )
    return {
        "scenario_key": payload.scenario_key,
        "scenario_label": cfg["label"],
        "conditions": cfg,
        "data_label": "SIMULATED EXPERIMENTAL COMPARISON",
        **comparison,
    }


@router.post("/scenarios/execute")
def execute_scenario(
    payload: ScenarioExecuteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    limits = get_water_quality_limits(db)
    wb = run_water_balance_simulation(
        cooling_load_pct=payload.cooling_load_pct,
        ambient_temp_c=payload.ambient_temp_c,
        freshwater_input_l=45_000.0,
        wastewater_input_l=min(payload.available_wastewater_l, 45_000.0),
        evaporation_rate_pct=1.4,
        blowdown_rate_pct=0.35,
        wastewater_tds_ppm=payload.wastewater_tds_ppm,
        wastewater_ph=payload.wastewater_ph,
        operating_duration_hr=24.0,
    )
    cmp = evaluate_baselines_b1_b2_b3(
        cooling_load_pct=payload.cooling_load_pct,
        ambient_temp_c=payload.ambient_temp_c,
        available_wastewater_l=payload.available_wastewater_l,
        wastewater_tds_ppm=payload.wastewater_tds_ppm,
        wastewater_ph=payload.wastewater_ph,
        freshwater_price_inr_per_l=payload.freshwater_price_inr_per_l,
        treatment_cost_inr_per_l=payload.treatment_cost_inr_per_l,
        max_sump_tds_ppm=limits["tds_critical_ppm"],
    )

    risks: list[str] = []
    if payload.ambient_temp_c >= 36.0:
        risks.append(f"High ambient temperature ({payload.ambient_temp_c}°C) elevates evaporation losses to {wb.evaporation_loss_l:,.0f} L/day.")
    if payload.cooling_load_pct >= 88.0:
        risks.append(f"High IT thermal load ({payload.cooling_load_pct}%) increases fan & pumping power demand.")
    if payload.wastewater_tds_ppm >= 1000.0:
        risks.append(f"Elevated wastewater TDS ({payload.wastewater_tds_ppm:,.0f} ppm) tightens sump scaling margin.")
    if payload.wastewater_ph < 6.5 or payload.wastewater_ph > 8.5:
        risks.append(f"Wastewater pH ({payload.wastewater_ph:.2f}) breaches normal band; safety gate restricts reuse.")
    if payload.available_wastewater_l < 25_000.0:
        risks.append(f"Low reclaimed water availability ({payload.available_wastewater_l:,.0f} L/day) increases municipal freshwater dependency.")
    if not risks:
        risks.append("Operating envelope stable; no elevated thermal or water-chemistry risks detected.")

    wb_dict = {
        "evaporation_loss_l": wb.evaporation_loss_l,
        "blowdown_volume_l": wb.blowdown_volume_l,
        "drift_loss_l": wb.drift_loss_l,
        "freshwater_requirement_l": wb.freshwater_requirement_l,
        "cycles_of_concentration": wb.cycles_of_concentration,
        "sump_tds_ppm": wb.sump_tds_ppm,
        "mass_balance_equation": wb.mass_balance_equation,
    }

    row = ScenarioRun(
        scenario_name=payload.scenario_name,
        scenario_type=payload.scenario_type,
        created_by_user_id=current_user.id,
        ambient_temp_c=payload.ambient_temp_c,
        cooling_load_pct=payload.cooling_load_pct,
        wastewater_tds_ppm=payload.wastewater_tds_ppm,
        freshwater_price_inr_per_l=payload.freshwater_price_inr_per_l,
        treatment_cost_inr_per_l=payload.treatment_cost_inr_per_l,
        available_wastewater_l=payload.available_wastewater_l,
        water_balance_json=wb_dict,
        baseline_b1_json=cmp["b1_fixed_rule"],
        baseline_b2_json=cmp["b2_rule_based"],
        aquaopt_b3_json=cmp["b3_aquaopt"],
        operational_risks_json=risks,
    )
    db.add(row)
    log_activity(
        db,
        username=current_user.username,
        user_id=current_user.id,
        action="SCENARIO_EXECUTED",
        module="Scenario Analysis",
        details=f"Executed scenario '{payload.scenario_name}' ({payload.scenario_type}) at {payload.ambient_temp_c}°C / {payload.cooling_load_pct}% load.",
    )
    db.commit()
    db.refresh(row)

    return {
        "id": row.id,
        "scenario_name": row.scenario_name,
        "scenario_type": row.scenario_type,
        "data_label": "SIMULATED SCENARIO OUTPUT",
        "water_balance": wb_dict,
        "comparison": cmp,
        "operational_risks": risks,
        "created_at": row.created_at.isoformat(),
    }


@router.get("/scenarios/history")
def list_scenarios(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(ScenarioRun).order_by(ScenarioRun.created_at.desc()).limit(15).all()
    return [
        {
            "id": r.id,
            "scenario_name": r.scenario_name,
            "scenario_type": r.scenario_type,
            "ambient_temp_c": r.ambient_temp_c,
            "cooling_load_pct": r.cooling_load_pct,
            "wastewater_tds_ppm": r.wastewater_tds_ppm,
            "aquaopt_b3": r.aquaopt_b3_json,
            "operational_risks": r.operational_risks_json,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
# Human-in-the-Loop Operator Approval Workflow
# ---------------------------------------------------------------------------
@router.get("/approvals")
def list_approvals(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    opts = db.query(OptimisationResult).order_by(OptimisationResult.created_at.desc()).limit(30).all()
    items = []
    for o in opts:
        rec = o.approval_record
        items.append(
            {
                "id": o.id,
                "recommendation_code": o.recommendation_code,
                "created_at": o.created_at.isoformat(),
                "cooling_load_pct": o.cooling_load_pct,
                "ambient_temp_c": o.ambient_temp_c,
                "recommended_reuse_l": o.recommended_reuse_l,
                "recommended_freshwater_l": o.recommended_freshwater_l,
                "recommended_blowdown_l": o.recommended_blowdown_l,
                "water_quality_status": o.water_quality_status,
                "estimated_total_cost_inr": o.estimated_total_cost_inr,
                "approval_status": o.approval_status,
                "explanation": o.explanation,
                "decision_record": {
                    "decision": rec.decision,
                    "operator_username": rec.operator_username,
                    "rejection_reason": rec.rejection_reason,
                    "fallback_plan": rec.fallback_plan_json,
                    "operational_plan": rec.operational_plan_json,
                    "decided_at": rec.decided_at.isoformat(),
                }
                if rec
                else None,
            }
        )
    return {"items": items, "human_in_the_loop_notice": "Advisory only — no physical valve actuation is executed automatically."}


@router.post("/approvals/{opt_id}/decide")
def decide_approval(
    opt_id: int,
    payload: ApprovalActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin", "operator")),
):
    opt = db.query(OptimisationResult).filter(OptimisationResult.id == opt_id).first()
    if not opt:
        raise HTTPException(status_code=404, detail="Optimisation recommendation not found")
    if opt.approval_status != "pending":
        raise HTTPException(status_code=400, detail=f"Recommendation already {opt.approval_status}")

    if payload.decision == "rejected" and not (payload.rejection_reason and payload.rejection_reason.strip()):
        raise HTTPException(status_code=400, detail="A rejection reason is required when rejecting a recommendation")

    fallback_plan = None
    operational_plan = None

    if payload.decision == "approved":
        opt.approval_status = "approved"
        operational_plan = {
            "status": "ACTIVE_SIMULATED_PLAN",
            "reuse_setpoint_l_day": opt.recommended_reuse_l,
            "freshwater_setpoint_l_day": opt.recommended_freshwater_l,
            "blowdown_setpoint_l_day": opt.recommended_blowdown_l,
            "estimated_cost_inr_day": opt.estimated_total_cost_inr,
            "execution_mode": "Operator Manual Execution Required (No Auto-Actuation)",
        }
        action_name = "RECOMMENDATION_APPROVED"
        detail_msg = f"Operator {current_user.username} approved {opt.recommendation_code}."
        severity = "info"
    else:
        opt.approval_status = "rejected"
        # Activate safe conservative rule-based B2 fallback
        cmp = evaluate_baselines_b1_b2_b3(
            cooling_load_pct=opt.cooling_load_pct,
            ambient_temp_c=opt.ambient_temp_c,
            available_wastewater_l=opt.available_wastewater_l,
            wastewater_tds_ppm=opt.wastewater_tds_ppm,
            wastewater_ph=opt.wastewater_ph,
            freshwater_price_inr_per_l=opt.freshwater_price_inr_per_l,
            treatment_cost_inr_per_l=opt.treatment_cost_inr_per_l,
            electricity_cost_inr_per_kwh=opt.electricity_cost_inr_per_kwh,
        )
        b2 = cmp["b2_rule_based"]
        fallback_plan = {
            "mode": "SAFE_RULE_BASED_FALLBACK (B2)",
            "freshwater_l_day": b2["freshwater_l"],
            "recycled_water_l_day": b2["recycled_water_l"],
            "blowdown_l_day": b2["blowdown_l"],
            "estimated_cost_inr_day": b2["total_cost_inr"],
            "projected_sump_tds_ppm": b2["projected_sump_tds_ppm"],
            "reason": payload.rejection_reason.strip(),
        }
        action_name = "RECOMMENDATION_REJECTED_FALLBACK_ACTIVE"
        detail_msg = (
            f"Operator {current_user.username} rejected {opt.recommendation_code} "
            f"(Reason: {payload.rejection_reason.strip()}). Safe rule-based fallback activated."
        )
        severity = "warning"

    sap_envelope = sap_service.build_approval_sync_envelope(
        recommendation_code=opt.recommendation_code,
        decision=payload.decision,
        operator_username=current_user.username,
        estimated_cost_inr=opt.estimated_total_cost_inr,
        reuse_l=opt.recommended_reuse_l,
        freshwater_l=opt.recommended_freshwater_l,
    )

    approval_record = OperatorApproval(
        optimisation_result_id=opt.id,
        decision=payload.decision,
        operator_user_id=current_user.id,
        operator_username=current_user.username,
        rejection_reason=payload.rejection_reason.strip() if payload.rejection_reason else None,
        fallback_plan_json=fallback_plan,
        operational_plan_json=operational_plan,
    )
    db.add(approval_record)
    log_activity(
        db,
        username=current_user.username,
        user_id=current_user.id,
        action=action_name,
        module="Operator Approval",
        entity_type="OptimisationResult",
        entity_id=opt.recommendation_code,
        details=detail_msg,
        severity=severity,
    )
    db.commit()
    db.refresh(approval_record)

    return {
        "recommendation_code": opt.recommendation_code,
        "decision": payload.decision,
        "operator": current_user.username,
        "decided_at": approval_record.decided_at.isoformat(),
        "operational_plan": operational_plan,
        "fallback_plan": fallback_plan,
        "sap_btp_staged_event": sap_envelope,
    }


# ---------------------------------------------------------------------------
# Reports & Analytics (Daily Aggregation + PDF / CSV Export)
# ---------------------------------------------------------------------------
@router.get("/reports")
def list_reports(
    start_date: date | None = Query(None),
    end_date: date | None = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(DailyReport)
    if start_date:
        query = query.filter(DailyReport.report_date >= start_date)
    if end_date:
        query = query.filter(DailyReport.report_date <= end_date)
    rows = query.order_by(DailyReport.created_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "report_code": r.report_code,
            "report_date": r.report_date.isoformat(),
            "total_water_consumption_l": r.total_water_consumption_l,
            "freshwater_usage_l": r.freshwater_usage_l,
            "recycled_water_usage_l": r.recycled_water_usage_l,
            "evaporation_loss_l": r.evaporation_loss_l,
            "blowdown_volume_l": r.blowdown_volume_l,
            "avg_ph": r.avg_ph,
            "avg_tds_ppm": r.avg_tds_ppm,
            "avg_ec_us_cm": r.avg_ec_us_cm,
            "avg_temp_c": r.avg_temp_c,
            "total_operating_cost_inr": r.total_operating_cost_inr,
            "optimisation_runs_count": r.optimisation_runs_count,
            "approved_count": r.approved_count,
            "rejected_count": r.rejected_count,
            "summary_json": r.summary_json,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/reports/generate")
def generate_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    target = payload.report_date or date.today()
    report = build_daily_report(db, target, current_user.id)
    log_activity(
        db,
        username=current_user.username,
        user_id=current_user.id,
        action="REPORT_GENERATED",
        module="Reports & Analytics",
        entity_type="DailyReport",
        entity_id=report.report_code,
        details=f"Generated daily report {report.report_code} for {target.isoformat()}.",
    )
    db.commit()
    return {"id": report.id, "report_code": report.report_code, "report_date": report.report_date.isoformat()}


@router.get("/reports/{report_id}/export/csv")
def download_report_csv(
    report_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    report = db.query(DailyReport).filter(DailyReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    data = export_report_csv(report)
    return Response(
        content=data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{report.report_code}.csv"'},
    )


@router.get("/reports/{report_id}/export/pdf")
def download_report_pdf(
    report_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    report = db.query(DailyReport).filter(DailyReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    data = export_report_pdf(report)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{report.report_code}.pdf"'},
    )


# ---------------------------------------------------------------------------
# Machine Learning Forecasting & Anomaly Detection
# ---------------------------------------------------------------------------
@router.get("/ml/insights")
def get_ml_insights(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    ct_rows = db.query(CoolingTowerReading).order_by(CoolingTowerReading.timestamp.asc()).all()
    wq_rows = db.query(WaterQualityReading).order_by(WaterQualityReading.timestamp.asc()).all()
    return {
        "forecast": forecast_water_consumption(ct_rows, horizon_days=7),
        "anomalies": detect_anomalies(ct_rows, wq_rows),
    }


# ---------------------------------------------------------------------------
# System Settings, Audit Logs, SAP BTP & Guided Demo Mode
# ---------------------------------------------------------------------------
@router.get("/settings")
def get_system_settings(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(SystemSetting).order_by(SystemSetting.category, SystemSetting.setting_key).all()
    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(40).all()
    return {
        "settings": [
            {
                "setting_key": s.setting_key,
                "setting_value": s.setting_value,
                "unit": s.unit,
                "category": s.category,
                "description": s.description,
                "updated_by": s.updated_by,
                "updated_at": s.updated_at.isoformat(),
            }
            for s in rows
        ],
        "sap_btp": sap_service.get_connection_status(),
        "esp32": get_esp32_architecture_info(),
        "activity_logs": [
            {
                "id": l.id,
                "username": l.username,
                "action": l.action,
                "module": l.module,
                "entity_type": l.entity_type,
                "entity_id": l.entity_id,
                "details": l.details,
                "severity": l.severity,
                "created_at": l.created_at.isoformat(),
            }
            for l in logs
        ],
    }


@router.put("/settings")
def update_system_settings(
    payload: SettingsBulkUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("admin")),
):
    updated_keys = []
    for item in payload.settings:
        row = db.query(SystemSetting).filter(SystemSetting.setting_key == item.setting_key).first()
        if row:
            row.setting_value = item.setting_value
            row.updated_by = current_user.username
            updated_keys.append(item.setting_key)
    log_activity(
        db,
        username=current_user.username,
        user_id=current_user.id,
        action="SETTINGS_UPDATED",
        module="System Settings",
        details=f"Admin updated settings: {', '.join(updated_keys)}.",
    )
    db.commit()
    return {"message": "System settings updated", "updated_keys": updated_keys}


@router.post("/demo/activate")
def activate_guided_demo_mode(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Populate a fresh high-load peak summer demonstration workflow across all modules."""
    sim = run_water_balance_simulation(88.0, 35.5, 48_000.0, 54_000.0, 1.45, 0.35, 610.0, 7.35, 24.0)
    now = _utcnow()
    sim_code = f"SIM-DEMO-{uuid.uuid4().hex[:4].upper()}"
    db.add(
        SimulationRun(
            run_code=sim_code,
            created_by_user_id=current_user.id,
            cooling_load_pct=88.0,
            ambient_temp_c=35.5,
            freshwater_input_l=48_000.0,
            wastewater_input_l=54_000.0,
            evaporation_rate_pct=1.45,
            blowdown_rate_pct=0.35,
            wastewater_tds_ppm=610.0,
            wastewater_ph=7.35,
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
            notes="Guided Demo Mode: Peak Afternoon Cooling Load",
        )
    )

    opt = run_aquaopt_optimisation(88.0, 35.5, 58_000.0, 610.0, 7.35, 0.085, 0.032, 7.5)
    opt_code = f"OPT-DEMO-{uuid.uuid4().hex[:4].upper()}"
    db.add(
        OptimisationResult(
            recommendation_code=opt_code,
            created_by_user_id=current_user.id,
            cooling_load_pct=88.0,
            ambient_temp_c=35.5,
            available_wastewater_l=58_000.0,
            wastewater_tds_ppm=610.0,
            wastewater_ph=7.35,
            freshwater_price_inr_per_l=0.085,
            treatment_cost_inr_per_l=0.032,
            electricity_cost_inr_per_kwh=7.5,
            recommended_reuse_l=opt.recommended_reuse_l,
            recommended_freshwater_l=opt.recommended_freshwater_l,
            recommended_blowdown_l=opt.recommended_blowdown_l,
            estimated_treatment_cost_inr=opt.estimated_treatment_cost_inr,
            estimated_freshwater_cost_inr=opt.estimated_freshwater_cost_inr,
            estimated_electricity_cost_inr=opt.estimated_electricity_cost_inr,
            estimated_total_cost_inr=opt.estimated_total_cost_inr,
            water_quality_status=opt.water_quality_status,
            feasible=opt.feasible,
            solver_method=opt.solver_method,
            solver_status=opt.solver_status,
            explanation=opt.explanation,
            fallback_used=opt.fallback_used,
            approval_status="pending",
            data_label="SIMULATED DATA",
        )
    )

    log_activity(
        db,
        username=current_user.username,
        user_id=current_user.id,
        action="DEMO_MODE_ACTIVATED",
        module="Guided Demo",
        entity_id=opt_code,
        details=f"Activated Peak Summer Demo Scenario ({sim_code}, {opt_code} queued for operator approval).",
    )
    db.commit()

    return {
        "message": "Guided Demo Mode scenario populated",
        "simulation_code": sim_code,
        "optimisation_code": opt_code,
        "walkthrough_steps": [
            "1. Inspect KPIs & system health on Executive Overview.",
            "2. Explore Cooling Tower Simulation mass balance (88% load, 35.5°C).",
            "3. Inspect Water Quality & ESP32 Tap vs Salted benchtop comparison.",
            "4. Review SciPy optimisation result & B1/B2/B3 comparison.",
            "5. Approve or reject the pending recommendation in Operator Approval.",
            "6. Export branded PDF/CSV report in Reports & Analytics.",
        ],
    }
