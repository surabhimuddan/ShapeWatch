import subprocess
import sys

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_http():
    assert client.post("/api/infer", json={"samples":[None,1]}).json()["samples"] == 2
    body = {"before":[[{"price":1}]], "after":[[{"price":"1"}]]}
    result = client.post("/api/compare", json=body).json()
    assert result["findings"][0]["path_display"] == "[].price"
    assert client.post("/api/compare", json={"before":None,"after":None}).json()["status"] == "no_drift"
    for response, status in [
        (client.post("/api/compare",content="{",headers={"Content-Type":"application/json"}),422),
        (client.post("/api/infer",json={}),422),
        (client.post("/api/infer",content=iter([b" " * 1048576]*2+[b"x"])),413),
        (client.get("/absent"),404),
    ]:
        assert response.status_code == status
        assert set(response.json()["error"]) == {"message","code"}


def test_cors():
    for origin in ["http://localhost:5173","http://127.0.0.1:5173","https://other.example"]:
        response = client.get("/api/health",headers={"origin":origin})
        assert response.headers.get("access-control-allow-origin") == (origin if origin.startswith("http:") else None)


def test_cli(tmp_path):
    def run(*args):
        return subprocess.run([sys.executable,"-m","app.cli",*args],capture_output=True,text=True)
    doc = tmp_path/"sample.json"
    baseline = tmp_path/"baseline.json"
    doc.write_text('{"id":1}')
    assert run("infer",str(tmp_path/"sample*.json"),"-o",baseline).returncode == 0
    assert run("check",baseline,doc).returncode == 0
    doc.write_text('{"id":1,"extra":true}')
    assert run("check",baseline,doc,"--fail-on","medium").returncode == 0
    drift = run("check",baseline,doc,"--fail-on","low")
    assert drift.returncode == 1 and "field_added" in drift.stdout
    doc.write_text('{')
    assert run("check",baseline,doc).returncode == 2
