import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.paths import ITEMS, path_display, path_from_json, path_to_json
from app.core.inference import infer, infer_many, merge, schema_hash


def test_health():
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "application": "Drift"}


@pytest.mark.parametrize("key", ["a.b", "a/b", "[]", "first name", "雪", "*", 'a"b'])
def test_literal_keys(key):
    path = ("orders", ITEMS, key)
    stored = ["orders", {"items": True}, key]
    assert path_to_json(path) == stored
    assert path_from_json(json.loads(json.dumps(stored))) == path
    assert path_display(path) == "orders[][" + json.dumps(key, ensure_ascii=False) + "]"


def test_display():
    assert path_display(()) == "(root)"
    assert path_display(("user", "name")) == "user.name"
    assert path_display(("orders", ITEMS, "id")) == "orders[].id"


def test_scalar_types():
    result = infer_many([True, 1, 1.5, None, "hi"])
    assert result == {"samples": 5, "root": {"seen": 5, "types": {
        "boolean": 1, "number": 2, "null": 1, "string": 1}}}


def test_parent_presence():
    root = infer_many([{"p": {"k": None}}, {"p": {}}, {"p": None}, {}])["root"]
    parent = root["properties"]["p"]
    child = parent["properties"]["k"]
    assert child == {"seen": 1, "types": {"null": 1}}
    assert parent["seen"] == 3
    assert child["seen"] / parent["types"]["object"] == 0.5


def test_mixed_array():
    node = infer_many([[{"id": 1}, {}, True], [], [None]])["root"]
    assert node["empty_arrays"] == 1
    items = node["items"]
    assert items["seen"] == 4
    assert items["types"] == {"object": 2, "boolean": 1, "null": 1}
    assert items["properties"]["id"]["seen"] == 1


def test_empty_containers():
    assert infer([]) == {"seen": 1, "types": {"array": 1}, "items": None, "empty_arrays": 1}
    assert infer({}) == {"seen": 1, "types": {"object": 1}, "properties": {}}


def test_associativity():
    a, b, c = map(infer, [{"x": [None]}, {"x": [], "y": {}}, {"x": [{"z": 1}]}])
    assert merge(merge(a, b), c) == merge(a, merge(b, c))


def test_hash():
    sample = {"a": [1], "b": False}
    h = schema_hash(infer(sample))
    assert h == schema_hash(infer_many([sample, sample, {"b": True, "a": [4, 5]}])["root"])
    assert h != schema_hash(infer({"a": ["1"], "b": False}))
    assert h != schema_hash(infer({"c": [1], "b": False}))


def test_limits():
    assert infer([0] * 50 + ["outside"])["items"]["types"] == {"number": 50}
    value = 1
    for _ in range(33):
        value = {"child": value}
    node = infer(value)
    for _ in range(32):
        node = node["properties"]["child"]
    assert node["depth_limit_hit"]
    assert node["properties"] == {}
