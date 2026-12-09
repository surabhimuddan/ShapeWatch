from fastapi import FastAPI

app = FastAPI(title="Drift")


@app.get("/api/health")
def health():
    return {"status": "ok", "application": "Drift"}


from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from .routes.compare import router

app.include_router(router)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    return JSONResponse({"error": {"code": "invalid_request", "message": "Check the JSON and required fields."}}, 422)


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    codes = {400: "bad_request", 404: "not_found", 405: "method_not_allowed",
             413: "body_too_large", 422: "invalid_request"}
    return JSONResponse({"error": {"code": codes.get(exc.status_code, "http_error"),
                                    "message": exc.detail}}, exc.status_code, headers=exc.headers)
