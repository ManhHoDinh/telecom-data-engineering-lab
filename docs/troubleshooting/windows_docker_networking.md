# Troubleshooting Case Study: ~130s PostgreSQL Connection Delay on Windows Docker

## Symptom

When running `load_sample_data.py`, `validate_env.py`, or `pytest` with `POSTGRES_HOST=localhost`, each new PostgreSQL connection took ~130 seconds before succeeding.

## Root Cause

1. `docker-compose.yml` binds IPv4 loopback explicitly: `127.0.0.1:5432:5432`.
2. On Windows 11, resolving `localhost` returns both IPv6 `::1` and IPv4 `127.0.0.1`.
3. `libpq` / `psycopg` attempted IPv6 `::1:5432` first and waited for the OS TCP timeout (~127–130s) before falling back to `127.0.0.1:5432`.

## Resolution

Set `POSTGRES_HOST=127.0.0.1` in `.env`, `.env.example`, and `src/common/config.py`. Test execution dropped from `260.33s` to `0.27s`.
