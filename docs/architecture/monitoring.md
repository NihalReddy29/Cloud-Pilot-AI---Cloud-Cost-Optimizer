# Monitoring & Observability — CloudPilot AI

## Stack

| Component | Role | Local URL |
|-----------|------|-----------|
| **Prometheus** | Metrics scrape / store | http://localhost:9090 |
| **Grafana** | Dashboards | http://localhost:3000 (`admin` / `admin`) |
| **OpenTelemetry Collector** | OTLP receive + export | `:4317` gRPC, `:4318` HTTP |
| **Jaeger** | Trace UI | http://localhost:16686 |
| **API `/metrics`** | Prometheus exposition | http://localhost:8000/metrics |

## Health checks

| Endpoint | Purpose |
|----------|---------|
| `GET /api/v1/health` / `/live` | Liveness |
| `GET /api/v1/health/ready` | Aggregate readiness (Postgres + Redis required) |
| `GET /api/v1/health/db` | PostgreSQL |
| `GET /api/v1/health/cache` | Redis |
| `GET /api/v1/health/aws` | AWS STS (optional) |
| `GET /api/v1/health/ml` | ML artifacts |

## Metrics

- HTTP RED metrics via custom middleware (`/metrics`):
  - `http_requests_total{method,path,status}`
  - `http_request_duration_seconds{method,path}`
  - `cloudpilot_http_requests_inprogress{method}`
- Domain gauges/counters in `app/observability/metrics.py`:
  - `cloudpilot_component_up{component=…}`
  - `cloudpilot_reports_generated_total`
  - `cloudpilot_http_exceptions_total`

## Logging

- `LOG_FORMAT=text|json` (Compose defaults to `json`)
- Access logs include `request_id`, `duration_ms`, `status_code`
- When OTel is on, log records gain `trace_id` / `span_id`

## Tracing

Set `OTEL_ENABLED=true` and `OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4318`.

Spans export over OTLP/HTTP → Collector → Jaeger.

## Bring up

```bash
docker compose --profile observability up --build
```

Grafana provisioned dashboard: **CloudPilot API**. See also `docs/architecture/docker.md`.
