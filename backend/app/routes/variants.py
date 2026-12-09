from typing import Literal
from fastapi import APIRouter, Depends
from sqlalchemy import select
from ..database import fields, required, session
from ..models import Finding, Variant
from ..services.reports import detail, summary

router = APIRouter(prefix="/api")


@router.get("/variants")
def variants(project_id: int | None = None, db=Depends(session)):
    query = select(Variant).order_by(Variant.id)
    if project_id is not None:
        query = query.filter_by(project_id=project_id)
    return [summary(db, v) for v in db.scalars(query)]


@router.get("/variants/{id}")
def variant(id: int, db=Depends(session)):
    return detail(db, required(db, Variant, id))


@router.get("/variants/{id}/report")
def export(id: int, format: Literal["json"] = "json", db=Depends(session)):
    return {
        "variant": detail(db, required(db, Variant, id)),
        "findings": [
            fields(f) for f in db.scalars(select(Finding).filter_by(variant_id=id))
        ],
    }
