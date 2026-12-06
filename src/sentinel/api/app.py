"""FastAPI application factory, W3C Trace Context middleware, CORS, & RFC 9457 error handling."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from sentinel.api.router import router
from sentinel.observability.logging import configure_logging, get_logger, set_log_context
from sentinel.observability.telemetry import parse_or_generate_traceparent
from sentinel.shared.config import Settings, get_settings
from sentinel.shared.errors import SentinelError


def create_app(settings_override: Settings | None = None) -> FastAPI:
    """Construct configured FastAPI instance with RFC 9457 error handlers."""
    settings = settings_override or get_settings()
    configure_logging(settings.log_level)
    logger = get_logger("sentinel.api")

    app = FastAPI(
        title="SENTINEL Vendor-Neutral AI Voice Safety & Governance API",
        version="1.3.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def trace_context_middleware(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        trace_id, traceparent = parse_or_generate_traceparent(request.headers.get("traceparent"))
        request.state.trace_id = trace_id
        request.state.traceparent = traceparent
        set_log_context(trace_id=trace_id, tenant_id="")
        response = await call_next(request)
        response.headers["traceparent"] = traceparent
        response.headers["X-Trace-Id"] = trace_id
        return response

    @app.exception_handler(SentinelError)
    async def sentinel_error_handler(request: Request, exc: SentinelError) -> JSONResponse:
        trace_id = getattr(request.state, "trace_id", "")
        logger.warning(
            "sentinel_domain_error",
            status_code=exc.status_code,
            error_type=exc.error_type,
            path=request.url.path,
        )
        return JSONResponse(
            status_code=exc.status_code,
            headers=exc.headers,
            media_type="application/problem+json",
            content={
                "type": exc.error_type,
                "title": exc.title,
                "status": exc.status_code,
                "detail": exc.detail,
                "instance": request.url.path,
                "trace_id": trace_id,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        trace_id = getattr(request.state, "trace_id", "")
        return JSONResponse(
            status_code=422,
            media_type="application/problem+json",
            content={
                "type": "https://sentinel.example.invalid/errors/validation-failed",
                "title": "Validation Error",
                "status": 422,
                "detail": "; ".join(
                    f"{'.'.join(str(p) for p in err.get('loc', []))}: {err.get('msg', '')}"
                    for err in exc.errors()[:5]
                ),
                "instance": request.url.path,
                "trace_id": trace_id,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        trace_id = getattr(request.state, "trace_id", "")
        logger.error(
            "sentinel_unhandled_error",
            error_type=type(exc).__name__,
            path=request.url.path,
        )
        return JSONResponse(
            status_code=500,
            media_type="application/problem+json",
            content={
                "type": "https://sentinel.example.invalid/errors/internal-error",
                "title": "Internal Server Error",
                "status": 500,
                "detail": "An unexpected internal error occurred.",
                "instance": request.url.path,
                "trace_id": trace_id,
            },
        )

    app.include_router(router)
    return app
