"""Application factory. The process serves the admin and the generated static site."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse

from app.build import prepare
from app.config import Settings
from app.routes import admin_router, public_router
from app.security import AdminRequired


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("X-Frame-Options", "DENY")
        if response.headers.get("content-type", "").startswith("text/html"):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; img-src 'self' data:; style-src 'self'; "
                "script-src 'self'; form-action 'self'; base-uri 'self'; "
                "frame-ancestors 'none'; object-src 'none'"
            )
        return response


def create_app(settings: Settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        prepare(settings)
        yield

    app = FastAPI(title="EU Battery Regulation compliance", lifespan=lifespan)
    app.state.settings = settings

    @app.exception_handler(AdminRequired)
    async def _admin_required(request: Request, _exc: AdminRequired):
        return RedirectResponse("/admin/login", status_code=303)

    app.include_router(admin_router)
    app.include_router(public_router)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret,
        session_cookie="battery_admin",
        max_age=12 * 60 * 60,
        same_site="lax",
        https_only=settings.secure_cookies,
    )
    return app
