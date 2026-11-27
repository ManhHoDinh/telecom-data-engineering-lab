"""Phase 0 environment and PostgreSQL validation script."""

from dataclasses import dataclass
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.common.config import SAMPLE_DATA_DIR, configure_logging, load_settings
from src.common.db import get_connection


EXPECTED_TABLES = (
    "regions",
    "cell_towers",
    "mobile_plans",
    "customers",
    "subscriptions",
    "usage_records",
)


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str


def check_python() -> CheckResult:
    ver = sys.version_info
    ok = (3, 11) <= (ver.major, ver.minor) < (3, 14)
    return CheckResult(
        name="Python runtime",
        passed=ok,
        detail=f"{platform.python_version()} ({sys.executable})",
    )


def check_disk_space() -> CheckResult:
    usage = shutil.disk_usage(PROJECT_ROOT)
    free_gb = usage.free / (1024**3)
    return CheckResult(
        name="Workspace disk space",
        passed=free_gb >= 2.0,
        detail=f"{free_gb:.2f} GB free at {PROJECT_ROOT.drive or PROJECT_ROOT}",
    )


def check_env_file() -> CheckResult:
    env_path = PROJECT_ROOT / ".env"
    example_path = PROJECT_ROOT / ".env.example"
    ok = env_path.exists() and example_path.exists()
    return CheckResult(
        name="Environment files",
        passed=ok,
        detail=".env and .env.example present" if ok else "Missing .env or .env.example",
    )


def check_sample_files() -> CheckResult:
    missing = [f"{t}.csv" for t in EXPECTED_TABLES if not (SAMPLE_DATA_DIR / f"{t}.csv").exists()]
    return CheckResult(
        name="Sample CSV files",
        passed=len(missing) == 0,
        detail="All 6 sample CSV files present" if not missing else f"Missing: {', '.join(missing)}",
    )


def check_docker_daemon() -> CheckResult:
    if os.getenv("CI", "").lower() == "true":
        return CheckResult(
            name="Docker daemon",
            passed=True,
            detail="Skipped in CI (PostgreSQL provided by GitHub Actions service container)",
        )
    try:
        proc = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}:{{.Status}}"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except FileNotFoundError:
        return CheckResult("Docker CLI", False, "docker executable not found in PATH")
    except subprocess.TimeoutExpired:
        return CheckResult("Docker daemon", False, "docker ps timed out")

    if proc.returncode != 0:
        return CheckResult("Docker daemon", False, proc.stderr.strip() or "docker ps failed")
    containers = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    return CheckResult(
        name="Docker daemon",
        passed=True,
        detail=f"Running ({', '.join(containers) if containers else 'no active containers'})",
    )


def check_postgres() -> list[CheckResult]:
    settings = load_settings()
    results: list[CheckResult] = []
    try:
        with get_connection(settings) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version() AS ver;")
                row = cur.fetchone()
                results.append(
                    CheckResult(
                        name="PostgreSQL connection",
                        passed=True,
                        detail=row["ver"].split(",")[0],
                    )
                )

                cur.execute(
                    """
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'telecom'
                    ORDER BY table_name;
                    """
                )
                found_tables = {r["table_name"] for r in cur.fetchall()}
                missing_tables = [t for t in EXPECTED_TABLES if t not in found_tables]
                results.append(
                    CheckResult(
                        name="Telecom schema tables",
                        passed=len(missing_tables) == 0,
                        detail=(
                            f"All {len(EXPECTED_TABLES)} tables present"
                            if not missing_tables
                            else f"Missing tables: {', '.join(missing_tables)}"
                        ),
                    )
                )

                if not missing_tables:
                    counts: list[str] = []
                    all_non_empty = True
                    for tbl in EXPECTED_TABLES:
                        cur.execute(f"SELECT COUNT(*) AS cnt FROM telecom.{tbl};")
                        cnt = int(cur.fetchone()["cnt"])
                        if cnt == 0:
                            all_non_empty = False
                        counts.append(f"{tbl}={cnt}")
                    results.append(
                        CheckResult(
                            name="Sample table row counts",
                            passed=all_non_empty,
                            detail=", ".join(counts),
                        )
                    )
    except Exception as exc:
        results.append(CheckResult("PostgreSQL connection", False, str(exc)))

    return results


def main() -> int:
    settings = load_settings()
    logger = configure_logging(settings.log_level)

    checks = [
        check_python(),
        check_disk_space(),
        check_env_file(),
        check_sample_files(),
        check_docker_daemon(),
        *check_postgres(),
    ]

    failures = 0
    for check in checks:
        status = "PASS" if check.passed else "FAIL"
        if not check.passed:
            failures += 1
        logger.info("[%s] %-25s | %s", status, check.name, check.detail)

    if failures:
        logger.error("Validation finished with %d failure(s).", failures)
        return 1
    logger.info("All %d environment checks passed.", len(checks))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
