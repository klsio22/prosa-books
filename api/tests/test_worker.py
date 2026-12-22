import threading

from audiobooks import worker
from audiobooks.config import Settings


def test_worker_stops_while_waiting_for_database(monkeypatch):
    monkeypatch.setattr(worker, "database_ok", lambda url: False)
    stop = threading.Event()
    t = threading.Thread(target=worker.run, args=(Settings(), stop, 0.01))
    t.start()
    stop.set()
    t.join(timeout=2)
    assert not t.is_alive()
