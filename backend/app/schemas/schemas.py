"""Pydantic schemas for request validation and API responses."""

from datetime import date, datetime
from typing import Any, Literal
from pydantic import BaseModel, Field


# --- Auth ---
class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)


class UserOut(BaseModel):
    id: int
    username: str
    full_name: str
    email: str
    role: str
    is_active: bool

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Dashboard ---
class DashboardKPIs(BaseModel):
    daily_freshwater_l: float
    recycled_water_l: float
    cooling_tower_load_pct: float
    evaporation_loss_l: float
    blowdown_volume_l: float
    estimated_operating_cost_inr: float
    reuse_share_pct: float
    last_updated: datetime
    data_label: str = "DEMO ENVIRONMENT | SIMULATED DATA"


class SystemHealthStatus(BaseModel):
    water_quality_status: str
    optimisation_engine_status: str
    database_status: str
    database_details: str
    sensor_connection_status: str
    sap_integration_status: str
    ml_engine_status: str


class DashboardResponse(BaseModel):
    kpis: DashboardKPIs
    water_consumption_series: list[dict[str, Any]]
    freshwater_vs_recycled_series: list[dict[str, Any]]
    cooling_load_series: list[dict[str, Any]]
    water_quality_series: list[dict[str, Any]]
    daily_cost_series: list[dict[str, Any]]
    water_distribution: list[dict[str, Any]]
    system_health: SystemHealthStatus
    recent_alerts: list[dict[str, Any]]


# --- Simulation ---
class SimulationRequest(BaseModel):
    cooling_load_pct: float = Field(75.0, ge=10.0, le=100.0)
    ambient_temp_c: float = Field(29.0, ge=5.0, le=50.0)
    freshwater_input_l: float = Field(52000.0, ge=0.0, le=500000.0)
    wastewater_input_l: float = Field(42000.0, ge=0.0, le=500000.0)
    evaporation_rate_pct: float = Field(1.4, ge=0.2, le=5.0)
    blowdown_rate_pct: float = Field(0.35, ge=0.05, le=3.0)
    wastewater_tds_ppm: float = Field(580.0, ge=50.0, le=5000.0)
    wastewater_ph: float = Field(7.3, ge=2.0, le=12.0)
    operating_duration_hr: float = Field(24.0, ge=1.0, le=168.0)
    notes: str | None = Field(None, max_length=500)


class SimulationResponse(BaseModel):
    id: int | None = None
    run_code: str
    cooling_load_pct: float
    ambient_temp_c: float
    freshwater_input_l: float
    wastewater_input_l: float
    evaporation_rate_pct: float
    blowdown_rate_pct: float
    wastewater_tds_ppm: float
    wastewater_ph: float
    operating_duration_hr: float
    circulating_flow_l: float
    total_water_input_l: float
    evaporation_loss_l: float
    blowdown_volume_l: float
    drift_loss_l: float
    remaining_water_l: float
    change_in_stored_water_l: float
    freshwater_requirement_l: float
    reuse_contribution_l: float
    reuse_share_pct: float
    cycles_of_concentration: float
    sump_tds_ppm: float
    mass_balance_residual_l: float
    mass_balance_equation: str
    warnings: list[str]
    data_label: str = "SIMULATED DATA"
    created_at: datetime | None = None


# --- Water Quality & ESP32 ---
class WaterQualityReadingCreate(BaseModel):
    source_stream: Literal["tower_sump", "treated_wastewater", "freshwater", "esp32_tap", "esp32_salted"]
    ph: float = Field(..., ge=0.0, le=14.0)
    tds_ppm: float = Field(..., ge=0.0, le=20000.0)
    ec_us_cm: float = Field(..., ge=0.0, le=40000.0)
    temperature_c: float = Field(..., ge=0.0, le=80.0)
    data_source: Literal["simulated", "manual", "esp32_hardware"] = "manual"
    device_id: str | None = Field("ESP32-LAB-01", max_length=64)
    notes: str | None = Field(None, max_length=255)


class ESP32IngestPayload(BaseModel):
    device_id: str = Field(..., min_length=2, max_length=64)
    source_stream: Literal["esp32_tap", "esp32_salted", "tower_sump", "treated_wastewater"] = "esp32_tap"
    ph: float = Field(..., ge=0.0, le=14.0)
    tds: float = Field(..., ge=0.0, le=20000.0)
    conductivity: float = Field(..., ge=0.0, le=40000.0)
    temperature: float = Field(..., ge=0.0, le=80.0)
    timestamp: datetime | None = None
    reading_origin: Literal["esp32_hardware", "simulated", "manual"] = "esp32_hardware"


class WaterQualityReadingOut(BaseModel):
    id: int
    timestamp: datetime
    source_stream: str
    ph: float
    tds_ppm: float
    ec_us_cm: float
    temperature_c: float
    status: str
    data_source: str
    device_id: str | None
    notes: str | None

    model_config = {"from_attributes": True}


class WaterQualityLimitsUpdate(BaseModel):
    ph_min: float = Field(6.5, ge=4.0, le=8.0)
    ph_max: float = Field(8.5, ge=7.0, le=11.0)
    tds_warning_ppm: float = Field(1100.0, ge=200.0, le=3000.0)
    tds_critical_ppm: float = Field(1500.0, ge=300.0, le=5000.0)
    ec_warning_us_cm: float = Field(1800.0, ge=300.0, le=5000.0)
    ec_critical_us_cm: float = Field(2400.0, ge=500.0, le=8000.0)
    temp_warning_c: float = Field(34.0, ge=20.0, le=45.0)
    temp_critical_c: float = Field(38.0, ge=25.0, le=55.0)


# --- Optimisation ---
class OptimisationRequest(BaseModel):
    cooling_load_pct: float = Field(78.0, ge=10.0, le=100.0)
    ambient_temp_c: float = Field(30.0, ge=5.0, le=50.0)
    available_wastewater_l: float = Field(55000.0, ge=0.0, le=300000.0)
    wastewater_tds_ppm: float = Field(560.0, ge=50.0, le=5000.0)
    wastewater_ph: float = Field(7.2, ge=2.0, le=12.0)
    freshwater_price_inr_per_l: float = Field(0.085, ge=0.005, le=2.0)
    treatment_cost_inr_per_l: float = Field(0.032, ge=0.001, le=2.0)
    electricity_cost_inr_per_kwh: float = Field(7.5, ge=1.0, le=25.0)
    max_sump_tds_ppm: float | None = Field(None, ge=500.0, le=3500.0)
    max_reuse_ratio: float = Field(0.85, ge=0.0, le=0.95)


class OptimisationResultOut(BaseModel):
    id: int
    recommendation_code: str
    cooling_load_pct: float
    ambient_temp_c: float
    available_wastewater_l: float
    wastewater_tds_ppm: float
    wastewater_ph: float
    freshwater_price_inr_per_l: float
    treatment_cost_inr_per_l: float
    electricity_cost_inr_per_kwh: float
    recommended_reuse_l: float
    recommended_freshwater_l: float
    recommended_blowdown_l: float
    estimated_treatment_cost_inr: float
    estimated_freshwater_cost_inr: float
    estimated_electricity_cost_inr: float
    estimated_total_cost_inr: float
    water_quality_status: str
    feasible: bool
    solver_method: str
    solver_status: str
    explanation: str
    fallback_used: bool
    approval_status: str
    data_label: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Baseline Comparison & Scenario Analysis ---
class BaselineCompareRequest(BaseModel):
    scenario_key: Literal["normal", "hot_high_load", "poor_wastewater"] = "normal"


class ScenarioExecuteRequest(BaseModel):
    scenario_name: str = Field("Custom Scenario", min_length=2, max_length=120)
    scenario_type: str = Field("CUSTOM", max_length=64)
    ambient_temp_c: float = Field(30.0, ge=5.0, le=50.0)
    cooling_load_pct: float = Field(78.0, ge=10.0, le=100.0)
    wastewater_tds_ppm: float = Field(560.0, ge=50.0, le=5000.0)
    wastewater_ph: float = Field(7.2, ge=2.0, le=12.0)
    freshwater_price_inr_per_l: float = Field(0.085, ge=0.005, le=2.0)
    treatment_cost_inr_per_l: float = Field(0.032, ge=0.001, le=2.0)
    available_wastewater_l: float = Field(55000.0, ge=0.0, le=300000.0)


# --- Operator Approval ---
class ApprovalActionRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    rejection_reason: str | None = Field(None, max_length=500)


# --- System Settings ---
class SettingUpdateItem(BaseModel):
    setting_key: str
    setting_value: str


class SettingsBulkUpdateRequest(BaseModel):
    settings: list[SettingUpdateItem]


# --- Reports ---
class ReportGenerateRequest(BaseModel):
    report_date: date | None = None
