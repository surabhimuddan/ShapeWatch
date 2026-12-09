import logging
from time import perf_counter
import httpx
from fastapi import HTTPException, Response
from starlette.concurrency import run_in_threadpool
from .ingest import ingest

logger = logging.getLogger("uvicorn.error")
MAX_ANALYSIS_BYTES = 5 * 1024 * 1024
HOP = {
    b"connection",
    b"keep-alive",
    b"te",
    b"trailer",
    b"transfer-encoding",
    b"upgrade",
    b"host",
}


def headers(raw, extra=()):
    excluded = HOP.union(extra)
    for key, value in raw:
        if key.lower() == b"connection":
            excluded.update(v.strip().lower() for v in value.split(b","))
    return [
        (k.lower(), v)
        for k, v in raw
        if k.lower() not in excluded and not k.lower().startswith(b"proxy-")
    ]


async def forward(request, project, path, started):
    state = request.app.state
    base = httpx.URL(project.upstream_base_url)
    # Replace only path/query bytes. The configured authority owns every request.
    suffix = request.scope["raw_path"].split(b"/", 3)[-1] if path else b""
    raw = base.raw_path.rstrip(b"/") + b"/" + suffix
    if request.scope["query_string"]:
        raw += b"?" + request.scope["query_string"]
    outgoing = httpx.Request(
        request.method,
        base.copy_with(raw_path=raw),
        headers=headers(request.headers.raw),
        content=await request.body(),
    )
    upstream_start = perf_counter()
    try:
        upstream = await state.client.send(outgoing, follow_redirects=False)
    except httpx.RequestError:
        raise HTTPException(502, "Upstream unavailable.") from None
    elapsed = perf_counter() - upstream_start
    body = upstream.content
    try:
        if len(body) <= MAX_ANALYSIS_BYTES:
            await run_in_threadpool(
                ingest,
                state.engine,
                project.id,
                request.method,
                "/" + path,
                upstream.status_code,
                upstream.headers.get("content-type", ""),
                body,
                state.counters,
            )
    except Exception as exc:
        logger.warning("Monitoring failed (%s)", type(exc).__name__)
    response = Response(content=body, status_code=upstream.status_code)
    response.raw_headers.extend(
        headers(upstream.headers.raw, (b"content-encoding", b"content-length"))
    )
    logger.info("Proxy overhead %.2f ms", (perf_counter() - started - elapsed) * 1000)
    return response
