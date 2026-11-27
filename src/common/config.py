"""Environment configuration and logging setup for the Telecom Data Lab."""

from dataclasses import dataclass
import logging
import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SAMPLE_DATA_DIR = PROJECT_ROOT / "data" / "sample"


@dataclass(frozen=True)
class Settings:
    """Strongly typed runtime configuration loaded from environment variables."""

    app_env: str
    log_level: str
    postgres_host: str
    postgres_port: int
    postgres_db: str
    postgres_user: str
    postgres_password: str
    dataset_preset: str

    @property
    def postgres_dsn(self) -> str:
        """Build a PostgreSQL connection URI without logging credentials."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


def load_settings(env_file: Path | None = None) -> Settings:
    """Load settings from `.env` (if present) and environment variables."""
    target_env = env_file or (PROJECT_ROOT / ".env")
    if target_env.exists():
        load_dotenv(dotenv_path=target_env, override=False)

    app_env = os.getenv("APP_ENV", "local").lower()
    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        if app_env in ("local", "test", "ci"):
            password = "telecom_dev_password_change_me"
        else:
            raise ValueError(f"POSTGRES_PASSWORD must be set when APP_ENV='{app_env}'.")

    return Settings(
        app_env=app_env,
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        postgres_host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        postgres_port=int(os.getenv("POSTGRES_PORT", "5432")),
        postgres_db=os.getenv("POSTGRES_DB", "telecom_lab"),
        postgres_user=os.getenv("POSTGRES_USER", "telecom_de"),
        postgres_password=password,
        dataset_preset=os.getenv("DATASET_PRESET", "tiny"),
    )


def configure_logging(level: str = "INFO") -> logging.Logger:
    """Configure structured console logging and return the root lab logger."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    return logging.getLogger("telecom_lab")
