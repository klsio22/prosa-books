"""Job worker. The queue itself (PostgreSQL, SKIP LOCKED, heartbeat) comes in the backend PR.

For now the worker waits for the database, reports that it is ready and stays idle,
so the Compose stack already has its final shape.
"""

import logging
import signal
import threading

from .config import Settings
from .db import database_ok

log = logging.getLogger("audiobooks.worker")


def run(settings: Settings, stop: threading.Event, retry_seconds: float = 2.0) -> None:
    while not stop.is_set() and not database_ok(settings.database_url):
        log.info("waiting for the database")
        stop.wait(retry_seconds)
    if stop.is_set():
        return
    log.info("worker ready; no job queue yet (backend PR)")
    stop.wait()
    log.info("worker stopped")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda *_: stop.set())
    run(Settings.from_env(), stop)


if __name__ == "__main__":
    main()
