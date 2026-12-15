"""One process for the hosted site: the generated static site plus the MCP server over HTTP.

`norapi serve --site _site` serves:

- `/mcp`: the same five tools as `norapi-mcp`, over streamable HTTP, stateless and read-only.
- `/healthz`: a plain "ok" for the platform's health check.
- everything else: the files `norapi site` generated, with its 404.html for misses.

Static responses are gzipped and carry `Access-Control-Allow-Origin: *`, as GitHub Pages did,
so a browser app that fetched registry.json from the old address keeps working against the new one.
"""

from __future__ import annotations

from pathlib import Path

from starlette.applications import Starlette
from starlette.middleware.gzip import GZipMiddleware
from starlette.requests import Request
from starlette.responses import PlainTextResponse, RedirectResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# Generated pages and data change with every deploy; assets (fonts, css, js) rarely.
HTML_MAX_AGE = 300
ASSET_MAX_AGE = 86400


class _StaticHeaders:
    """Cache-Control and CORS on the static files, nothing on /mcp."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        max_age = ASSET_MAX_AGE if scope["path"].startswith("/assets/") else HTML_MAX_AGE

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start" and message["status"] < 400:
                headers = list(message.get("headers", []))
                headers.append((b"cache-control", f"public, max-age={max_age}".encode()))
                headers.append((b"access-control-allow-origin", b"*"))
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, send_with_headers)


class _CanonicalHost:
    """Send www.<host> (or any alias listed) to the canonical host, keeping path and query."""

    def __init__(self, app: ASGIApp, canonical_host: str, aliases: set[str]) -> None:
        self.app = app
        self.canonical_host = canonical_host
        self.aliases = aliases

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            host = dict(scope["headers"]).get(b"host", b"").decode("latin-1").split(":")[0]
            if host.lower() in self.aliases:
                target = Request(scope).url.replace(scheme="https", hostname=self.canonical_host)
                await RedirectResponse(str(target), status_code=308)(scope, receive, send)
                return
        await self.app(scope, receive, send)


async def _healthz(_: Request) -> PlainTextResponse:
    return PlainTextResponse("ok")


def create_app(site_dir: Path, canonical_host: str | None = None) -> ASGIApp:
    from norapi.mcp_server import mcp

    if not (site_dir / "index.html").exists():
        raise FileNotFoundError(f"{site_dir}/index.html missing; run `norapi site` first")

    # Stateless JSON: every request stands alone, so any replica can answer and a restart
    # drops nothing. Host checks guard local servers against DNS rebinding; this one is public
    # and read-only, so host="0.0.0.0" leaves them off.
    app: Starlette = mcp.streamable_http_app(
        streamable_http_path="/mcp", stateless_http=True, json_response=True, host="0.0.0.0"
    )
    app.router.routes.append(Route("/healthz", _healthz))
    app.router.routes.append(
        Mount(
            "/",
            app=GZipMiddleware(
                _StaticHeaders(StaticFiles(directory=site_dir, html=True)), minimum_size=1024
            ),
        )
    )
    if canonical_host:
        return _CanonicalHost(app, canonical_host, {f"www.{canonical_host}"})
    return app


def run(site_dir: Path, host: str, port: int, canonical_host: str | None) -> None:
    import uvicorn

    uvicorn.run(
        create_app(site_dir, canonical_host),
        host=host,
        port=port,
        proxy_headers=True,
        forwarded_allow_ips="*",  # behind the platform's proxy; it sets X-Forwarded-*
        log_level="info",
    )
