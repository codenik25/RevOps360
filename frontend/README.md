# RevOps360 Frontend — React & TypeScript Analytics Dashboard

Interactive SaaS Revenue Operations dashboard built for **Day 7** of RevOps360, consuming the governed Day 6 FastAPI `/api/v1` endpoints backed by PostgreSQL 16 (`marts.*`).

> **Analytical Integrity Principle:** React performs zero independent KPI math (no client-side MRR, ARR, churn, NRR/GRR, or CLV recomputation). All business metrics, trial exclusions, churn definitions, and missing-data caveats flow directly from the governed PostgreSQL views via FastAPI.

---

## 1. Tech Stack

- **Framework:** React `18.3` + TypeScript `5.7` + Vite `6.0`
- **Styling:** Tailwind CSS `3.4` (dark navy/charcoal palette `#090d16` / `#0f1624` with restrained cyan/blue/violet accents)
- **Data Fetching & Caching:** TanStack Query `v5` + Axios (`15s` timeout, centralized error normalization)
- **Charts & Icons:** Recharts `2.15` + Lucide React `0.468`
- **Routing:** React Router `v6`
- **Testing & Linting:** Vitest `2.1`, React Testing Library `16`, `@testing-library/jest-dom`, ESLint `9`

---

## 2. Directory Structure

```text
frontend/
├── .env.example              # VITE_API_BASE_URL template
├── index.html
├── package.json
├── tailwind.config.js
├── tsconfig.json
├── vite.config.ts
└── src/
    ├── app/
    │   ├── App.tsx           # QueryClientProvider, BrowserRouter, and routes
    │   └── FilterContext.tsx # Global start_date / end_date state
    ├── components/
    │   ├── cards/KpiCard.tsx
    │   ├── charts/{ChartCard.tsx,chartTheme.ts}
    │   ├── feedback/StatePanels.tsx
    │   ├── filters/FilterBar.tsx
    │   ├── layout/AppLayout.tsx
    │   └── tables/DataTable.tsx
    ├── hooks/
    │   ├── useGlobalDates.ts
    │   └── useRevOpsQueries.ts
    ├── pages/
    │   ├── ExecutiveOverview.tsx
    │   ├── RevenueIntelligence.tsx
    │   ├── CustomerIntelligence.tsx
    │   ├── RetentionAnalytics.tsx
    │   ├── ProductSupport.tsx
    │   └── DataQuality.tsx
    ├── services/
    │   ├── api.ts            # Axios instance & cleanParams / extractApiError
    │   ├── customers.ts
    │   ├── dataQuality.ts
    │   ├── executive.ts
    │   ├── operations.ts
    │   ├── retention.ts
    │   └── revenue.ts
    ├── styles/index.css
    ├── tests/{App.test.tsx,setup.ts}
    ├── types/api.ts
    └── utils/formatters.ts
```

---

## 3. Environment Setup

Copy `frontend/.env.example` to `frontend/.env`:

```powershell
Copy-Item frontend/.env.example frontend/.env
```

Environment variable:

```ini
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

Ensure the backend `.env` `CORS_ORIGINS` allows the frontend origin (default: `http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000`).

---

## 4. Development & Verification Commands

### Install Dependencies

```powershell
cd frontend
npm install
```

### Run Backend + Frontend Together

From the repo root (Terminal 1 — FastAPI backend):

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

From `frontend/` (Terminal 2 — Vite dev server):

```powershell
cd frontend
npm run dev -- --host localhost --port 5173
```

Open `http://localhost:5173` in your browser.

### Build, Lint, and Test

```powershell
cd frontend
npm run build   # TypeScript type-check (tsc -b) + production bundle (vite build)
npm run lint    # ESLint validation (0 warnings/errors)
npm test        # Vitest + React Testing Library unit/integration suite
```

---

## 5. Implemented Pages & API Mapping

| Route | Page Component | Integrated `/api/v1` Endpoints |
| :--- | :--- | :--- |
| `/` | `ExecutiveOverview` | `/health/database`, `/executive/overview`, `/executive/trends`, `/revenue/movements`, `/revenue/by-plan`, `/revenue/by-region` |
| `/revenue` | `RevenueIntelligence` | `/revenue/mrr`, `/revenue/growth`, `/revenue/movements`, `/revenue/by-plan`, `/revenue/by-region` |
| `/customers` | `CustomerIntelligence` | `/customers/summary`, `/customers/acquisition`, `/customers/segments`, `/customers/health` |
| `/retention` | `RetentionAnalytics` | `/retention/overview`, `/retention/cohorts`, `/retention/churn` |
| `/operations` | `ProductSupport` | `/operations/support`, `/operations/feature-usage` |
| `/data-quality` | `DataQuality` | `/data-quality/summary`, `/data-quality/issues` |

---

## 6. Known Analytical & Operational Limitations

- **Synthetic Data Only:** Underlying RavenStack CSV records are synthetic; figures do not reflect production SaaS revenue.
- **Account vs. Subscription Churn:** Rendered separately per `KPI_DICTIONARY.md` (an account can hold concurrent subscriptions across plans).
- **Trial Exclusion:** Trial subscriptions (`is_trial = true`) are excluded from MRR, ARR, and paying-account totals on the backend.
- **Gross Revenue CLV (100% Margin TBD):** Gross margin percentage is not yet sourced, so CLV represents gross revenue rather than profit-based CLV.
- **Heuristic Customer Risk Index:** Customer health/risk scores are explicitly labeled `is_calibrated_probability = false` (not calibrated churn probabilities; supervised ML was rejected due to `68` positive churn labels).
- **Pending Sources:** Invoiced revenue, Marketing Campaign spend/ROI, CAC, and Sales Pipeline conversion/win-rate are not implemented because their source tables are pending.
- **Live Browser Verification:** Requires an active local Google Chrome session with remote debugging enabled (`chrome://inspect/#remote-debugging`) if using MCP browser automation.
