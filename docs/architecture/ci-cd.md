# CI/CD — GitHub Actions

## Workflows

| Workflow | File | Triggers | Purpose |
|----------|------|----------|---------|
| **CI** | `.github/workflows/ci.yml` | PR / push `main`·`develop` | Lint → test → build + artifacts |
| **Security** | `.github/workflows/security.yml` | PR / push / weekly | CodeQL, Trivy FS, audits, Gitleaks |
| **Docker** | `.github/workflows/docker.yml` | `main` / tags `v*` / PR (paths) | Build & push GHCR images |
| **Deploy** | `.github/workflows/deploy.yml` | After Docker on `main`, tags, manual | Staging/production deploy |

## CI jobs

1. **Lint** — Ruff (backend), Oxlint + `tsc` (frontend)
2. **Test** — Pytest (+ Postgres/Redis services), Vitest coverage, Playwright e2e
3. **Build** — Frontend `dist`, backend import check + source tarball
4. **Artifacts** — coverage XML/HTML, Playwright report, `frontend-dist`, `backend-src`

## Docker

Images published to GitHub Container Registry:

- `ghcr.io/<owner>/cloudpilot-backend`
- `ghcr.io/<owner>/cloudpilot-frontend`

Tags: branch name, `sha-<short>`, semver (on `v*`), `latest` on default branch.

Digest files upload as artifacts; Trivy scans pushed images.

## Deploy

Creates a **deploy manifest** artifact always.

Remote SSH deploy runs when these **environment secrets** are set:

| Secret | Purpose |
|--------|---------|
| `DEPLOY_HOST` | SSH host |
| `DEPLOY_USER` | SSH user |
| `DEPLOY_SSH_KEY` | Private key |
| `DEPLOY_PATH` | Remote app directory (compose / `scripts/deploy.sh`) |
| `GHCR_PULL_TOKEN` | Optional PAT to pull private GHCR packages |

GitHub Environments: create `staging` and `production` (optional protection rules). Set variable `APP_URL` for the environment URL in the Actions UI.

Manual: **Actions → Deploy → Run workflow**.

## Security

- Dependency Review (PRs)
- Gitleaks
- `pip-audit` / `npm audit` (reports as artifacts; high severity may warn)
- Trivy filesystem + image SARIF → code scanning
- CodeQL (JS/TS + Python)

## Local parity

```bash
# Backend lint
cd backend && pip install ruff && ruff check app tests alembic && ruff format --check app tests alembic

# Frontend lint / test / build
cd frontend && npm run lint && npx tsc -b && npm test && npm run build
```
