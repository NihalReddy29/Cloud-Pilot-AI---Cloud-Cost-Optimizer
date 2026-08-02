# Contributing to CloudPilot AI

Thanks for helping improve CloudPilot. This guide covers how to propose changes safely and consistently.

## Code of conduct

Be respectful in issues, reviews, and discussions. Assume good intent; focus feedback on the code.

## Getting started

1. Fork / clone the repository  
2. Follow the [Developer guide](docs/developer-guide.md) for local setup  
3. Create a branch: `git checkout -b feat/short-description`

## What to work on

- Bugs and flaky tests  
- Docs clarity  
- Performance / security hardening  
- ML evaluation or API gaps  

Open an issue first for large architectural changes.

## Development workflow

1. **Branch** from `main` or `develop`  
2. **Implement** with focused commits  
3. **Test** locally:

   ```bash
   cd backend && ruff check app tests alembic && ruff format --check app tests alembic && pytest -q
   cd ../frontend && npm run lint && npm test && npm run build
   ```

4. **Document** user-facing or API changes under `docs/`  
5. **Open a PR** with a clear summary and test plan

## Pull request checklist

- [ ] Title describes *why* (not only *what*)  
- [ ] Linked issue (if any)  
- [ ] Backend: Ruff clean; tests added/updated  
- [ ] Frontend: lint + unit tests; e2e if UI flows change  
- [ ] Migrations reviewed (no accidental drops)  
- [ ] No secrets in the diff (`.env`, keys, tokens)  
- [ ] Docs updated when behavior or APIs change  

CI workflows (**CI**, **Security**) must be green. See [ci-cd.md](docs/architecture/ci-cd.md).

## Commit messages

Prefer short, imperative subjects:

- `fix: commit report rows so downloads succeed`
- `feat: add Redis rate limiting middleware`
- `docs: add deployment guide`

Avoid bundling unrelated refactors with feature work.

## Style

| Area | Tool / rule |
|------|-------------|
| Python | Ruff (`backend/ruff.toml`) |
| TypeScript | `tsc -b`, Oxlint |
| API errors | Stable `{ error, code, details, request_id }` envelope |
| Tenancy | Always filter by `organization_id` |

## Security

- Never commit credentials, private keys, or production `.env`  
- Use `SECRET_KEY` / DB passwords from env or GitHub Environments  
- Report sensitive vulnerabilities privately to the maintainers when possible  

## Review expectations

Reviewers check correctness, tenancy isolation, test coverage, and operational impact (migrations, indexes, rate limits). Expect at least one approval before merge to `main`.

## License

Contributions are submitted under the project’s proprietary license terms unless otherwise agreed in writing.
