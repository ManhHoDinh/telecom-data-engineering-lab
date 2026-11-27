"""Integration tests verifying live PostgreSQL setup and idempotent loading."""

from scripts.setup.load_sample_data import load_sample_dataset
from src.common.config import load_settings
from src.common.db import get_connection


EXPECTED_ROW_COUNTS = {
    "regions": 3,
    "cell_towers": 6,
    "mobile_plans": 4,
    "customers": 10,
    "subscriptions": 12,
    "usage_records": 24,
}


def test_postgres_schema_and_idempotent_reload() -> None:
    settings = load_settings()
    with get_connection(settings) as conn:
        # Load twice to verify idempotency (no duplicate rows, no errors)
        first_load = load_sample_dataset(conn)
        second_load = load_sample_dataset(conn)
        assert first_load == second_load

        with conn.cursor() as cur:
            for table, expected_count in EXPECTED_ROW_COUNTS.items():
                cur.execute(f"SELECT COUNT(*) AS cnt FROM telecom.{table};")
                actual_count = int(cur.fetchone()["cnt"])
                assert actual_count == expected_count, f"{table} count mismatch"


def test_relational_join_query_executes() -> None:
    settings = load_settings()
    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    t.technology,
                    COUNT(*) AS record_count,
                    ROUND(SUM(u.data_mb), 2) AS total_data_mb
                FROM telecom.usage_records AS u
                JOIN telecom.cell_towers AS t
                    ON u.tower_id = t.tower_id
                GROUP BY t.technology
                ORDER BY total_data_mb DESC;
                """
            )
            rows = cur.fetchall()
            assert len(rows) >= 2
            techs = {row["technology"] for row in rows}
            assert "5G" in techs
            assert "4G_LTE" in techs
