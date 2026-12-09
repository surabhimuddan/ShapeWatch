import json
import re
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from ..core.comparator import compare
from ..core.inference import infer, merge, schema_hash
from ..database import transaction
from ..models import Finding, Observation, Route, Variant, now
from .baselines import candidate, live


def resolve(db, project_id, method, path):
    segments = path.split("/")
    routes = db.scalars(
        select(Route.template).filter_by(project_id=project_id, method=method)
    )
    matches = []
    for template in routes:
        parts = template.split("/")
        if len(parts) == len(segments) and all(
            a == b or (b and re.fullmatch(r"\{\w+\}", a))
            for a, b in zip(parts, segments)
        ):
            matches.append((sum(a == b for a, b in zip(parts, segments)), template))
    return max(matches, default=(0, path))[1]


def increment(db, model, key, values, count):
    stamp = now()
    stmt = insert(model).values(
        **key, **values, **{count: 1}, first_seen=stamp, last_seen=stamp
    )
    stmt = stmt.on_conflict_do_update(
        index_elements=list(key),
        set_={count: getattr(model, count) + 1, "last_seen": stamp},
    )
    return db.scalar(stmt.returning(model.id))


def ingest(
    engine, project_id, method, raw_path, status_code, media_type, body_bytes, counters
):
    media = media_type.partition(";")[0].strip().lower()
    if media != "application/json" and not media.endswith("+json"):
        return {"skipped": "non_json"}
    try:
        root = infer(json.loads(body_bytes))
    except (ValueError, UnicodeError, RecursionError):
        counters.update(["invalid_json"])
        return {"skipped": "invalid_json"}
    with transaction(engine, True) as db:
        method = method.upper()
        path = raw_path.partition("?")[0].partition("#")[0]
        key = dict(
            project_id=project_id,
            method=method,
            route_template=resolve(db, project_id, method, path),
            status_code=status_code,
            media_type=media,
        )
        vid = increment(db, Variant, key, {}, "observation_count")
        increment(
            db,
            Observation,
            dict(variant_id=vid, schema_hash=schema_hash(root)),
            dict(schema_json=root),
            "count",
        )
        current = live(db, vid, "candidate")
        if current is None and db.get(Variant, vid).observation_count == 1:
            current = candidate(db, vid)
        if current:
            current.schema_json = merge(current.schema_json, root)
            current.sample_count += 1
        active = live(db, vid, "active")
        findings = (
            compare(
                {"samples": active.sample_count, "root": active.schema_json},
                {"samples": 1, "root": root},
            )
            if active
            else []
        )
        for finding in findings:
            finding["path_json"] = finding.pop("path")
            identity = dict(
                baseline_id=active.id, fingerprint=finding.pop("fingerprint")
            )
            increment(
                db, Finding, identity, dict(variant_id=vid, **finding), "occurrences"
            )
        return {"variant_id": vid, "findings": len(findings)}
