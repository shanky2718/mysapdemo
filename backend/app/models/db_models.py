"""SQLAlchemy ORM models matching the AquaOpt MySQL database schema."""

from datetime import date, datetime, timezone
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="operator")
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    simulation_runs: Mapped[list["SimulationRun"]] = relationship(back_populates="created_by")
    optimisation_results: Mapped[list["OptimisationResult"]] = relationship(back_populates="created_by")
    approvals: Mapped[list["OperatorApproval"]] = relationship(back_populates="operator")


class CoolingTowerReading(Base):
    __tablename__ = "cooling_tower_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False, index=True)
    tower_id: Mapped[str] = mapped_column(String(32), default="CT-01", nullable=False)
    load_percent: Mapped[float] = mapped_column(Float, nullable=False)
    ambient_temp_c: Mapped[float] = mapped_column(Float, nullable=False)
    wet_bulb_temp_c: Mapped[float] = mapped_column(Float, nullable=False, default=22.0)
    freshwater_input_l: Mapped[float] = mapped_column(Float, nullable=False)
    recycled_water_l: Mapped[float] = mapped_column(Float, nullable=False)
    evaporation_loss_l: Mapped[float] = mapped_column(Float, nullable=False)
    blowdown_volume_l: Mapped[float] = mapped_column(Float, nullable=False)
    drift_loss_l: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    sump_volume_l: Mapped[float] = mapped_column(Float, nullable=False, default=45000.0)
    operating_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    data_source: Mapped[str] = mapped_column(String(32), default="simulated", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class WaterQualityReading(Base):
    __tablename__ = "water_quality_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False, index=True)
    source_stream: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    ph: Mapped[float] = mapped_column(Float, nullable=False)
    tds_ppm: Mapped[float] = mapped_column(Float, nullable=False)
    ec_us_cm: Mapped[float] = mapped_column(Float, nullable=False)
    temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="within_limits")
    data_source: Mapped[str] = mapped_column(String(32), nullable=False, default="simulated")
    device_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class SimulationRun(Base):
    __tablename__ = "simulation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    cooling_load_pct: Mapped[float] = mapped_column(Float, nullable=False)
    ambient_temp_c: Mapped[float] = mapped_column(Float, nullable=False)
    freshwater_input_l: Mapped[float] = mapped_column(Float, nullable=False)
    wastewater_input_l: Mapped[float] = mapped_column(Float, nullable=False)
    evaporation_rate_pct: Mapped[float] = mapped_column(Float, nullable=False)
    blowdown_rate_pct: Mapped[float] = mapped_column(Float, nullable=False)
    wastewater_tds_ppm: Mapped[float] = mapped_column(Float, nullable=False)
    wastewater_ph: Mapped[float] = mapped_column(Float, nullable=False, default=7.2)
    operating_duration_hr: Mapped[float] = mapped_column(Float, nullable=False, default=24.0)
    total_water_input_l: Mapped[float] = mapped_column(Float, nullable=False)
    evaporation_loss_l: Mapped[float] = mapped_column(Float, nullable=False)
    blowdown_volume_l: Mapped[float] = mapped_column(Float, nullable=False)
    drift_loss_l: Mapped[float] = mapped_column(Float, nullable=False)
    remaining_water_l: Mapped[float] = mapped_column(Float, nullable=False)
    freshwater_requirement_l: Mapped[float] = mapped_column(Float, nullable=False)
    reuse_contribution_l: Mapped[float] = mapped_column(Float, nullable=False)
    cycles_of_concentration: Mapped[float] = mapped_column(Float, nullable=False)
    sump_tds_ppm: Mapped[float] = mapped_column(Float, nullable=False)
    mass_balance_residual_l: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    created_by: Mapped[User | None] = relationship(back_populates="simulation_runs")


class OptimisationResult(Base):
    __tablename__ = "optimisation_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recommendation_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    cooling_load_pct: Mapped[float] = mapped_column(Float, nullable=False)
    ambient_temp_c: Mapped[float] = mapped_column(Float, nullable=False)
    available_wastewater_l: Mapped[float] = mapped_column(Float, nullable=False)
    wastewater_tds_ppm: Mapped[float] = mapped_column(Float, nullable=False)
    wastewater_ph: Mapped[float] = mapped_column(Float, nullable=False)
    freshwater_price_inr_per_l: Mapped[float] = mapped_column(Float, nullable=False)
    treatment_cost_inr_per_l: Mapped[float] = mapped_column(Float, nullable=False)
    electricity_cost_inr_per_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    recommended_reuse_l: Mapped[float] = mapped_column(Float, nullable=False)
    recommended_freshwater_l: Mapped[float] = mapped_column(Float, nullable=False)
    recommended_blowdown_l: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_treatment_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_freshwater_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_electricity_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_total_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    water_quality_status: Mapped[str] = mapped_column(String(16), nullable=False)
    feasible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    solver_method: Mapped[str] = mapped_column(String(64), nullable=False)
    solver_status: Mapped[str] = mapped_column(String(128), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    fallback_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approval_status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending", index=True)
    data_label: Mapped[str] = mapped_column(String(64), nullable=False, default="SIMULATED DATA")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    created_by: Mapped[User | None] = relationship(back_populates="optimisation_results")
    approval_record: Mapped["OperatorApproval | None"] = relationship(
        back_populates="optimisation_result", uselist=False
    )


class ScenarioRun(Base):
    __tablename__ = "scenario_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scenario_name: Mapped[str] = mapped_column(String(120), nullable=False)
    scenario_type: Mapped[str] = mapped_column(String(64), nullable=False)
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    ambient_temp_c: Mapped[float] = mapped_column(Float, nullable=False)
    cooling_load_pct: Mapped[float] = mapped_column(Float, nullable=False)
    wastewater_tds_ppm: Mapped[float] = mapped_column(Float, nullable=False)
    freshwater_price_inr_per_l: Mapped[float] = mapped_column(Float, nullable=False)
    treatment_cost_inr_per_l: Mapped[float] = mapped_column(Float, nullable=False)
    available_wastewater_l: Mapped[float] = mapped_column(Float, nullable=False)
    water_balance_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    baseline_b1_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    baseline_b2_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    aquaopt_b3_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    operational_risks_json: Mapped[list] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class OperatorApproval(Base):
    __tablename__ = "operator_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    optimisation_result_id: Mapped[int] = mapped_column(
        ForeignKey("optimisation_results.id"), unique=True, nullable=False
    )
    decision: Mapped[str] = mapped_column(String(24), nullable=False)
    operator_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    operator_username: Mapped[str] = mapped_column(String(64), nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    fallback_plan_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    operational_plan_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    optimisation_result: Mapped[OptimisationResult] = relationship(back_populates="approval_record")
    operator: Mapped[User | None] = relationship(back_populates="approvals")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    username: Mapped[str] = mapped_column(String(64), nullable=False, default="system")
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    module: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(24), nullable=False, default="info")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False, index=True)


class DailyReport(Base):
    __tablename__ = "daily_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False)
    report_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    generated_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    total_water_consumption_l: Mapped[float] = mapped_column(Float, nullable=False)
    freshwater_usage_l: Mapped[float] = mapped_column(Float, nullable=False)
    recycled_water_usage_l: Mapped[float] = mapped_column(Float, nullable=False)
    evaporation_loss_l: Mapped[float] = mapped_column(Float, nullable=False)
    blowdown_volume_l: Mapped[float] = mapped_column(Float, nullable=False)
    avg_ph: Mapped[float] = mapped_column(Float, nullable=False)
    avg_tds_ppm: Mapped[float] = mapped_column(Float, nullable=False)
    avg_ec_us_cm: Mapped[float] = mapped_column(Float, nullable=False)
    avg_temp_c: Mapped[float] = mapped_column(Float, nullable=False)
    total_operating_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    optimisation_runs_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    approved_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rejected_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    setting_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    setting_value: Mapped[str] = mapped_column(String(255), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    category: Mapped[str] = mapped_column(String(48), nullable=False, default="general")
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    updated_by: Mapped[str] = mapped_column(String(64), nullable=False, default="system")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)
