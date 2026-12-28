"""The server serves its own documentation, with the hosted copy as the fallback."""

import base64
import hashlib

import httpx
import pytest

from mcp_lightcast import docs_site
from mcp_lightcast.server import create_server

SCRIPT = "document.title='x'"


@pytest.fixture
def bundle(tmp_path):
    root = tmp_path / "_docs"
    for page in ("", "getting-started", "reference/tools"):
        (root / page).mkdir(parents=True, exist_ok=True)
        (root / page / "index.html").write_text(
            f"<h1>page:{page}</h1><script>{SCRIPT}</script>"
        )
    (root / "search.json").write_text("{}")
    (tmp_path / "secret.txt").write_text("outside")
    return root


def client_for(bundle, monkeypatch) -> httpx.AsyncClient:
    monkeypatch.setattr(docs_site.DocsSite.__init__, "__defaults__", (bundle,))
    app = create_server().http_app(host_origin_protection=True)
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1"
    )


@pytest.mark.parametrize("page", ["", "getting-started/", "reference/tools/"])
async def test_docs_pages(bundle, monkeypatch, page):
    async with client_for(bundle, monkeypatch) as client:
        response = await client.get(f"/docs/{page}")
        head = await client.head(f"/docs/{page}")
    assert response.status_code == head.status_code == 200
    assert f"page:{page.rstrip('/')}<" in response.text
    assert head.content == b""
    digest = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
    policy = response.headers["content-security-policy"]
    assert f"script-src 'self' 'sha256-{digest}';" in policy
    assert "frame-ancestors 'none'" in policy


@pytest.mark.parametrize(
    "path,location",
    [
        ("/docs", "docs/"),
        ("/docs/getting-started", "getting-started/"),
        ("/docs/reference/tools", "tools/"),
    ],
)
async def test_docs_redirects_are_relative_for_proxy_prefixes(
    bundle, monkeypatch, path, location
):
    async with client_for(bundle, monkeypatch) as client:
        response = await client.get(path)
    assert response.status_code == 307
    assert response.headers["location"] == location


async def test_docs_assets_and_missing_files(bundle, monkeypatch):
    async with client_for(bundle, monkeypatch) as client:
        asset = await client.get("/docs/search.json")
        missing = await client.get("/docs/nope/")
        outside = await client.get("/docs/%2e%2e/secret.txt")
        post = await client.post("/docs/")
        untrusted = await client.get("/docs/", headers={"Host": "untrusted.example"})
    assert asset.status_code == 200
    assert asset.headers["x-content-type-options"] == "nosniff"
    assert missing.status_code == outside.status_code == 404
    assert post.status_code == 405
    assert untrusted.status_code == 421


async def test_docs_without_a_bundle_redirect_to_the_hosted_site(tmp_path, monkeypatch):
    async with client_for(tmp_path / "none", monkeypatch) as client:
        response = await client.get("/docs/getting-started/")
    assert response.status_code == 307
    assert response.headers["location"] == docs_site.DOCS_URL + "getting-started/"
