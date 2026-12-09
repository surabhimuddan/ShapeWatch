from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from .routes.compare import router

from fastapi import FastAPI

from collections import Counter
from contextlib import asynccontextmanager
from http.cookiejar import CookieJar, DefaultCookiePolicy
import httpx
from .config import database_path
from .database import open_database
from .routes import baselines, dashboard, findings, projects, proxy, variants


class NoStoredCookies(DefaultCookiePolicy):
    def set_ok(self, cookie, request):
        return False


@asynccontextmanager
async def lifespan(app):
    engine = open_database(database_path())
    try:
        async with httpx.AsyncClient(
            timeout=10,
            follow_redirects=False,
            trust_env=False,
            cookies=CookieJar(policy=NoStoredCookies()),
        ) as client:
            app.state.engine = engine
            app.state.client = client
            app.state.counters = Counter()
            yield
    finally:
        engine.dispose()


app = FastAPI(title="Drift", lifespan=lifespan)
for module in (projects, variants, baselines, findings, dashboard, proxy):
    app.include_router(module.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "application": "Drift"}


app.include_router(router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    return JSONResponse(
        {
            "error": {
                "code": "invalid_request",
                "message": "Check the JSON and required fields.",
            }
        },
        422,
    )


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    codes = {
        400: "bad_request",
        404: "not_found",
        405: "method_not_allowed",
        409: "conflict",
        502: "upstream_unavailable",
        413: "body_too_large",
        422: "invalid_request",
    }
    return JSONResponse(
        {
            "error": {
                "code": codes.get(exc.status_code, "http_error"),
                "message": exc.detail,
            }
        },
        exc.status_code,
        headers=exc.headers,
    )
