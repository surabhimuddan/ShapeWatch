from fastapi import APIRouter, Depends
from sqlalchemy import select
from ..database import fields, required, session
from ..models import Finding
from ..schemas import ReviewInput
from .compare import LimitedJSONRoute

router = APIRouter(prefix="/api", route_class=LimitedJSONRoute)


@router.get("/findings")
def findings(
    variant_id: int | None = None,
    severity: str | None = None,
    status: str | None = None,
    db=Depends(session),
):
    query = select(Finding)
    for column, value in [
        (Finding.variant_id, variant_id),
        (Finding.severity, severity),
        (Finding.review_status, status),
    ]:
        if value is not None:
            query = query.where(column == value)
    return [
        fields(f)
        for f in db.scalars(query.order_by(Finding.last_seen.desc(), Finding.id))
    ]


@router.patch("/findings/{id}")
def review(id: int, body: ReviewInput, db=Depends(session)):
    row = required(db, Finding, id)
    row.review_status = body.review_status
    return fields(row)
