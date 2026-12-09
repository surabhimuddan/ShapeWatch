from fastapi import HTTPException
from sqlalchemy import func, select, update
from ..models import Baseline, Finding, now


def live(db, variant_id, status):
    return db.scalar(select(Baseline).filter_by(variant_id=variant_id, status=status))


def candidate(db, variant_id):
    if live(db, variant_id, "candidate"):
        raise HTTPException(409, "A candidate already exists.")
    last = db.scalar(
        select(func.max(Baseline.version)).filter_by(variant_id=variant_id)
    )
    row = Baseline(
        variant_id=variant_id,
        version=(last or 0) + 1,
        status="candidate",
        schema_json={"seen": 0, "types": {}},
        sample_count=0,
    )
    db.add(row)
    db.flush()
    return row


def approve(db, row):
    if row.status != "candidate" or not row.sample_count:
        raise HTTPException(409, "Approval requires a nonempty candidate.")
    active = live(db, row.variant_id, "active")
    if active:
        active.status = "superseded"
        db.execute(
            update(Finding)
            .filter_by(baseline_id=active.id, review_status="open")
            .values(review_status="resolved")
        )
        db.flush()
    row.status = "active"
    row.approved_at = now()
    db.flush()
    return row
