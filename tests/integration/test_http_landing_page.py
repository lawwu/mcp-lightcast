"""The browser landing page is static, credential-free and keeps HTTP protections."""

import base64
import hashlib
import re
from importlib.metadata import version

import httpx
import pytest

from mcp_lightcast.apis.base import RequestRuntime
from mcp_lightcast.landing_page import DOCS_URL, render_landing_page
from mcp_lightcast.server import create_server, mcp


def client_for(server=mcp) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=server.http_app(host_origin_protection=True)),
        base_url="http://127.0.0.1",
    )


@pytest.mark.parametrize("path", ["/", "/docs"])
async def test_landing_page_without_credentials_or_upstream_access(path, monkeypatch):
    monkeypatch.delenv("LIGHTCAST_CLIENT_ID", raising=False)
    monkeypatch.delenv("LIGHTCAST_CLIENT_SECRET", raising=False)

    def reject_upstream(request):
        pytest.fail("Landing page must not authenticate or contact Lightcast")

    runtime = RequestRuntime(
        transport_factory=lambda: httpx.MockTransport(reject_upstream)
    )
    async with client_for(create_server(runtime=runtime)) as client:
        response = await client.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/html; charset=utf-8"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    body = response.text
    assert f"v{version('mcp-lightcast')}" in body
    assert f'href="{DOCS_URL}"' in body
    # Relative links keep working under a reverse-proxy prefix such as /lightcast/.
    assert 'href="health"' in body
    assert "data-endpoint>mcp<" in body


async def test_landing_page_script_matches_csp_hash():
    async with client_for() as client:
        response = await client.get("/")
    scripts = re.findall(r"<script>(.*?)</script>", response.text, re.S)
    assert len(scripts) == 1
    digest = base64.b64encode(hashlib.sha256(scripts[0].encode()).digest()).decode()
    assert f"'sha256-{digest}'" in response.headers["content-security-policy"]


async def test_landing_page_head_and_rejects_writes():
    async with client_for() as client:
        head = await client.head("/")
        post = await client.post("/", json={})
    assert head.status_code == 200
    assert head.content == b""
    assert post.status_code == 405
    assert set(post.headers["allow"].split(", ")) == {"GET", "HEAD"}


@pytest.mark.parametrize(
    "headers,status",
    [({"Host": "untrusted.example"}, 421), ({"Origin": "null"}, 403)],
)
async def test_landing_page_keeps_host_and_origin_protection(headers, status):
    async with client_for() as client:
        response = await client.get("/", headers=headers)
    assert response.status_code == status


def test_landing_page_escapes_server_name():
    page = render_landing_page("<script>alert(1)</script>", "1.0")
    assert "<script>alert(1)</script>" not in page
    assert "&lt;script&gt;" in page


async def test_landing_page_shows_setup_for_popular_coding_agents():
    async with client_for() as client:
        body = (await client.get("/")).text
    for command in (
        "claude mcp add --transport http lightcast",
        "codex mcp add lightcast --url",
        "pi mcp add lightcast --url",
        '"serverUrl"',
        "code --add-mcp",
        '"mcpServers"',
    ):
        assert command in body
    # Every snippet fills in this server's endpoint and has its own copy button.
    assert body.count("<span data-endpoint>mcp</span>") == 6
    assert body.count('data-copy="snip-') == 6
