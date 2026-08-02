# Testing — CloudPilot AI

## Backend (Pytest)

```bash
cd backend
pip install -r requirements.txt
pytest -q                     # full suite + coverage
pytest -m unit -q             # unit only
pytest -m api -q              # API (TestClient)
pytest -m integration -q      # DB-backed
```

Layout:

| Path | Focus |
|------|--------|
| `tests/unit/` | Pure helpers (pagination, export, math, exceptions) |
| `tests/api/` | REST endpoints via FastAPI TestClient |
| `tests/integration/` | PostgreSQL persistence / builders |
| `tests/test_*.py` | Existing module suites (ML, auth, cache, …) |

Coverage artifacts: terminal + `coverage.xml`.

## Frontend

### Vitest + React Testing Library

```bash
cd frontend
npm ci
npm test                 # vitest run
npm run test:coverage    # v8 coverage → coverage/
```

### Playwright

```bash
npm run build
npx playwright install chromium
npm run test:e2e
```

Specs live in `frontend/e2e/`. Preview server is started by Playwright config.
