"""Database access. The backend PR adds SQLAlchemy and Alembic; this file only checks the connection."""

import logging

import psycopg

log = logging.getLogger(__name__)


def database_ok(database_url: str, timeout_seconds: int = 2) -> bool:
    """Return True when PostgreSQL answers a trivial query."""
    if not database_url:
        return False
    try:
        with psycopg.connect(database_url, connect_timeout=timeout_seconds) as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error as exc:
        # Log the error class only: the message can contain the host or user name.
        log.warning("database check failed: %s", type(exc).__name__)
        return False
