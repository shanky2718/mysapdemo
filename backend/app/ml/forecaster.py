"""Modular Scikit-learn Forecasting & Anomaly Detection Engine.

Uses:
- Ridge Regression with cyclical/trend features for short-horizon water demand forecasting.
- IsolationForest for multivariate anomaly detection on water quality & consumption streams.

If insufficient historical database records exist (< 10 rows), clearly labeled
synthetic training data is generated to keep demonstration outputs transparent.
No production-level accuracy claims are made.
"""

from datetime import datetime, timedelta, timezone
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from app.models.db_models import CoolingTowerReading, WaterQualityReading


def forecast_water_consumption(readings: list[CoolingTowerReading], horizon_days: int = 7) -> dict:
    """Forecast daily water consumption (freshwater + recycled) using Scikit-learn Ridge."""
    using_synthetic = len(readings) < 10

    if using_synthetic:
        rng = np.random.default_rng(42)
        base_date = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=14)
        hist_dates = [base_date + timedelta(days=i) for i in range(14)]
        hist_load = 72.0 + 6.0 * np.sin(np.linspace(0, 2 * np.pi, 14)) + rng.normal(0, 1.8, 14)
        hist_temp = 28.5 + 2.2 * np.cos(np.linspace(0, 2 * np.pi, 14)) + rng.normal(0, 0.7, 14)
        hist_total = 88000.0 + 520.0 * (hist_load - 70.0) + 1100.0 * (hist_temp - 28.0) + rng.normal(0, 1200, 14)
        data_origin = "SYNTHETIC_BASELINE_DATA (insufficient live history)"
    else:
        ordered = sorted(readings, key=lambda r: r.timestamp)[-30:]
        hist_dates = [r.timestamp for r in ordered]
        hist_load = np.array([r.load_percent for r in ordered], dtype=float)
        hist_temp = np.array([r.ambient_temp_c for r in ordered], dtype=float)
        hist_total = np.array([r.freshwater_input_l + r.recycled_water_l for r in ordered], dtype=float)
        data_origin = "SIMULATED_DB_HISTORY"

    n = len(hist_total)
    idx = np.arange(n, dtype=float)
    X = np.column_stack(
        [
            idx,
            hist_load,
            hist_temp,
            np.sin(2.0 * np.pi * idx / 7.0),
            np.cos(2.0 * np.pi * idx / 7.0),
        ]
    )

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    model = Ridge(alpha=1.5)
    model.fit(X_scaled, hist_total)

    residual_std = float(np.std(hist_total - model.predict(X_scaled))) if n > 2 else 2500.0

    historical_series = [
        {
            "date": dt.strftime("%Y-%m-%d %H:%M") if not using_synthetic else dt.strftime("%Y-%m-%d"),
            "actual_consumption_l": round(float(val), 1),
            "load_pct": round(float(ld), 1),
            "ambient_temp_c": round(float(tp), 1),
            "is_synthetic": using_synthetic,
        }
        for dt, val, ld, tp in zip(hist_dates, hist_total, hist_load, hist_temp)
    ]

    last_date = hist_dates[-1]
    mean_load = float(np.mean(hist_load[-5:]))
    mean_temp = float(np.mean(hist_temp[-5:]))

    forecast_series = []
    for step in range(1, horizon_days + 1):
        f_idx = n - 1 + step
        proj_load = mean_load + 2.5 * np.sin(2.0 * np.pi * step / 7.0)
        proj_temp = mean_temp + 0.8 * np.cos(2.0 * np.pi * step / 7.0)
        X_future = np.array(
            [
                [
                    f_idx,
                    proj_load,
                    proj_temp,
                    np.sin(2.0 * np.pi * f_idx / 7.0),
                    np.cos(2.0 * np.pi * f_idx / 7.0),
                ]
            ]
        )
        pred = float(model.predict(scaler.transform(X_future))[0])
        pred = max(25_000.0, pred)
        f_date = last_date + timedelta(days=step)
        forecast_series.append(
            {
                "date": f_date.strftime("%Y-%m-%d"),
                "forecast_consumption_l": round(pred, 1),
                "lower_band_l": round(max(20_000.0, pred - 1.64 * residual_std), 1),
                "upper_band_l": round(pred + 1.64 * residual_std, 1),
                "assumed_load_pct": round(float(proj_load), 1),
            }
        )

    return {
        "model_name": "Scikit-learn Ridge Regression (Demo Forecaster)",
        "model_status": "READY_DEMO_MODE",
        "training_samples": n,
        "data_origin": data_origin,
        "accuracy_disclaimer": "Prototype demonstration model trained on simulated/synthetic records; not calibrated for autonomous production control.",
        "historical": historical_series,
        "forecast": forecast_series,
    }


def detect_anomalies(
    tower_readings: list[CoolingTowerReading],
    wq_readings: list[WaterQualityReading],
) -> dict:
    """Detect multivariate anomalies in water quality and consumption using IsolationForest."""
    using_synthetic = len(wq_readings) < 10

    if using_synthetic:
        rng = np.random.default_rng(7)
        n = 20
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        records = []
        for i in range(n):
            ts = now - timedelta(hours=(n - i) * 2)
            ph = float(7.25 + rng.normal(0, 0.15))
            tds = float(840 + rng.normal(0, 65))
            ec = float(tds * 1.54 + rng.normal(0, 25))
            temp = float(28.5 + rng.normal(0, 1.1))
            if i == 15:
                tds, ec, ph = 1690.0, 2610.0, 8.75
            records.append(
                {
                    "id": i + 1,
                    "timestamp": ts.isoformat(),
                    "source_stream": "synthetic_sump",
                    "ph": round(ph, 2),
                    "tds_ppm": round(tds, 1),
                    "ec_us_cm": round(ec, 1),
                    "temperature_c": round(temp, 1),
                    "data_source": "synthetic",
                }
            )
    else:
        ordered = sorted(wq_readings, key=lambda r: r.timestamp)[-40:]
        records = [
            {
                "id": r.id,
                "timestamp": r.timestamp.isoformat(),
                "source_stream": r.source_stream,
                "ph": float(r.ph),
                "tds_ppm": float(r.tds_ppm),
                "ec_us_cm": float(r.ec_us_cm),
                "temperature_c": float(r.temperature_c),
                "data_source": r.data_source,
            }
            for r in ordered
        ]

    features = np.array(
        [[r["ph"], r["tds_ppm"], r["ec_us_cm"], r["temperature_c"]] for r in records],
        dtype=float,
    )
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(features)

    iso = IsolationForest(contamination=0.12, random_state=42, n_estimators=100)
    preds = iso.fit_predict(X_scaled)
    scores = iso.decision_function(X_scaled)

    anomalies = []
    for rec, pred, score in zip(records, preds, scores):
        is_anomaly = int(pred) == -1
        if is_anomaly:
            reasons = []
            if rec["tds_ppm"] > 1400:
                reasons.append(f"elevated TDS ({rec['tds_ppm']} ppm)")
            if rec["ph"] < 6.5 or rec["ph"] > 8.5:
                reasons.append(f"pH drift ({rec['ph']})")
            if rec["ec_us_cm"] > 2200:
                reasons.append(f"high conductivity ({rec['ec_us_cm']} µS/cm)")
            if rec["temperature_c"] > 35.0:
                reasons.append(f"high temperature ({rec['temperature_c']} °C)")
            if not reasons:
                reasons.append("multivariate deviation from historical cluster")
            anomalies.append(
                {
                    **rec,
                    "anomaly_score": round(float(-score), 4),
                    "reason": ", ".join(reasons),
                }
            )

    return {
        "model_name": "Scikit-learn IsolationForest (Demo Anomaly Detector)",
        "model_status": "READY_DEMO_MODE",
        "evaluated_records": len(records),
        "anomaly_count": len(anomalies),
        "data_origin": "SYNTHETIC_TRAINING_DATA" if using_synthetic else "SIMULATED_AND_LAB_READINGS",
        "accuracy_disclaimer": "Prototype unsupervised detector for operator decision support; verify anomalies against calibrated probes.",
        "anomalies": anomalies,
    }
