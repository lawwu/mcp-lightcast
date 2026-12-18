"""Bundled skills are served, valid, and only reference tools and skills that exist."""

import re

import httpx
import pytest
from fastmcp import Client
from fastmcp.skills.skill import Skill

from mcp_lightcast.apis.base import RequestRuntime
from mcp_lightcast.server import SKILLS_DIR, create_server, mcp

EXPECTED_SKILLS = {
    "career-transition-plan",
    "core-lmi-analysis",
    "lightcast-access-check",
    "regional-demand-brief",
    "role-profile",
    "skills-from-text",
}
# Backticked names with these prefixes are tool calls; other names are parameters
# or result fields.
TOOL_PREFIXES = (
    "analyze_",
    "bulk_",
    "classify_",
    "extract_",
    "find_",
    "get_",
    "list_",
    "map_",
    "normalize_",
    "query_",
    "search_",
)


def frontmatter(text: str) -> dict:
    """Parse frontmatter the way the server does, so tests and serving agree."""
    return dict(Skill.from_files({"SKILL.md": text}).manifest.frontmatter.root)


@pytest.fixture(scope="module")
def skill_texts() -> dict[str, str]:
    return {
        folder.name: (folder / "SKILL.md").read_text()
        for folder in SKILLS_DIR.iterdir()
        if (folder / "SKILL.md").is_file()
    }


def test_expected_skills_are_bundled(skill_texts):
    assert set(skill_texts) == EXPECTED_SKILLS


async def test_skills_are_served_without_credentials_or_upstream_access(monkeypatch):
    monkeypatch.delenv("LIGHTCAST_CLIENT_ID", raising=False)
    monkeypatch.delenv("LIGHTCAST_CLIENT_SECRET", raising=False)

    def reject_upstream(request):
        pytest.fail("Reading a skill must not contact Lightcast")

    server = create_server(
        runtime=RequestRuntime(
            transport_factory=lambda: httpx.MockTransport(reject_upstream)
        )
    )
    assert "io.modelcontextprotocol/skills" in {
        extension.identifier for extension in server.required_extensions()
    }
    async with Client(server) as client:
        uris = {str(resource.uri) for resource in await client.list_resources()}
        for name in EXPECTED_SKILLS:
            assert f"skill://{name}/SKILL.md" in uris
            assert f"skill://{name}/_manifest" in uris
            content = await client.read_resource(f"skill://{name}/SKILL.md")
            assert frontmatter(content[0].text)["name"] == name


@pytest.mark.parametrize("name", sorted(EXPECTED_SKILLS))
def test_frontmatter_follows_agent_skills_spec(name, skill_texts):
    meta = frontmatter(skill_texts[name])
    assert meta["name"] == name
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) and len(name) <= 64
    assert 1 <= len(meta["description"]) <= 1024
    assert "Use when" in meta["description"], "descriptions should say when to load"


@pytest.mark.parametrize("name", sorted(EXPECTED_SKILLS))
async def test_skills_only_name_tools_that_exist(name, skill_texts):
    async with Client(mcp) as client:
        tools = {tool.name for tool in await client.list_tools()}
    named = set(re.findall(r"`([a-z][a-z0-9_]*)`", skill_texts[name]))
    referenced = {token for token in named if token.startswith(TOOL_PREFIXES)}
    assert referenced, "each skill should name at least one tool"
    assert referenced <= tools, sorted(referenced - tools)


@pytest.mark.parametrize("name", sorted(EXPECTED_SKILLS))
def test_skill_cross_references_exist(name, skill_texts):
    mentioned = set(
        re.findall(r"\b([a-z0-9]+(?:-[a-z0-9]+)+) skill\b", skill_texts[name])
    )
    assert mentioned <= EXPECTED_SKILLS, sorted(mentioned - EXPECTED_SKILLS)
