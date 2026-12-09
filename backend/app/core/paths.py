import json
import re
from enum import Enum


class Marker(Enum):
    ITEMS = "items"


ITEMS = Marker.ITEMS
Path = tuple[str | Marker, ...]


def path_to_json(path: Path) -> list:
    return [{"items": True} if key is ITEMS else key for key in path]


def path_from_json(parts: list) -> Path:
    def decode(part):
        if isinstance(part, str):
            return part
        if isinstance(part, dict) and set(part) == {"items"} and part["items"] is True:
            return ITEMS
        raise ValueError("Invalid path segment")

    return tuple(decode(part) for part in parts)


def path_display(path: Path) -> str:
    result = ""
    for key in path:
        if key is ITEMS:
            result += "[]"
        elif re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]*", key):
            result += ("." if result else "") + key
        else:
            result += "[" + json.dumps(key, ensure_ascii=False) + "]"
    return result or "(root)"
