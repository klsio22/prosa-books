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


def test_worker_ready_then_stops(monkeypatch, caplog):
    monkeypatch.setattr(worker, "database_ok", lambda url: True)
    stop = threading.Event()
    caplog.set_level("INFO")
    t = threading.Thread(target=worker.run, args=(Settings(), stop))
    t.start()
    t.join(timeout=0.2)
    stop.set()
    t.join(timeout=2)
    assert not t.is_alive()
    assert "worker ready" in caplog.text
