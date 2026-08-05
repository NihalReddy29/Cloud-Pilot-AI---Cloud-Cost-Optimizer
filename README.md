# ☁️ Cloud Pilot AI — Cloud Cost Optimizer

An AI-powered cloud cost intelligence platform that connects to your AWS account to discover resources, track spending, detect anomalies, generate forecasts, and surface optimization recommendations.

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                     Browser (Vite + React)               │
│         http://localhost:5173                            │
└───────────────────────┬─────────────────────────────────┘
                        │ REST API (Axios)
                        ▼
┌─────────────────────────────────────────────────────────┐
│              Backend (FastAPI + Uvicorn)                  │
│              http://localhost:8000                        │
│                                                          │
│  ┌──────────────┐  ┌───────────────┐  ┌──────────────┐  │
│  │  Auth/Users  │  │  ML Pipeline  │  │  AWS Cloud   │  │
│  │  JWT + RBAC  │  │  Forecast +   │  │  Collectors  │  │
│  └──────────────┘  │  Anomaly Det. │  │  S3/EC2/RDS  │  │
│                    └───────────────┘  └──────┬───────┘  │
└──────────────────────────────────────────────┼──────────┘
                         ┌────────────────────┐│
                         ▼                    ▼▼
               ┌──────────────────┐   ┌──────────────┐
               │   PostgreSQL DB  │   │   AWS APIs   │
               │   (port 5432)    │   │ (boto3/S3)   │
               └──────────────────┘   └──────────────┘
                         │
               ┌──────────────────┐
               │   Redis Cache    │
               │   (port 6379)    │
               └──────────────────┘
```

---

## 📂 Project Structure

```
cloud-cost optimizer/
├── backend/                    # FastAPI Python backend
│   ├── app/
│   │   ├── api/v1/             # REST API endpoints
│   │   │   ├── auth.py         # Login / token refresh
│   │   │   ├── dashboard.py    # KPIs + summary
│   │   │   ├── resources.py    # Cloud resource inventory
│   │   │   ├── forecast.py     # Cost forecasts
│   │   │   ├── recommendations.py
│   │   │   ├── anomaly.py      # Anomaly alerts
│   │   │   ├── aws_s3.py       # ★ Live S3 bucket scan
│   │   │   └── reports.py
│   │   ├── cloud/
│   │   │   ├── s3.py           # ★ S3Service (empty bucket support)
│   │   │   ├── collectors.py   # AWS inventory sync
│   │   │   └── credentials.py  # AWS credential resolution
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── services/           # Business logic layer
│   │   └── core/config.py      # Environment settings
│   ├── .env                    # ★ Your credentials live here
│   └── .venv/                  # Python virtual environment
│
└── frontend/                   # React + TypeScript frontend
    ├── src/
    │   ├── pages/
    │   │   ├── DashboardPage.tsx
    │   │   ├── ResourcesPage.tsx
    │   │   ├── ForecastPage.tsx
    │   │   ├── RecommendationsPage.tsx
    │   │   ├── AnomaliesPage.tsx   # ★ Newly built
    │   │   └── ReportsPage.tsx
    │   ├── components/
    │   │   └── dashboard/
    │   │       └── S3BucketsPanel.tsx  # ★ Live S3 panel
    │   └── api/
    │       ├── dashboard.ts
    │       └── resources.ts        # ★ fetchS3Buckets()
    └── vite.config.ts
```

---

## ⚙️ Environment Configuration (`backend/.env`)

```env
# ── Application ──────────────────────────────────────────
APP_ENV=development
SECRET_KEY=your-secret-key-here
ALLOWED_ORIGINS=http://localhost:5173,http://localhost:5174

# ── PostgreSQL ───────────────────────────────────────────
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=cloudpilot
POSTGRES_PASSWORD=cloudpilot
POSTGRES_DB=cloudpilot

# ── Redis Cache ──────────────────────────────────────────
REDIS_URL=redis://localhost:6379/0

# ── AWS Integration ──────────────────────────────────────
AWS_ENABLED=true
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your-access-key-id
AWS_SECRET_ACCESS_KEY=your-secret-access-key
```

---

## 🔌 How Data Flows (Important!)

### ✅ Dashboard / KPIs / Charts / Tables
```
Browser  →  FastAPI  →  PostgreSQL DB
```
These sections read from the **local database**. Data persists even if AWS credentials are removed or deactivated. The DB is populated by:
1. **Inventory sync** — `AWSResourceInventoryCollector.sync_organization()` reads from AWS and writes resources to `cloud_resources` table.
2. **Demo fallback** — If AWS returns 0 resources, the collector seeds 4 sample resources so the ML pipeline has data to work with.

### ⚡ S3 Buckets Live Panel (Dashboard bottom)
```
Browser  →  FastAPI  →  AWS S3 API (live boto3 call)
```
This panel performs a **real-time live scan** of your AWS account every time you load or click "Scan". It **requires active AWS credentials**. If credentials are deactivated or expired, this panel will show a warning — but the rest of the dashboard remains unaffected.

---

## 🪣 Your AWS Resources

| Resource | Details |
|---|---|
| **S3 Bucket** | `cloudpilot-ai-nihal-2908` |
| **Region** | `eu-north-1` (Stockholm) |
| **Objects** | 0 (empty bucket — supported ✅) |
| **AWS Account** | `007561532296` |

---

## 🚀 Starting the Application

### 1. Start the Backend
```powershell
cd "cloud-cost optimizer/backend"
.\.venv\Scripts\uvicorn.exe app.main:app --port 8000
```

### 2. Start the Frontend
```powershell
cd "cloud-cost optimizer/frontend"
npm run dev
```

### 3. Open in Browser
**[http://localhost:5173](http://localhost:5173)**

### 4. Login Credentials
| Field | Value |
|---|---|
| **Email** | `nihal@example.com` |
| **Password** | `Nihal@2024` |

---

## 🧠 Why Data Shows Even Without AWS Credentials

The dashboard's KPIs, charts, resource tables, forecasts, recommendations, and anomalies are all **served from PostgreSQL** — not live from AWS. This is by design:

1. **Performance** — DB queries are milliseconds; AWS API calls take seconds.
2. **Reliability** — Dashboard works even if AWS is temporarily unreachable.
3. **Historical data** — Metrics are stored over time for trend analysis and ML training.

The only feature that **requires live AWS credentials** is the **S3 Buckets panel** at the bottom of the Dashboard (the real-time scanner).

To reset/clear the database data:
```sql
-- Connect: psql -U cloudpilot -d cloudpilot
TRUNCATE cloud_resources, cloud_metrics, forecasts, recommendations, alerts CASCADE;
```

---

## 📊 API Endpoints Reference

| Endpoint | Description |
|---|---|
| `POST /api/v1/auth/login` | Authenticate and get JWT token |
| `GET  /api/v1/dashboard/summary` | KPIs: cost, resources, anomalies, forecasts |
| `GET  /api/v1/resources` | Paginated cloud resource inventory |
| `GET  /api/v1/forecast` | Cost forecast time series |
| `GET  /api/v1/recommendations` | AI cost optimization recommendations |
| `GET  /api/v1/anomalies` | Spend & metric anomaly alerts |
| `GET  /api/v1/aws/s3-buckets` | ★ **Live AWS S3 scan** (requires credentials) |
| `GET  /api/v1/reports` | Generated cost reports |
| `GET  /api/v1/health` | Backend health check |

Interactive API docs: **[http://localhost:8000/docs](http://localhost:8000/docs)**

---

## 🤖 ML / AI Features

| Feature | Algorithm | Description |
|---|---|---|
| **Cost Forecasting** | Time-series regression | 30-day cost predictions with confidence bounds |
| **Anomaly Detection** | Isolation Forest | Detects spend spikes vs. 7-day rolling baseline |
| **Rightsizing** | Utilization analysis | Identifies idle/over-provisioned resources |
| **Savings Plans** | Reserved instance modeling | Recommends commitment-based discounts |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 18, TypeScript, Vite, TanStack Query, Recharts |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy, Pydantic v2 |
| **Database** | PostgreSQL 15 |
| **Cache** | Redis |
| **AWS SDK** | boto3 |
| **ML** | scikit-learn (Isolation Forest, time-series) |
| **Auth** | JWT (RS256), bcrypt |

---

## 📝 Notes

- The **S3BucketsPanel** handles empty buckets gracefully — `0 objects / 0 B` is displayed instead of filtering them out.
- The backend uses a **Redis cache** for dashboard summaries. If you seed new data, the cache auto-expires after 60 seconds, or you can restart the backend to clear it immediately.
- AWS credentials are stored only in `backend/.env` — never committed to version control.
