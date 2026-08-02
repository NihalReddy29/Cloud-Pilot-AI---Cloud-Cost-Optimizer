# Performance & hardening — CloudPilot AI

## Rate limiting

Redis fixed-window limiter (`RateLimitMiddleware`):

| Scope | Default | Env |
|-------|---------|-----|
| General API | 120 req / 60s | `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS` |
| Auth (login/register/refresh) | 20 req / 60s | `RATE_LIMIT_AUTH_*` |

Client key: authenticated `sub` when present, else `X-Forwarded-For` / peer IP.  
Falls back to in-process memory if Redis is down. Exempt: health, metrics, OpenAPI/docs.

Response headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`, `Retry-After` (on 429).

## Caching

- Redis pooled clients (`REDIS_POOL_MAX_CONNECTIONS`)
- Dashboard / forecast cache services + Celery refresh job
- Health endpoints: short `Cache-Control: public, max-age=…`
- Authenticated mutating responses: `Cache-Control: no-store`

## Security headers

`SecurityHeadersMiddleware`: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, CSP, COOP; HSTS when `APP_ENV=production` or `SECURITY_HSTS_ENABLED=true`.

Nginx (prod frontend) mirrors baseline headers + gzip.

## CORS

Explicit methods/headers (not `*`), configurable origins, exposed rate-limit headers, `CORS_MAX_AGE`.

## Compression

- API: Starlette `GZipMiddleware` (`GZIP_ENABLED`, `GZIP_MINIMUM_SIZE`)
- Frontend nginx: gzip for text/JS/CSS/JSON

## Database indexing

Composite indexes (migration `a1b2c3d4e5f6_performance_indexes`) for common list/filter/sort paths:

- `cloud_resources` (org+type+status, org+cost, org+region)
- `recommendations` (org+status, org+resource, org+savings)
- `alerts` (org+status+type, org+severity+status)
- `forecasts` / `reports` (org+created / type)

```bash
cd backend && alembic upgrade head
```

## Connection pooling

| Store | Settings |
|-------|----------|
| PostgreSQL | `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`, `DB_POOL_RECYCLE`, `DB_POOL_PRE_PING` |
| Redis | `REDIS_POOL_MAX_CONNECTIONS`, timeouts, `retry_on_timeout` |

SQL echo follows `APP_DEBUG` unless `DB_ECHO` is set. Sessions use `expire_on_commit=False` to avoid extra refreshes after commit.

## Retry policies

- `app.core.retry` — exponential backoff + jitter for sync callables
- Redis health checks retry transient errors
- AWS botocore: `AWS_RETRY_MODE` / `AWS_RETRY_MAX_ATTEMPTS`
- Celery: autoretry on connection/timeouts, backoff + jitter
- Frontend axios: retries idempotent GETs on network / 429 / 5xx

## Performance checklist

1. Keep `RATE_LIMIT_ENABLED=true` in production  
2. Run Alembic for composite indexes  
3. Tune `DB_POOL_SIZE` ≈ `(2 × CPU) + disk spindles` as a starting point  
4. Enable `SECURITY_HSTS_ENABLED` only behind HTTPS  
5. Prefer dashboard/forecast cache hits (`cache_hit: true` in payloads)
