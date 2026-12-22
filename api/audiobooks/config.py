"""Settings read from the environment (values come from `.env` through Docker Compose)."""

import os
from dataclasses import dataclass, field
from pathlib import Path


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    # Full PostgreSQL URL. Never logged.
    database_url: str = field(repr=False, default="")
    # Built Angular files (served by the API). Missing in tests and local runs.
    web_dir: Path = Path("/app/web")
    # Host names the API answers to. The port is published only on 127.0.0.1.
    allowed_hosts: list[str] = field(default_factory=lambda: ["127.0.0.1", "localhost"])
    # Book folders (bind mount of BOOKS_HOST_DIR) and generated voice samples (models volume).
    books_dir: Path = Path("/app/books")
    samples_dir: Path = Path("/models/samples")
    # Project scripts (pdf_texto.py and friends).
    scripts_dir: Path = Path("/app/scripts")

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_url=os.environ.get("DATABASE_URL", ""),
            web_dir=Path(os.environ.get("WEB_DIR", "/app/web")),
            allowed_hosts=_split(os.environ.get("ALLOWED_HOSTS", "127.0.0.1,localhost")),
            books_dir=Path(os.environ.get("BOOKS_DIR", "/app/books")),
            samples_dir=Path(os.environ.get("SAMPLES_DIR", "/models/samples")),
            scripts_dir=Path(os.environ.get("SCRIPTS_DIR", "/app/scripts")),
        )
