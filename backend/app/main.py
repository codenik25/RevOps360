"""RevOps360 FastAPI application entrypoint."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from backend.app.api.routes import (
    customers,
    data_quality,
    executive,
    health,
    operations,
    retention,
    revenue,
)
from backend.app.core.config import get_logger, get_settings

logger = get_logger("revops360.api")


def create_app() -> FastAPI:
    """Create and configure the RevOps360 FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.api_version,
        description=(
            "Governed REST API exposing RevOps360 PostgreSQL 16 marts views and tables. "
            "All figures derive from the synthetic RavenStack SaaS dataset (2023-01 to 2024-12)."
        ),
        openapi_url=f"{settings.api_prefix}/openapi.json",
        docs_url=f"{settings.api_prefix}/docs",
        redoc_url=f"{settings.api_prefix}/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, dict) else {"code": "HTTP_ERROR", "message": str(exc.detail)}
        return JSONResponse(status_code=exc.status_code, content={"error": detail})

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        first_err = exc.errors()[0] if exc.errors() else {}
        loc = ".".join(str(x) for x in first_err.get("loc", []))
        msg = first_err.get("msg", "Invalid request parameter.")
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "VALIDATION_ERROR", "message": f"{loc}: {msg}" if loc else msg}},
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_exception_handler(_request: Request, _exc: SQLAlchemyError) -> JSONResponse:
        logger.exception("Database query failed cleanly without leaking credentials.")
        return JSONResponse(
            status_code=503,
            content={"error": {"code": "DATABASE_ERROR", "message": "Unable to complete analytics query."}},
        )

    for router in (
        health.router,
        executive.router,
        revenue.router,
        customers.router,
        retention.router,
        operations.router,
        data_quality.router,
    ):
        app.include_router(router, prefix=settings.api_prefix)

    return app


app = create_app()
