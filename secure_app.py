"""Bearer-authenticated ASGI entry point for ZeroKey deployments."""

import hmac
import os

from starlette.responses import JSONResponse


class APIKeyMiddleware:
    """Protect HTTP and WebSocket routes with ZERO_KEY_API_KEY."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        scope_type = scope.get("type")
        if scope_type not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        method = scope.get("method", "")
        if path == "/healthz" or (scope_type == "http" and method == "OPTIONS"):
            await self.app(scope, receive, send)
            return

        expected = os.environ.get("ZERO_KEY_API_KEY", "")
        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization", b"").decode("latin-1")
        scheme, _, supplied = authorization.partition(" ")

        if not expected:
            if scope_type == "websocket":
                await send({"type": "websocket.close", "code": 1011})
            else:
                response = JSONResponse(
                    {"detail": "Server API authentication is not configured."},
                    status_code=503,
                )
                await response(scope, receive, send)
            return

        if scheme.lower() != "bearer" or not hmac.compare_digest(supplied, expected):
            if scope_type == "websocket":
                await send({"type": "websocket.close", "code": 4401})
            else:
                response = JSONResponse(
                    {"detail": "Invalid or missing bearer token."},
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )
                await response(scope, receive, send)
            return

        await self.app(scope, receive, send)


from server.app import app as application

async def healthz():
    return {"status": "ok"}

application.add_api_route("/healthz", healthz, methods=["GET"], include_in_schema=False)
app = APIKeyMiddleware(application)
