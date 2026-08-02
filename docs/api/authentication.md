# Authentication

## Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/v1/auth/register` | Public | Create org + owner |
| POST | `/api/v1/auth/login` | Public | Issue tokens |
| POST | `/api/v1/auth/refresh` | Public (refresh token) | Rotate tokens |
| POST | `/api/v1/auth/logout` | Public (refresh token) | Revoke refresh |
| POST | `/api/v1/auth/logout-all` | Bearer | Revoke all sessions |
| GET | `/api/v1/auth/me` | Bearer (User) | Current profile |
| GET | `/api/v1/auth/admin/ping` | Bearer (Admin) | Admin RBAC check |

## RBAC

| API role | DB roles |
|----------|----------|
| Admin | `owner`, `admin` |
| User | `owner`, `admin`, `analyst`, `viewer` |

Self-registration creates an `owner` (Admin) account for the new organization.

## Tokens

- **Access token**: JWT (`sub`, `org`, `role`, `type=access`), short-lived
- **Refresh token**: opaque secret, SHA-256 stored in `refresh_tokens`, rotatable
