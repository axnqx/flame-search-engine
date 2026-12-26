"""FastAPI HTTP contract for agent-search/1."""
from __future__ import annotations
import asyncio
import json
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.config import FIND_LIMIT_BYTES, INSPECT_LIMIT_BYTES, OPEN_LIMIT_BYTES, timeout_for_url
from app.exceptions import EngineError
from app.models import ErrorResponse, FindRequest, InspectRequest, OpenRequest
from app.services.api_services import SearchService, InspectionService

app = FastAPI(title="Flame Search Engine", docs_url=None, redoc_url=None, openapi_url=None)
search_service = SearchService()
inspection_service = InspectionService()

@app.middleware("http")
async def no_redirects(request: Request, call_next):
    response = await call_next(request)
    if 300 <= response.status_code < 400:
        return JSONResponse(status_code=500, content={"error": {"code": "internal", "message": "Engine redirects are not supported."}})
    return response

def bounded_json(payload: dict, max_bytes: int) -> JSONResponse:
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(encoded) > max_bytes:
        return JSONResponse(status_code=500, content={"error": {"code": "internal", "message": "Response exceeded the contract size limit."}})
    return JSONResponse(content=payload)

async def within_contract_timeout(awaitable, url: str | None = None):
    try:
        return await asyncio.wait_for(awaitable, timeout=timeout_for_url(url))
    except TimeoutError as exc:
        raise EngineError("not_found", "The source request exceeded the engine time limit.", 504) from exc

@app.exception_handler(EngineError)
async def engine_error_handler(_request: Request, exc: EngineError):
    body = ErrorResponse(error={"code": exc.code, "message": exc.message})
    return JSONResponse(status_code=exc.status_code, content=body.model_dump(mode="json"))

@app.exception_handler(RequestValidationError)
async def validation_error_handler(_request: Request, _exc: RequestValidationError):
    body = ErrorResponse(error={"code": "unsupported", "message": "Request did not match the agent-search/1 schema."})
    return JSONResponse(status_code=400, content=body.model_dump(mode="json"))

@app.exception_handler(Exception)
async def unexpected_error_handler(_request: Request, _exc: Exception):
    body = ErrorResponse(error={"code": "internal", "message": "An internal engine error occurred."})
    return JSONResponse(status_code=500, content=body.model_dump(mode="json"))

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/find")
async def find(request: FindRequest):
    source_url = request.source.search_url if request.source else search_service.default_search_url
    response = await within_contract_timeout(search_service.find(request), source_url)
    return bounded_json(response.model_dump(mode="json"), FIND_LIMIT_BYTES)

@app.post("/inspect")
async def inspect(request: InspectRequest):
    response = await within_contract_timeout(inspection_service.inspect(request), request.url)
    return bounded_json(response.model_dump(mode="json"), INSPECT_LIMIT_BYTES)

@app.post("/open")
async def open_slice(request: OpenRequest):
    response = await within_contract_timeout(inspection_service.open(request), request.url)
    return bounded_json(response.model_dump(mode="json"), OPEN_LIMIT_BYTES)
