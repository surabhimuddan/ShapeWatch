from fastapi import APIRouter, HTTPException, Request
from fastapi.routing import APIRoute

from ..core.comparator import report
from ..core.inference import infer_many
from ..schemas import CompareRequest, InferRequest


class LimitedJSONRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def limited(request: Request):
            body = bytearray()
            async for chunk in request.stream():
                if len(body) + len(chunk) > 2 * 1024 * 1024:
                    raise HTTPException(413, "Request exceeds 2 MiB.")
                body.extend(chunk)

            async def receive():
                return {"type": "http.request", "body": bytes(body), "more_body": False}

            return await handler(Request(request.scope, receive))

        return limited


router = APIRouter(prefix="/api", route_class=LimitedJSONRoute)


@router.post("/infer")
def infer_documents(request: InferRequest):
    return infer_many(request.samples)


def samples(value):
    if value == []:
        raise HTTPException(422, "Supply at least one sample on each side.")
    return value if isinstance(value, list) else [value]


@router.post("/compare")
def compare_documents(request: CompareRequest):
    return report(infer_many(samples(request.before)), infer_many(samples(request.after)))
