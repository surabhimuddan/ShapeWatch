from sqlalchemy import func, select
from ..core.paths import ITEMS, path_to_json, path_display
from ..database import fields
from ..models import Finding
from .baselines import live


def presence(node, path=()):
    for key, child in node.get("properties", {}).items():
        child_path = path + (key,)
        yield dict(
            path=path_to_json(child_path),
            path_display=path_display(child_path),
            presence=child["seen"] / node["types"]["object"],
        )
        yield from presence(child, child_path)
    if node.get("items"):
        yield from presence(node["items"], path + (ITEMS,))


def summary(db, variant):
    active = live(db, variant.id, "active")
    candidate = live(db, variant.id, "candidate")
    count = db.scalar(
        select(func.count())
        .select_from(Finding)
        .filter_by(variant_id=variant.id, review_status="open")
    )
    return dict(
        **fields(variant),
        status="active" if active else "candidate" if candidate else "unbaselined",
        baseline_version=(active or candidate).version if active or candidate else None,
        open_finding_count=count,
    )


def detail(db, variant):
    result = summary(db, variant)
    for status in ("active", "candidate"):
        row = live(db, variant.id, status)
        result[status] = fields(row) if row else None
    preferred = result["active"] or result["candidate"]
    result["field_presence"] = (
        list(presence(preferred["schema_json"])) if preferred else []
    )
    return result
