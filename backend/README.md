# RevOps360 FastAPI Analytics Backend (`backend/`)

Modular REST API exposing the governed PostgreSQL 16 `marts` warehouse views and tables to the RevOps360 analytics portal (Day 7 React frontend).

---

## Architecture

```text
backend/
├── app/
│   ├── main.py                        # FastAPI app, OpenAPI, CORS, global error handlers
│   ├── core/
│   │   ├── config.py                  # Env settings reusing analytics.scripts.config
│   │   └── database.py                # Cached SQLAlchemy Engine & Session dependency
│   ├── api/
│   │   ├── dependencies.py            # Pagination & date-range query parameter guards
│   │   └── routes/                    # health, executive, revenue, customers, retention, operations, data_quality
│   ├── schemas/                       # Pydantic v2 response & error models
│   ├── services/                      # Business logic, pagination, Day 4 artifact integration
│   └── repositories/                  # Parameterized SQLAlchemy text() queries over marts.*
├── tests/
│   ├── conftest.py
│   └── test_api_endpoints.py
└── requirements.txt
```

---

## Environment Setup & Running Locally

1. Ensure local PostgreSQL 16 (`postgresql-x64-16` on `localhost:5432`) is running and loaded (`python analytics/scripts/run_pipeline.py` & `python analytics/scripts/apply_views.py`).
2. Configure `.env` in the repository root (copied from `.env.example`; never commit `.env`):
   - `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`
   - `CORS_ORIGINS=http://localhost:5173,http://localhost:3000`
3. Start the FastAPI server from the repository root:
   ```powershell
   uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
4. Interactive OpenAPI documentation:
   - Swagger UI: `http://localhost:8000/api/v1/docs`
   - ReDoc: `http://localhost:8000/api/v1/redoc`
   - OpenAPI Schema: `http://localhost:8000/api/v1/openapi.json`

---

## Running Backend & Full Tests

```powershell
# Backend API tests only
pytest -v backend/tests/

# Full repository test suite (Days 2-6)
pytest -v
```

---

## Known Limitations & Non-Production Disclaimer

- Read-only analytical API with no authentication/authorization layer implemented yet (do not expose publicly without auth/TLS/rate-limiting).
- All served metrics derive from the **synthetic** RavenStack dataset (`2023-01`–`2024-12`).
- Pending sources (`SRC-006` Invoices, `SRC-008` Marketing Campaigns, `SRC-009` Sales Opportunities) remain unavailable; CAC, Campaign ROI, Sales Conversion, Win Rate, and Invoiced Revenue are not served.
