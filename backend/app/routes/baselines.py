from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from ..core.comparator import report
from ..database import fields, required, session
from ..models import Baseline, Variant
from ..services import baselines
from .compare import LimitedJSONRoute

router = APIRouter(prefix="/api", route_class=LimitedJSONRoute)


@router.post("/variants/{id}/candidate", status_code=201)
def start(id: int, db=Depends(session)):
    required(db, Variant, id)
    return fields(baselines.candidate(db, id))


@router.delete("/variants/{id}/candidate")
def discard(id: int, db=Depends(session)):
    row = baselines.live(db, id, "candidate")
    if not row:
        raise HTTPException(404, "No candidate exists.")
    db.delete(row)
    return {"discarded": row.id}


@router.post("/baselines/{id}/approve")
def approve(id: int, db=Depends(session)):
    return fields(baselines.approve(db, required(db, Baseline, id)))


@router.get("/variants/{id}/baselines")
def history(id: int, db=Depends(session)):
    required(db, Variant, id)
    return [
        fields(row)
        for row in db.scalars(
            select(Baseline).filter_by(variant_id=id).order_by(Baseline.version.desc())
        )
    ]


@router.get("/baselines/{a}/diff/{b}")
def diff(a: int, b: int, db=Depends(session)):
    left, right = (required(db, Baseline, i) for i in (a, b))
    if left.variant_id != right.variant_id:
        raise HTTPException(422, "Choose versions of the same variant.")
    return report(
        *(
            {"samples": row.sample_count, "root": row.schema_json}
            for row in (left, right)
        )
    )
