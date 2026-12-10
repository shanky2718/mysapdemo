"""End-to-end backend tests against live MySQL 8.4 and FastAPI TestClient."""

from fastapi.testclient import TestClient
from app.main import app


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_full_aquaopt_backend_workflow():
    with TestClient(app) as client:
        # 1. Health & MySQL check
        health = client.get("/api/health")
        assert health.status_code == 200
        hdata = health.json()
        assert hdata["database"]["connected"] is True
        assert hdata["sap_btp"]["status_label"] == "SAP BTP integration: Planned / Demo Mode"

        # 2. Protected route rejection
        assert client.get("/api/dashboard").status_code == 401

        # 3. Login as operator and admin
        op_token = _login(client, "operator", "Operator@2026")
        adm_token = _login(client, "admin", "AquaOpt@2026")
        op_hdr = {"Authorization": f"Bearer {op_token}"}
        adm_hdr = {"Authorization": f"Bearer {adm_token}"}

        # RBAC: operator cannot mutate system settings
        rbac_res = client.put(
            "/api/settings",
            headers=op_hdr,
            json={"settings": [{"setting_key": "freshwater_price_inr_per_l", "setting_value": "0.09"}]},
        )
        assert rbac_res.status_code == 403

        # 4. Executive dashboard
        dash = client.get("/api/dashboard", headers=op_hdr)
        assert dash.status_code == 200
        ddata = dash.json()
        assert ddata["kpis"]["data_label"] == "DEMO ENVIRONMENT | SIMULATED DATA"
        assert len(ddata["water_consumption_series"]) >= 14

        # 5. Water balance simulation (verify mass conservation)
        sim_res = client.post(
            "/api/simulation/run",
            headers=op_hdr,
            json={
                "cooling_load_pct": 80.0,
                "ambient_temp_c": 32.0,
                "freshwater_input_l": 50000.0,
                "wastewater_input_l": 45000.0,
                "evaporation_rate_pct": 1.4,
                "blowdown_rate_pct": 0.35,
                "wastewater_tds_ppm": 580.0,
                "wastewater_ph": 7.3,
                "operating_duration_hr": 24.0,
            },
        )
        assert sim_res.status_code == 200, sim_res.text
        sdata = sim_res.json()
        assert abs(sdata["mass_balance_residual_l"]) < 1e-4
        assert sdata["evaporation_loss_l"] > 0
        assert sdata["blowdown_volume_l"] > 0

        # 6. Optimisation Engine: feasible run + pending approval
        opt_res = client.post(
            "/api/optimisation/run",
            headers=op_hdr,
            json={
                "cooling_load_pct": 78.0,
                "ambient_temp_c": 30.0,
                "available_wastewater_l": 55000.0,
                "wastewater_tds_ppm": 550.0,
                "wastewater_ph": 7.2,
                "freshwater_price_inr_per_l": 0.085,
                "treatment_cost_inr_per_l": 0.032,
                "electricity_cost_inr_per_kwh": 7.5,
            },
        )
        assert opt_res.status_code == 200, opt_res.text
        odata = opt_res.json()
        assert odata["feasible"] is True
        assert odata["approval_status"] == "pending"
        assert odata["recommended_reuse_l"] > 0
        opt_id = odata["id"]

        # 7. Optimisation Engine: unsafe pH triggers quality gate
        unsafe_opt = client.post(
            "/api/optimisation/run",
            headers=op_hdr,
            json={
                "cooling_load_pct": 78.0,
                "ambient_temp_c": 30.0,
                "available_wastewater_l": 55000.0,
                "wastewater_tds_ppm": 550.0,
                "wastewater_ph": 4.8,
                "freshwater_price_inr_per_l": 0.085,
                "treatment_cost_inr_per_l": 0.032,
                "electricity_cost_inr_per_kwh": 7.5,
            },
        )
        assert unsafe_opt.status_code == 200
        u_data = unsafe_opt.json()
        assert u_data["recommended_reuse_l"] == 0.0
        assert u_data["fallback_used"] is True
        unsafe_id = u_data["id"]

        # 8. Operator approval & rejection fallback
        app_res = client.post(
            f"/api/approvals/{opt_id}/decide",
            headers=op_hdr,
            json={"decision": "approved"},
        )
        assert app_res.status_code == 200
        assert app_res.json()["operational_plan"]["status"] == "ACTIVE_SIMULATED_PLAN"

        rej_res = client.post(
            f"/api/approvals/{unsafe_id}/decide",
            headers=op_hdr,
            json={"decision": "rejected", "rejection_reason": "Wastewater stream acidic; keeping freshwater mode"},
        )
        assert rej_res.status_code == 200
        assert rej_res.json()["fallback_plan"]["mode"] == "SAFE_RULE_BASED_FALLBACK (B2)"

        # 9. Baselines & Scenario Execution
        b_res = client.post("/api/baselines/compare", headers=op_hdr, json={"scenario_key": "hot_high_load"})
        assert b_res.status_code == 200
        assert "b3_aquaopt" in b_res.json()

        sc_res = client.post(
            "/api/scenarios/execute",
            headers=op_hdr,
            json={
                "scenario_name": "Test Summer Peak",
                "scenario_type": "HIGH_TEMPERATURE",
                "ambient_temp_c": 38.0,
                "cooling_load_pct": 92.0,
                "wastewater_tds_ppm": 700.0,
                "wastewater_ph": 7.4,
                "freshwater_price_inr_per_l": 0.09,
                "treatment_cost_inr_per_l": 0.032,
                "available_wastewater_l": 50000.0,
            },
        )
        assert sc_res.status_code == 200
        assert len(sc_res.json()["operational_risks"]) >= 1

        # 10. ESP32 Sensor Ingestion
        esp_res = client.post(
            "/api/sensors/esp32/ingest",
            headers={"X-ESP32-Key": "demo-esp32-device-key-change-in-prod"},
            json={
                "device_id": "ESP32-TEST-01",
                "source_stream": "esp32_tap",
                "ph": 7.12,
                "tds": 205.0,
                "conductivity": 325.0,
                "temperature": 25.3,
                "reading_origin": "esp32_hardware",
            },
        )
        assert esp_res.status_code == 200
        assert esp_res.json()["data_source"] == "esp32_hardware"

        # 11. ML Insights & Reports (CSV + PDF)
        ml_res = client.get("/api/ml/insights", headers=adm_hdr)
        assert ml_res.status_code == 200
        assert len(ml_res.json()["forecast"]["forecast"]) == 7

        rpt_gen = client.post("/api/reports/generate", headers=adm_hdr, json={})
        assert rpt_gen.status_code == 200
        rpt_id = rpt_gen.json()["id"]

        csv_res = client.get(f"/api/reports/{rpt_id}/export/csv", headers=adm_hdr)
        assert csv_res.status_code == 200
        assert b"AquaOpt Daily Operational Report" in csv_res.content

        pdf_res = client.get(f"/api/reports/{rpt_id}/export/pdf", headers=adm_hdr)
        assert pdf_res.status_code == 200
        assert pdf_res.content.startswith(b"%PDF")
