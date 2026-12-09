import json
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from ..database import fields, required, session, transaction
from ..models import Project, Route
from ..schemas import ObservationInput, ProjectInput, RouteInput
from ..services.ingest import ingest
from .compare import LimitedJSONRoute

router = APIRouter(prefix="/api", route_class=LimitedJSONRoute)


@router.get("/projects")
def projects(db=Depends(session)):
    return [fields(p) for p in db.scalars(select(Project).order_by(Project.id))]


def create_unique(db, model, key, **extra):
    if db.scalar(select(model).filter_by(**key)):
        raise HTTPException(409, "Already exists.")
    row = model(**key, **extra)
    db.add(row)
    db.flush()
    return fields(row)


@router.post("/projects", status_code=201)
def project(body: ProjectInput, db=Depends(session)):
    return create_unique(
        db, Project, dict(name=body.name), upstream_base_url=str(body.upstream_base_url)
    )


@router.post("/projects/{id}/routes", status_code=201)
def route(id: int, body: RouteInput, db=Depends(session)):
    required(db, Project, id)
    return create_unique(
        db,
        Route,
        dict(project_id=id, method=body.method.upper(), template=body.template),
    )


@router.post("/observations")
def observe(body: ObservationInput, request: Request):
    state = request.app.state
    with transaction(state.engine) as db:
        required(db, Project, body.project_id)
    return ingest(
        state.engine,
        body.project_id,
        body.method,
        body.path,
        body.status_code,
        body.media_type,
        json.dumps(body.body).encode(),
        state.counters,
    )
