"""Serve the built site and the API together on one address, as Vercel does.

cd api && uv run python ../scripts/preview.py
"""

import sys
from pathlib import Path

import uvicorn
from starlette.requests import Request
from starlette.responses import FileResponse
from starlette.types import Receive, Scope, Send

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))

from main import app as api  # noqa: E402

DIST = (ROOT / "web" / "dist").resolve()


async def preview(scope: Scope, receive: Receive, send: Send) -> None:
    if scope["type"] != "http" or scope["path"].startswith("/v1"):
        await api(scope, receive, send)
        return
    path = Request(scope).url.path.strip("/")
    for file in (DIST / path / "index.html", DIST / path):
        if file.is_file() and file.resolve().is_relative_to(DIST):
            await FileResponse(file)(scope, receive, send)
            return
    await FileResponse(DIST / "404.html", 404)(scope, receive, send)


if __name__ == "__main__":
    uvicorn.run(preview, host="127.0.0.1", port=4400, log_level="warning")
