"""Summarise observations without retaining their values."""
import hashlib
import json
from collections import Counter
from copy import deepcopy
from typing import Any

MAX_DEPTH = 32
MAX_ARRAY_ITEMS = 50
SchemaNode = dict[str, Any]
InferredSchema = dict[str, Any]


def infer(value: Any) -> SchemaNode:
    return _infer(value, 0)


def _infer(value, depth):
    kinds = {bool: "boolean", int: "number", float: "number", str: "string",
             type(None): "null", dict: "object", list: "array"}
    kind = kinds[type(value)]
    node = {"seen": 1, "types": {kind: 1}}
    if kind == "object":
        node["properties"] = {}
    if kind == "array":
        node.update(items=None, empty_arrays=int(not value))
    if depth == MAX_DEPTH and kind in ("object", "array") and value:
        node["depth_limit_hit"] = True
    elif kind == "object":
        node["properties"] = {k: _infer(v, depth + 1) for k, v in value.items()}
    elif kind == "array":
        for element in value[:MAX_ARRAY_ITEMS]:
            node["items"] = _combine(node["items"], _infer(element, depth + 1))
    return node


def _combine(left, right):
    if left is None or right is None:
        return deepcopy(right if left is None else left)
    return merge(left, right)


def merge(a: SchemaNode, b: SchemaNode) -> SchemaNode:
    types = dict(Counter(a["types"]) + Counter(b["types"]))
    node = {"seen": a["seen"] + b["seen"], "types": types}
    if "object" in types:
        left, right = a.get("properties", {}), b.get("properties", {})
        node["properties"] = {
            k: _combine(left.get(k), right.get(k)) for k in left.keys() | right.keys()
        }
    if "array" in types:
        node["items"] = _combine(a.get("items"), b.get("items"))
        node["empty_arrays"] = a.get("empty_arrays", 0) + b.get("empty_arrays", 0)
    if a.get("depth_limit_hit") or b.get("depth_limit_hit"):
        node["depth_limit_hit"] = True
    return node


def infer_many(values: list[Any]) -> InferredSchema:
    root = {"seen": 0, "types": {}}
    for value in values:
        root = merge(root, infer(value))
    return {"samples": len(values), "root": root}


def _shape(node):
    shape = {"types": sorted(node["types"])}
    if "properties" in node:
        shape["properties"] = {k: _shape(v) for k, v in node["properties"].items()}
    if node.get("items") is not None:
        shape["items"] = _shape(node["items"])
    if node.get("depth_limit_hit"):
        shape["depth_limit_hit"] = True
    return shape


def schema_hash(root: SchemaNode) -> str:
    canonical = json.dumps(_shape(root), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()
