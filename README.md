# AQUAOPT

**Intelligent Water Reuse and Cost Optimisation for Data Centre Cooling**

> *"Optimise Water. Protect Reliability. Enable Sustainable Cooling."*

AquaOpt is a full-stack industrial decision-support prototype built for live technical demonstration (including visiting German technical experts at CHRIST (Deemed to be University)). It combines a physical cooling tower mass-balance simulation, a SciPy constrained linear-programming cost optimiser, a Scikit-learn forecasting and anomaly-detection layer, human-in-the-loop operator approvals, ESP32 sensor ingestion readiness, SAP BTP integration readiness, and MySQL 8.4 persistence.

---

## 1. Architecture Overview

```text
aquaopt/
├── backend/
│   ├── app/
│   │   ├── api/            # Protected FastAPI routes & ESP32 ingestion endpoint
│   │   ├── database/       # SQLAlchemy engine, MySQL 8.4 connection, initial seed data
│   │   ├── integrations/   # SAP BTP Planned/Demo adapter & ESP32 probe evaluator
│   │   ├── ml/             # Scikit-learn Ridge forecaster & IsolationForest detector
│   │   ├── models/         # 10 MySQL ORM tables
│   │   ├── optimisation/   # SciPy HiGHS constrained LP + B1/B2/B3 evaluators
│   │   ├── reports/        # Daily aggregation, CSV & ReportLab PDF export
│   │   ├── schemas/        # Pydantic v2 validation schemas
│   │   ├── services/       # JWT auth, RBAC, audit logging
│   │   ├── simulation/     # Physical cooling tower water-balance engine
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # CoolingTowerSchematic, StatusBadge, MetricTooltip
│   │   ├── hooks/          # AuthProvider & useAuth
│   │   ├── layouts/        # Enterprise AppShell (#0B1F35 sidebar + top bar)
│   │   ├── pages/          # 9 operational modules + LoginPage
│   │   ├── services/       # Authenticated API client & file downloader
│   │   └── types/
│   └── package.json
├── .env.example
└── README.md
```

---

## 2. Database Setup (MySQL 8.4)

Tables created automatically by SQLAlchemy on startup:
- `users`
- `cooling_tower_readings`
- `water_quality_readings`
- `simulation_runs`
- `optimisation_results`
- `scenario_runs`
- `operator_approvals`
- `activity_logs`
- `daily_reports`
- `system_settings`

### Provisioning MySQL 8.4 Locally

1. Ensure MySQL 8.4 is running on `127.0.0.1:3306`.
2. Create the database and service account:
   ```sql
   CREATE DATABASE IF NOT EXISTS aquaopt;
   CREATE USER IF NOT EXISTS 'aquaopt'@'127.0.0.1' IDENTIFIED BY 'aquaopt_demo_2026';
   GRANT ALL PRIVILEGES ON aquaopt.* TO 'aquaopt'@'127.0.0.1';
   FLUSH PRIVILEGES;
   ```
3. Copy `.env.example` to `backend/.env` and verify `DATABASE_URL`.

---

## 3. Running Backend & Frontend Locally

### Backend (FastAPI + Uvicorn)
```powershell
cd backend
python -m venv --system-site-packages .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Interactive OpenAPI / Swagger documentation is served at `http://127.0.0.1:8000/docs`.

### Frontend (React + Vite + TypeScript)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173` in your browser.

---

## 4. Demo Credentials (RBAC)

| Role | Username | Password | Permissions |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `AquaOpt@2026` | Full access including `PUT /api/settings` |
| **Operator** | `operator` | `Operator@2026` | Monitoring, Simulation, Optimisation, Approvals, Reports |

---

## 5. Key API Endpoints

- `GET /api/health` — MySQL health, simulation mode banner, SAP BTP status
- `POST /api/auth/login` — JWT authentication
- `GET /api/dashboard` & `POST /api/dashboard/run-analysis`
- `GET /api/monitoring/live`
- `POST /api/simulation/run` — Physical mass-balance (`Water Input + Reuse = Evaporation + Blowdown + Drift + ΔStorage`)
- `GET /api/water-quality/readings` & `POST /api/water-quality/readings` & `PUT /api/water-quality/limits`
- `POST /api/sensors/esp32/ingest` — Hardware-ready ESP32 telemetry endpoint (`X-ESP32-Key`)
- `POST /api/optimisation/run` — SciPy HiGHS constrained LP solver
- `POST /api/baselines/compare` — B1 (Fixed Rule) vs B2 (Rule-Based) vs B3 (AquaOpt)
- `POST /api/scenarios/execute` — What-If scenario simulator
- `GET /api/approvals` & `POST /api/approvals/{id}/decide` — Human-in-the-loop approval & B2 fallback
- `GET /api/reports`, `POST /api/reports/generate`, `GET /api/reports/{id}/export/csv`, `GET /api/reports/{id}/export/pdf`
- `GET /api/ml/insights` — Scikit-learn Ridge forecasting & IsolationForest anomaly detection
- `POST /api/demo/activate` — Guided demonstration mode preset

---

## 6. Operational Disclaimers

- **Demo Mode Banner**: All baseline dashboard telemetry and benchtop comparison records are clearly labeled `DEMO ENVIRONMENT | SIMULATED DATA`.
- **Human-in-the-Loop**: AquaOpt is an advisory decision-support system and never automatically actuates physical cooling tower valves.
- **SAP BTP**: Operates in `SAP BTP integration: Planned / Demo Mode` with staged event envelopes ready for future OData/Workflow integration.
