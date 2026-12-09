import gzip
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.database import transaction
from app.main import app
from app.models import Observation
from app.services import proxy


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DRIFT_DB_PATH", str(tmp_path / "monitor.db"))
    with TestClient(app) as client:
        yield client


def observe(client, body, status=200, path="/users/1"):
    response = client.post(
        "/api/observations",
        json=dict(
            project_id=1,
            method="GET",
            path=path,
            status_code=status,
            media_type="application/json; charset=utf-8",
            body=body,
        ),
    )
    assert response.status_code == 200, response.text
    return response.json()["variant_id"]


def test_lifecycle(client, tmp_path):
    secret = "unique-value-that-must-never-be-persisted"
    for i in range(3):
        vid = observe(
            client, {"age": i, "name": secret}, path=f"/users/{i}?secret={secret}"
        )
    other = observe(client, {"error": secret}, 404)
    assert other != vid
    detail = f"/api/variants/{vid}"
    v1 = client.get(detail).json()["candidate"]
    assert (
        v1["sample_count"] == 3 and v1["schema_json"]["properties"]["age"]["seen"] == 3
    )
    with transaction(app.state.engine) as db:
        (row,) = db.scalars(select(Observation).filter_by(variant_id=vid))
        assert row.count == 3
    assert (
        client.post(f"/api/baselines/{v1['id']}/approve").json()["status"] == "active"
    )
    candidate = client.post(detail + "/candidate").json()
    assert candidate["version"] == 2 and candidate["sample_count"] == 0
    assert client.post(f"/api/baselines/{candidate['id']}/approve").status_code == 409
    for _ in range(2):
        observe(client, {"age": "twenty", "name": secret})
    changed = client.get(detail).json()
    assert changed["active"]["schema_json"] == v1["schema_json"]
    assert changed["candidate"]["sample_count"] == 2
    (finding,) = client.get(
        "/api/findings", params=dict(variant_id=vid, severity="high", status="open")
    ).json()
    assert finding["occurrences"] == 2 and finding["category"] == "type_changed"
    dashboard = client.get("/api/dashboard").json()
    assert dashboard == dict(
        endpoints_monitored=2,
        responses_analysed=6,
        endpoints_with_open_drift=1,
        open_high_severity_findings=1,
        candidates_awaiting_approval=2,
        last_observation_time=changed["last_seen"],
        invalid_json=0,
    )
    assert client.get(detail + "/report?format=json").json()["findings"] == [finding]
    assert (
        client.get(f"/api/baselines/{v1['id']}/diff/{candidate['id']}").json()["status"]
        == "drift_detected"
    )
    assert client.post(f"/api/baselines/{candidate['id']}/approve").status_code == 200
    history = client.get(detail + "/baselines").json()
    assert [b["status"] for b in history] == ["active", "superseded"]
    assert client.get("/api/findings").json()[0]["review_status"] == "resolved"
    response = client.patch(
        f"/api/findings/{finding['id']}", json={"review_status": "acknowledged"}
    )
    assert response.json()["review_status"] == "acknowledged"
    assert secret.encode() not in (tmp_path / "monitor.db").read_bytes()


def test_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("DRIFT_DB_PATH", str(tmp_path / "restart.db"))
    with TestClient(app) as first:
        observe(first, {"id": 1})
        engine = app.state.engine
    with TestClient(app) as fresh:
        assert app.state.engine is not engine
        assert len(fresh.get("/api/projects").json()) == 1
        assert fresh.get("/api/dashboard").json()["responses_analysed"] == 1


def test_project_and_discard(client):
    project = {"name": "local", "upstream_base_url": "http://localhost:9876"}
    pid = client.post("/api/projects", json=project).json()["id"]
    assert client.post("/api/projects", json=project).status_code == 409
    assert (
        client.post(
            f"/api/projects/{pid}/routes",
            json={"method": "GET", "template": "/items/{id}"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/observations",
            content=b"{",
            headers={"content-type": "application/json"},
        ).status_code
        == 422
    )
    vid = observe(client, 3, path="/literal")
    assert client.get(f"/api/variants/{vid}").json()["route_template"] == "/literal"
    assert client.delete(f"/api/variants/{vid}/candidate").status_code == 200
    assert client.get(f"/api/variants/{vid}").json()["status"] == "unbaselined"


def test_concurrent_merge(client):
    with ThreadPoolExecutor(4) as pool:
        ids = list(pool.map(lambda i: observe(client, {"age": i}), range(8)))
    assert len(set(ids)) == 1
    assert (
        client.get(f"/api/variants/{ids[0]}").json()["candidate"]["sample_count"] == 8
    )


@pytest.fixture
def upstream(client):
    clients = []

    def install(handler):
        mock = httpx.AsyncClient(transport=httpx.MockTransport(handler), timeout=10)
        clients.append(mock)
        app.state.client = mock

    yield install
    for mock in clients:
        client.portal.call(mock.aclose)


def test_forward(client, upstream):
    body = b'{"ok":true}'

    def handler(req):
        assert str(req.url) == "http://127.0.0.1:8001/users/1?q=a%2Fb&q=x"
        assert req.method == "PATCH" and req.content == b"payload"
        assert req.headers["x-end"] == "yes" and req.headers["host"] == "127.0.0.1:8001"
        assert not {"x-remove", "proxy-test", "keep-alive", "te"} & set(req.headers)
        return httpx.Response(
            201,
            content=gzip.compress(body),
            headers=[
                ("Content-Type", "application/problem+json"),
                ("Content-Encoding", "gzip"),
                ("Connection", "X-Remove"),
                ("X-Remove", "bad"),
                ("X-End", "ok"),
                ("Set-Cookie", "a=1"),
                ("Set-Cookie", "b=1"),
            ],
        )

    upstream(handler)
    r = client.patch(
        "/proxy/demo/users/1?q=a%2Fb&q=x",
        content=b"payload",
        headers={
            "Connection": "x-remove",
            "X-Remove": "bad",
            "Proxy-Test": "bad",
            "Keep-Alive": "bad",
            "TE": "trailers",
            "X-End": "yes",
        },
    )
    assert r.status_code == 201 and r.content == body
    assert r.headers["x-end"] == "ok" and r.headers.get_list("set-cookie") == [
        "a=1",
        "b=1",
    ]
    assert not {"content-encoding", "connection", "x-remove"} & set(r.headers)
    assert int(r.headers["content-length"]) == len(body)
    assert client.get("/api/dashboard").json()["responses_analysed"] == 1


def test_skip_and_failures(client, upstream, monkeypatch):
    url = "/proxy/demo/users/1"

    def down(req):
        raise httpx.ConnectError("offline")

    upstream(down)
    assert client.get("/proxy/unknown/users/1").status_code == 404
    assert client.get(url).json()["error"]["code"] == "upstream_unavailable"
    assert client.get(url).status_code == 502
    upstream(lambda req: httpx.Response(302, headers={"Location": "/next"}))
    redirect = client.get(url, follow_redirects=False)
    assert redirect.status_code == 302 and redirect.headers["location"] == "/next"
    for media, body in [
        ("text/plain", b"ok"),
        ("application/json", b"{"),
        ("application/json", b'"' + b"x" * proxy.MAX_ANALYSIS_BYTES + b'"'),
    ]:
        upstream(
            lambda req: httpx.Response(
                200, content=body, headers={"Content-Type": media}
            )
        )
        assert client.get(url).content == body
    dashboard = client.get("/api/dashboard").json()
    assert dashboard["invalid_json"] == 1 and dashboard["responses_analysed"] == 0

    def fail(*args):
        raise RuntimeError("monitor unavailable")

    monkeypatch.setattr(proxy, "ingest", fail)
    upstream(lambda req: httpx.Response(202, json={"still": "delivered"}))
    r = client.get(url)
    assert r.status_code == 202 and r.json() == {"still": "delivered"}


def test_demo_scenarios_and_report(client, upstream, monkeypatch):
    import importlib.util
    from typing import get_args
    from app.core.inference import infer, schema_hash

    directory = Path(__file__).resolve().parents[2] / "demo-api"
    monkeypatch.syspath_prepend(str(directory))
    spec = importlib.util.spec_from_file_location("drift_demo", directory / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with TestClient(module.app) as demo:
        for path in ("/users/1", "/products/1", "/orders/1"):
            demo.post("/scenario", json={"name": "original"})
            first = demo.get(path).json()
            assert demo.get(path).json() != first
            for name in get_args(module.Scenario):
                assert demo.post("/scenario", json={"name": name}).json() == {
                    "name": name
                }
                shape = schema_hash(infer(demo.get(path).json()))
                assert (shape == schema_hash(infer(first))) == (name == "original")
        demo.post("/scenario", json={"name": "original"})

        def relay(req):
            reply = demo.get(req.url.path)
            return httpx.Response(reply.status_code, json=reply.json())

        upstream(relay)
        for _ in range(3):
            assert client.get("/proxy/demo/users/1").status_code == 200
        (variant,) = client.get("/api/variants").json()
        detail = f"/api/variants/{variant['id']}"
        baseline = client.get(detail).json()["candidate"]
        assert baseline["sample_count"] == 3
        assert (
            client.post(f"/api/baselines/{baseline['id']}/approve").status_code == 200
        )
        demo.post("/scenario", json={"name": "type_change"})
        assert isinstance(client.get("/proxy/demo/users/1").json()["age"], str)
        (finding,) = client.get(detail + "/report").json()["findings"]
        assert (finding["path_display"], finding["severity"]) == ("age", "high")
