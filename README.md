# Groundwater Estimation Platform

A full-stack scientific web application for estimating groundwater levels with **Newton divided-difference interpolation** and **Lagrange interpolation**. It stores real measurements in SQLite, validates inputs, compares both methods with holdout validation, renders live charts, saves history, and generates PDF/CSV reports from calculated results.

> The bundled sample dataset is explicitly labelled **illustrative sample data** and is not field data.

---

## 1. Features

- **Dashboard** — database-backed totals, average level, latest measurement, trend chart, recent calculation history, quick navigation.
- **Data Management** — dataset/measurement CRUD, search and filters, duplicate-time detection, finite-number validation, unequal intervals, CSV/Excel upload, CSV download, one-click illustrative sample.
- **Newton Interpolation** — recursive divided-difference table, coefficients, Newton-form and expanded polynomial, term-by-term substitution, final estimate.
- **Lagrange Interpolation** — basis polynomials, denominators, substitution, contributions, expanded polynomial, final estimate.
- **Groundwater Estimation** — select dataset, enter day/label, choose Newton / Lagrange / both, interpolation vs extrapolation classification, equivalence check, saved calculations.
- **Method Comparison** — leave-one-out holdout over interior measurements, MAE / MSE / RMSE, measured incremental efficiency (construction, add-point, polynomial-update medians, operation counts), accuracy and computational verdicts reported separately, actual-vs-predicted table and charts, and a detailed mathematical explanation.
- **Visualization** — Recharts actual measurements, both polynomial curves, estimated markers, error-metric bars, and holdout actual-vs-predicted chart; legends, tooltips, responsive layout.
- **Reports** — ReportLab PDF with formulas, divided-difference table, Lagrange basis table, estimates, metrics, winner explanation, graphs and conclusion; structured CSV export.
- **History** — saved calculations and comparisons with detail view and delete.
- **REST API** — health, dashboard stats, dataset and measurement CRUD, uploads, interpolation, estimation, comparison, error metrics, chart data, reports and history, with FastAPI validation and CORS.

---

## 2. Project structure

```text
groundwater lvl/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app, CORS, error handlers, router wiring
│   │   ├── config.py               # env-driven DB/CORS/tolerance settings + sample data
│   │   ├── database.py             # SQLAlchemy engine/session + automatic DB init
│   │   ├── models.py               # datasets, groundwater_measurements,
│   │   │                           # interpolation_calculations, comparison_results
│   │   ├── schemas.py              # Pydantic request/response models + finite validation
│   │   ├── routes/                 # health, dashboard, datasets, uploads, interpolation,
│   │   │                           # estimation, comparison, visualization, reports,
│   │   │                           # history, errors
│   │   ├── services/               # newton, lagrange, comparison, groundwater,
│   │   │                           # charts, uploads, reports
│   │   └── utils/                  # math_helpers, errors
│   ├── data/groundwater.db         # created automatically on first backend start
│   ├── tests/                      # pytest suite (API + numerical + hardening)
│   ├── requirements.txt
│   └── pytest.ini
├── frontend/
│   ├── src/
│   │   ├── components/             # cards, sidebar, topbar, forms, badges, feedback
│   │   ├── context/                # workspace + toast contexts
│   │   ├── hooks/                  # useApiResource
│   │   ├── layouts/                # AppLayout
│   │   ├── pages/                  # 9 application pages
│   │   ├── services/               # Axios API modules
│   │   ├── utils/                  # formatting helpers
│   │   ├── App.jsx, main.jsx, index.css
│   │   └── ...
│   ├── index.html, package.json, vite.config.js, tailwind.config.js,
│   └── postcss.config.js, .env.example
├── .env.example
├── .gitignore
└── README.md
```

---

## 3. Installation on Windows 11 (PowerShell)

### Prerequisites

- Python 3.11+ (verified with Python 3.14)
- Node.js 18+ and npm
- PowerShell in the project root

### Backend (first time)

```powershell
cd "D:\projects\groundwater lvl\backend"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If script execution is blocked, run once:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Start backend

```powershell
cd "D:\projects\groundwater lvl\backend"
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The SQLite database is created automatically at `backend/data/groundwater.db` on startup. No manual schema step is required.

### Frontend (first time)

```powershell
cd "D:\projects\groundwater lvl\frontend"
npm install
```

### Start frontend

```powershell
cd "D:\projects\groundwater lvl\frontend"
npm run dev
```

### URLs

| Item | URL |
| --- | --- |
| Frontend | http://localhost:5173 |
| Backend root | http://localhost:8000/ |
| Health | http://localhost:8000/api/health |
| Swagger UI | http://localhost:8000/docs |
| OpenAPI JSON | http://localhost:8000/openapi.json |

If the backend runs elsewhere, copy `frontend/.env.example` to `frontend/.env` and set `VITE_API_URL=http://host:port` (no trailing `/api`).

### Environment variables (`backend/.env` is optional)

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///<project>/backend/data/groundwater.db` | SQLAlchemy database URL |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed origins |
| `COMPARISON_TOLERANCE` | `1e-9` | Numerical equivalence tolerance |
| `MAX_VALIDATION_POINTS` | `10` | Holdout sampling cap |
| `TESTING` | `false` | Test-mode flag used by pytest |

---

## 4. Testing

```powershell
cd "D:\projects\groundwater lvl\backend"
.\venv\Scripts\Activate.ps1
pytest
```

Coverage includes Newton/Lagrange against an exact rational reference, unequal intervals, duplicate and non-finite values, minimum dataset size, extrapolation gating, MAE/MSE/RMSE formulas, holdout validation, method equivalence, all API endpoints, CSV/Excel upload, PDF/CSV reports, history detail beyond the list limit, and malformed stored JSON handling.

Frontend production build check:

```powershell
cd "D:\projects\groundwater lvl\frontend"
npm run build
```

---

## 5. API overview

All endpoints are prefixed with `/api`. Full interactive documentation is at `http://localhost:8000/docs`.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/health` | Service/database health (503 when DB unavailable) |
| GET | `/stats/dashboard` | Database-backed dashboard statistics |
| GET, POST | `/datasets` | List / create datasets (201 on create) |
| GET, PATCH, DELETE | `/datasets/{id}` | Read / edit / delete dataset (204 on delete) |
| POST, DELETE | `/datasets/{id}/measurements`, `/datasets/measurements/{id}` | Measurement CRUD |
| POST | `/datasets/sample` | Load clearly labelled illustrative sample |
| GET | `/datasets/{id}/csv` | Download dataset CSV |
| POST | `/uploads/csv`, `/uploads/excel` | Import CSV / Excel files |
| POST | `/interpolation/newton`, `/interpolation/lagrange` | Full step-by-step interpolation results |
| POST | `/estimation` | Estimate with one or both methods, save calculation(s) |
| POST, GET | `/comparison`, `/comparison/latest` | Run / retrieve holdout comparison and incremental efficiency experiment |
| POST | `/errors/metrics` | MAE, MSE, RMSE for arbitrary arrays |
| GET | `/visualization/data` | Actual points, both curves, estimate marker, error and holdout series |
| GET | `/reports/pdf`, `/reports/csv` | Download real report files |
| GET, DELETE | `/history`, `/history/{kind}/{id}` | List, inspect, delete saved records |

Meaningful error responses: `400` validation/conflict at service level, `409` duplicate time positions, `404` missing resources, `422` request schema validation, `503` database unavailable.

---

## 6. Numerical notes

- Newton coefficients come from the recursive divided-difference table; denominators use actual gaps, so unequal time intervals are supported.
- Lagrange uses basis polynomials `Li(x) = ∏(x − xj) / (xi − xj)` and reports each substitution and contribution.
- Both methods are evaluated in full float precision; rounding is applied only in displayed strings.
- Duplicate `x` values are rejected before interpolation. Extrapolation is rejected unless `allow_extrapolation` is true.
- Comparison hides each interior measurement in turn, predicts it from the remaining points, then computes `MAE = Σ|actual − predicted| / n`, `MSE = Σ(actual − predicted)² / n`, and `RMSE = √MSE`. The accuracy verdict is the lowest MAE; if the difference is within tolerance the result is reported as effectively equal.
- The efficiency experiment starts with five points and adds a sixth. Newton reuses the existing divided-difference table and computes only the new trailing diagonal; Lagrange rebuilds all six basis polynomials. Median timings are collected over interleaved repetitions on the same dataset and hardware, and operate counts are reported separately. Accuracy values are never changed to influence the computational verdict.
- No result, statistic, or winner is hardcoded; the illustrative sample is the only bundled dataset.

---

## 7. Screenshot placeholders

Replace these with captures after starting both servers:

| Page | Placeholder |
| --- | --- |
| Dashboard | `docs/screenshots/01-dashboard.png` |
| Data Management | `docs/screenshots/02-data-management.png` |
| Newton | `docs/screenshots/03-newton.png` |
| Lagrange | `docs/screenshots/04-lagrange.png` |
| Estimation | `docs/screenshots/05-estimation.png` |
| Comparison | `docs/screenshots/06-comparison.png` |
| Visualization | `docs/screenshots/07-visualization.png` |
| Reports | `docs/screenshots/08-reports.png` |
| History | `docs/screenshots/09-history.png` |

---

## 8. Troubleshooting

| Symptom | Fix |
| --- | --- |
| Frontend shows “Cannot reach the backend” | Start uvicorn on port 8000; check `VITE_API_URL` and CORS origins. |
| `Activate.ps1` is blocked | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`. |
| Port 5173/8000 already in use | Stop the other process or use `--port 5174` / `--port 8001` and update `VITE_API_URL` / `CORS_ORIGINS`. |
| Empty charts | Load or create a dataset with at least two measurements, then select it in the workspace. |
| “No comparison metrics” | Run Method Comparison once; metrics and holdout series are read from the saved comparison. |
| Extrapolation rejected | Enable the extrapolation toggle explicitly, or choose a point inside the measured range. |
| Duplicate time position error | Every measurement in a dataset must have a unique `time_position`. |
| Stale data after import | Refresh datasets from Data Management or reload the page. |
| Report download empty | Ensure at least two measurements exist and a calculation/comparison has been saved for the dataset. |

---

## 9. Known limitations

- Polynomial interpolation is ill-conditioned for very large datasets; the app warns at eight or more points. Prefer piecewise or regression methods outside the scope of this project.
- The comparison strategy is leave-one-out over interior points (capped by `MAX_VALIDATION_POINTS`); endpoints are held out only for estimation, not for holdout scoring, to avoid extrapolation artefacts.
- PDF graphs are rendered by Matplotlib on the backend; Recharts is used for the interactive UI charts.
- Fonts load from Google Fonts when online; system fallbacks are used offline.
