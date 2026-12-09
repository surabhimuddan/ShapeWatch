from time import perf_counter
from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from ..database import transaction
from ..models import Project
from ..services.proxy import forward

router = APIRouter()


@router.api_route(
    "/proxy/{project}/{path:path}",
    methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE"],
)
async def proxy(project: str, path: str, request: Request):
    started = perf_counter()
    with transaction(request.app.state.engine) as db:
        target = db.scalar(select(Project).filter_by(name=project))
        if target is None:
            raise HTTPException(404, "Unknown project.")
    return await forward(request, target, path, started)
