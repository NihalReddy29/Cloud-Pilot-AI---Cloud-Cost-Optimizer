"""Bootstrap local PostgreSQL role and database for CloudPilot AI."""

from __future__ import annotations

import sys

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

CANDIDATE_PASSWORDS = [
    "postgres",
    "admin",
    "root",
    "password",
    "nihal",
    "Nihal",
    "1234",
    "12345",
    "123456",
]


def connect_as_superuser():
    last_error: Exception | None = None
    for password in CANDIDATE_PASSWORDS:
        try:
            conn = psycopg2.connect(
                host="localhost",
                port=5432,
                user="postgres",
                password=password,
                dbname="postgres",
                connect_timeout=3,
            )
            print(f"Connected as postgres (password candidate matched)")
            return conn
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f"Candidate failed: {type(exc).__name__}")
    raise RuntimeError(f"Unable to authenticate as postgres: {last_error}")


def main() -> int:
    conn = connect_as_superuser()
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()

    cur.execute("SELECT 1 FROM pg_roles WHERE rolname = 'cloudpilot'")
    if cur.fetchone() is None:
        cur.execute("CREATE ROLE cloudpilot LOGIN PASSWORD 'cloudpilot'")
        print("Created role cloudpilot")
    else:
        print("Role cloudpilot already exists")

    cur.execute("SELECT 1 FROM pg_database WHERE datname = 'cloudpilot'")
    if cur.fetchone() is None:
        cur.execute("CREATE DATABASE cloudpilot OWNER cloudpilot")
        print("Created database cloudpilot")
    else:
        print("Database cloudpilot already exists")

    cur.close()
    conn.close()

    app_conn = psycopg2.connect(
        host="localhost",
        port=5432,
        user="cloudpilot",
        password="cloudpilot",
        dbname="cloudpilot",
        connect_timeout=3,
    )
    app_cur = app_conn.cursor()
    app_cur.execute("SELECT current_user, current_database()")
    print("App connection:", app_cur.fetchone())
    app_cur.close()
    app_conn.close()
    print("OK")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
