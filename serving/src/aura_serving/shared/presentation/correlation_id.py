"""Per-request correlation id: accepted when safe, otherwise generated."""

import re
from uuid import uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

CORRELATION_ID_HEADER = "X-Correlation-Id"
_SAFE_CORRELATION_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def resolve_correlation_id(candidate: str | None) -> str:
    # `$` accepts a trailing newline, so fullmatch is used on top of the anchors.
    if candidate is not None and _SAFE_CORRELATION_ID.fullmatch(candidate):
        return candidate
    return uuid4().hex


def get_correlation_id(request: Request) -> str:
    value = request.scope.get("state", {}).get("correlation_id")
    if isinstance(value, str):
        return value
    return resolve_correlation_id(request.headers.get(CORRELATION_ID_HEADER))


class CorrelationIdMiddleware:
    """Pure ASGI middleware, so the header is also set on responses of handled errors."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        correlation_id = resolve_correlation_id(Headers(scope=scope).get(CORRELATION_ID_HEADER))
        scope.setdefault("state", {})["correlation_id"] = correlation_id

        async def send_with_header(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)[CORRELATION_ID_HEADER] = correlation_id
            await send(message)

        await self._app(scope, receive, send_with_header)
