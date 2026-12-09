from fastapi import APIRouter, Depends, Request
from sqlalchemy import distinct, func, select
from ..database import session
from ..models import Baseline, Finding, Variant

router = APIRouter(prefix="/api")


@router.get("/dashboard")
def dashboard(request: Request, db=Depends(session)):
    monitored, analysed, last = db.execute(
        select(
            func.count(Variant.id),
            func.sum(Variant.observation_count),
            func.max(Variant.last_seen),
        )
    ).one()
    open_findings = select(Finding).filter_by(review_status="open").subquery()
    drift = db.scalar(select(func.count(distinct(open_findings.c.variant_id))))
    high = db.scalar(
        select(func.count())
        .select_from(open_findings)
        .where(open_findings.c.severity == "high")
    )
    pending = db.scalar(select(func.count(Baseline.id)).filter_by(status="candidate"))
    return dict(
        endpoints_monitored=monitored,
        responses_analysed=analysed or 0,
        endpoints_with_open_drift=drift,
        open_high_severity_findings=high,
        candidates_awaiting_approval=pending,
        last_observation_time=last,
        invalid_json=request.app.state.counters["invalid_json"],
    )
