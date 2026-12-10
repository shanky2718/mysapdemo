"""ESP32 Sensor Integration & Water Quality Limit Evaluator.

Supports future live hardware ingestion from ESP32 microcontrollers over HTTP
as well as manual/simulated laboratory readings (e.g., Tap Water vs Salted Water
experimental setup) while strictly tagging reading origin.
"""

from sqlalchemy.orm import Session
from app.models.db_models import SystemSetting


DEFAULT_WQ_LIMITS = {
    "ph_min": 6.5,
    "ph_max": 8.5,
    "tds_warning_ppm": 1100.0,
    "tds_critical_ppm": 1500.0,
    "ec_warning_us_cm": 1800.0,
    "ec_critical_us_cm": 2400.0,
    "temp_warning_c": 34.0,
    "temp_critical_c": 38.0,
}


def get_water_quality_limits(db: Session) -> dict[str, float]:
    """Load configurable water quality limits from system_settings table."""
    limits = dict(DEFAULT_WQ_LIMITS)
    rows = db.query(SystemSetting).filter(SystemSetting.category == "water_quality").all()
    for row in rows:
        if row.setting_key in limits:
            try:
                limits[row.setting_key] = float(row.setting_value)
            except ValueError:
                pass
    return limits


def classify_water_quality(
    ph: float,
    tds_ppm: float,
    ec_us_cm: float,
    temperature_c: float,
    limits: dict[str, float],
) -> str:
    """Return 'within_limits', 'warning', or 'critical' based on configured thresholds."""
    if (
        ph < limits["ph_min"] - 0.5
        or ph > limits["ph_max"] + 0.5
        or tds_ppm >= limits["tds_critical_ppm"]
        or ec_us_cm >= limits["ec_critical_us_cm"]
        or temperature_c >= limits["temp_critical_c"]
    ):
        return "critical"

    if (
        ph < limits["ph_min"]
        or ph > limits["ph_max"]
        or tds_ppm >= limits["tds_warning_ppm"]
        or ec_us_cm >= limits["ec_warning_us_cm"]
        or temperature_c >= limits["temp_warning_c"]
    ):
        return "warning"

    return "within_limits"


def get_esp32_architecture_info() -> dict:
    """Return ESP32 hardware integration specification and demo connection state."""
    return {
        "hardware_status": "Awaiting Physical ESP32 Connection (Demo Simulation Active)",
        "ingest_endpoint": "/api/sensors/esp32/ingest",
        "method": "POST",
        "required_header": "X-ESP32-Key (configured via ESP32_INGEST_KEY)",
        "supported_probes": ["Analog pH Sensor (BNC)", "TDS Probe (v1.0)", "EC Probe", "DS18B20 Temperature"],
        "experimental_setup": "Tap Water vs Salted Water Benchtop Comparison Rig",
        "sample_payload": {
            "device_id": "ESP32-LAB-01",
            "source_stream": "esp32_tap",
            "ph": 7.15,
            "tds": 210.0,
            "conductivity": 335.0,
            "temperature": 25.4,
            "reading_origin": "esp32_hardware",
        },
    }
