"""The documentation site at /docs/: static files bundled with the package.

``scripts/docs.py build`` writes the bundle, which is not in Git. Released wheels and
Docker images include it. Without one, requests go to the hosted copy instead.
"""

import base64
import hashlib
import re
from pathlib import Path
from urllib.parse import quote

from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response
from starlette.staticfiles import StaticFiles

DOCS_URL = "https://lawwu.github.io/mcp-lightcast/"
BUNDLE = Path(__file__).parent / "_docs"

_HEADERS = {
    "Cache-Control": "no-cache",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
}
_INLINE_SCRIPT = re.compile(r"<script>(.*?)</script>", re.DOTALL)


def _page_headers(html: str) -> dict[str, str]:
    """Allow this page's own inline scripts by hash, and nothing from other hosts."""
    hashes = " ".join(
        f"'sha256-{base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()}'"
        for script in dict.fromkeys(_INLINE_SCRIPT.findall(html))
    )
    return _HEADERS | {
        "Content-Security-Policy": (
            "default-src 'none'; style-src 'self' 'unsafe-inline'; "
            f"script-src 'self' {hashes}; img-src 'self' data:; "
            "connect-src 'self'; worker-src 'self'; "
            "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
        )
    }


class DocsSite:
    """Serve one bundle; the pages are read once, when the server is created."""

    def __init__(self, bundle: Path = BUNDLE) -> None:
        self._pages: dict[str, tuple[str, dict[str, str]]] = {}
        for file in bundle.rglob("index.html"):
            html = file.read_text(encoding="utf-8")
            page = file.parent.relative_to(bundle).as_posix()
            self._pages["" if page == "." else f"{page}/"] = html, _page_headers(html)
        self._files = StaticFiles(directory=bundle) if self._pages else None

    async def respond(self, request: Request) -> Response:
        """Answer /docs and /docs/{path}. Redirects are relative, for proxy prefixes."""
        path = request.path_params.get("path")
        if path is None:
            return RedirectResponse("docs/")
        if self._files is None:
            return RedirectResponse(DOCS_URL + quote(path))
        if path in self._pages:
            html, headers = self._pages[path]
            return HTMLResponse(html, headers=headers)
        if f"{path}/" in self._pages:
            return RedirectResponse(f"{path.rsplit('/', 1)[-1]}/")
        response = await self._files.get_response(path, request.scope)
        response.headers.update(_HEADERS)
        return response
