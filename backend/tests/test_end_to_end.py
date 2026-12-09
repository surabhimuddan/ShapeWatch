"""Exercise the report through two real loopback HTTP listeners and a fresh SQLite file."""
import importlib.util
import socket
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
import pytest
import uvicorn
from sqlalchemy import select

from app.database import transaction
from app.main import app
from app.models import Project


@contextmanager
def serve(application):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(application, log_level="error", ws="none"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started:
                if not thread.is_alive() or time.monotonic() >= deadline:
                    raise RuntimeError("Local test server did not start")
                time.sleep(0.01)
            yield f"http://127.0.0.1:{sock.getsockname()[1]}"
        finally:
            server.should_exit = True
            thread.join(timeout=12)
            assert not thread.is_alive()


@pytest.fixture
def live_services(tmp_path, monkeypatch):
    demo_dir = Path(__file__).resolve().parents[2] / "demo-api"
    monkeypatch.syspath_prepend(str(demo_dir))
    monkeypatch.setenv("DRIFT_DB_PATH", str(tmp_path / "walkthrough.db"))
    spec = importlib.util.spec_from_file_location("demo_e2e", demo_dir / "main.py")
    demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demo)
    with serve(demo.app) as upstream, serve(app) as drift:
        with transaction(app.state.engine, write=True) as db:
            project = db.scalars(select(Project).filter_by(name="demo")).one()
            project.upstream_base_url = upstream
        yield drift, upstream


def test_original_to_high_finding_in_export(live_services):
    drift, upstream = live_services
    with httpx.Client(base_url=drift, trust_env=False) as client:
        client.post(upstream + "/scenario", json={"name": "original"}).raise_for_status()
        for _ in range(3):
            assert isinstance(client.get("/proxy/demo/users/1").raise_for_status().json()["age"], int)
        variant, = client.get("/api/variants").raise_for_status().json()
        path = f"/api/variants/{variant['id']}"
        candidate = client.get(path).raise_for_status().json()["candidate"]
        assert candidate["sample_count"] == 3
        client.post(f"/api/baselines/{candidate['id']}/approve").raise_for_status()
        client.post(upstream + "/scenario", json={"name": "type_change"}).raise_for_status()
        assert isinstance(client.get("/proxy/demo/users/1").raise_for_status().json()["age"], str)
        finding, = client.get("/api/findings", params={"variant_id": variant["id"]}).raise_for_status().json()
        assert (finding["severity"], finding["category"], finding["path_display"]) == ("high", "type_changed", "age")
        assert client.get(path + "/report?format=json").raise_for_status().json()["findings"] == [finding]
