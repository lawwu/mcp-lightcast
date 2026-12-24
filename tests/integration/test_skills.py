"""Bundled skills are served, valid, and only reference things that exist.

Skills are prose, so nothing else notices when a tool, parameter or accepted
value is renamed. These tests read the backticked names in each skill and check
them against the live tool catalog.
"""

import json
import re
from collections import defaultdict

import httpx
import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError
from fastmcp.skills.client import SkillsClientExtension
from fastmcp.skills.skill import Skill

from mcp_lightcast.apis.base import RequestRuntime
from mcp_lightcast.server import create_server, mcp
from mcp_lightcast.skill_catalog import SKILLS_DIR, skill_title

EXPECTED_SKILLS = {
    "career-transition-plan",
    "core-lmi-analysis",
    "employer-profile",
    "lightcast-access-check",
    "occupation-outlook",
    "pay-analysis",
    "regional-demand-brief",
    "role-profile",
    "skills-from-text",
    "talent-supply-demand",
    "training-program-alignment",
}
# Backticked names with these prefixes are tool calls; other names are parameters
# or result fields.
TOOL_PREFIXES = (
    "analyze_",
    "bulk_",
    "classify_",
    "compare_",
    "estimate_",
    "extract_",
    "find_",
    "get_",
    "list_",
    "map_",
    "normalize_",
    "query_",
    "search_",
)
# Lightcast's own names that no tool schema lists: native filter fields, statuses
# and server resource fields. Add a name here only after checking the API reference.
UPSTREAM_NAMES = {
    "city_name",
    "company_name",
    "company_v2",
    "employment_history",
    "laa_country_name",
    "last_updated",
    "lot_specialized_occupation",
    "province_name",
    "state_name",
    "ttwa_name",
}


def frontmatter(text: str) -> dict:
    """Parse frontmatter the way the server does, so tests and serving agree."""
    return dict(Skill.from_files({"SKILL.md": text}).manifest.frontmatter.root)


def code_spans(text: str) -> list[str]:
    return [" ".join(span.split()) for span in re.findall(r"`([^`]+)`", text)]


def walk(schema):
    """Every dict nested in a JSON schema."""
    if isinstance(schema, dict):
        yield schema
        for value in schema.values():
            yield from walk(value)
    elif isinstance(schema, list):
        for value in schema:
            yield from walk(value)


def accepted_values(schema: dict) -> set | None:
    """The literals a parameter accepts, or None when it takes free text."""
    values: set = set()
    for option in schema.get("anyOf", [schema]):
        if option.get("type") == "null":
            continue
        option = option.get("items", option)
        if "enum" in option:
            values.update(option["enum"])
        elif "const" in option:
            values.add(option["const"])
        else:
            return None
    return values


@pytest.fixture(scope="module")
def skill_texts() -> dict[str, str]:
    return {
        folder.name: (folder / "SKILL.md").read_text()
        for folder in SKILLS_DIR.iterdir()
        if (folder / "SKILL.md").is_file()
    }


@pytest.fixture
async def tools() -> dict:
    async with Client(mcp) as client:
        return {tool.name: tool for tool in await client.list_tools()}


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
    async with Client(server, extensions=[SkillsClientExtension()]) as client:
        titles = {str(r.uri): r.title for r in await client.list_resources()}
        for name in EXPECTED_SKILLS:
            assert titles[f"skill://{name}/SKILL.md"] == skill_title(name)
            assert titles[f"skill://{name}/_manifest"].endswith("(file list)")
            content = await client.read_resource(f"skill://{name}/SKILL.md")
            assert frontmatter(content[0].text)["name"] == name
        # The extension checks each file it lists, so titles must not hide skills.
        assert {
            skill.frontmatter.name for skill in await client.list_skills()
        } == EXPECTED_SKILLS


async def test_tool_only_clients_can_load_every_skill(skill_texts, tools):
    schema = tools["get_analysis_skill"].input_schema["properties"]["name"]
    assert set(schema["enum"]) == EXPECTED_SKILLS
    async with Client(mcp) as client:
        assert "get_analysis_skill" in client.instructions
        for name, text in skill_texts.items():
            result = await client.call_tool("get_analysis_skill", {"name": name})
            assert result.data == text
        with pytest.raises(ToolError, match="role-profile"):
            await client.call_tool("get_analysis_skill", {"name": "../server"})


async def test_skill_tool_can_be_turned_off(monkeypatch):
    monkeypatch.setenv("MCP_SKILL_TOOL", "false")
    async with Client(create_server()) as client:
        names = {tool.name for tool in await client.list_tools()}
        assert "get_analysis_skill" not in names
        assert "get_analysis_skill" not in client.instructions
        assert "skill://" in client.instructions


def test_skill_titles_keep_acronyms():
    assert skill_title("core-lmi-analysis") == "Core LMI Analysis"


@pytest.mark.parametrize("name", sorted(EXPECTED_SKILLS))
def test_frontmatter_follows_agent_skills_spec(name, skill_texts):
    meta = frontmatter(skill_texts[name])
    assert meta["name"] == name
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) and len(name) <= 64
    assert 1 <= len(meta["description"]) <= 1024
    assert "Use when" in meta["description"], "descriptions should say when to load"


@pytest.mark.parametrize("name", sorted(EXPECTED_SKILLS))
def test_skills_only_use_names_that_exist(name, skill_texts, tools):
    spans = set(code_spans(skill_texts[name]))
    named = {span for span in spans if re.fullmatch(r"[a-z][a-z0-9_]*", span)}
    called = {token for token in named if token.startswith(TOOL_PREFIXES)}
    assert called, "each skill should name at least one tool"
    assert called <= set(tools), sorted(called - set(tools))

    known = set(UPSTREAM_NAMES)
    for tool in tools.values():
        for node in walk([tool.input_schema, tool.output_schema]):
            known |= set(node.get("properties") or {})
            known |= {v for v in node.get("enum") or [] if isinstance(v, str)}
    unknown = {n for n in named - called if "_" in n} - known
    assert not unknown, sorted(unknown)


@pytest.mark.parametrize("name", sorted(EXPECTED_SKILLS))
def test_skill_arguments_match_the_tools(name, skill_texts, tools):
    """`param: value` spans must name a parameter and pass a value it accepts."""
    parameters = defaultdict(list)
    spans = code_spans(skill_texts[name])
    for tool in (tools[span] for span in spans if span in tools):
        for parameter, schema in tool.input_schema["properties"].items():
            parameters[parameter].append(schema)
    for span in spans:
        match = re.fullmatch(r"([a-z][a-z0-9_]*): (.+)", span)
        if not match:
            continue
        parameter, raw = match.groups()
        assert parameter in parameters, f"{span}: no tool named here takes it"
        value = json.loads(raw)
        allowed = [accepted_values(schema) for schema in parameters[parameter]]
        if any(options is None for options in allowed):
            continue
        given = set(value) if isinstance(value, list) else {value}
        assert any(given <= options for options in allowed), span


def test_access_check_covers_every_api_family(skill_texts, tools):
    schema = tools["get_api_metadata"].input_schema["properties"]["api"]
    families = accepted_values(schema)
    assert families
    assert families <= set(code_spans(skill_texts["lightcast-access-check"]))


@pytest.mark.parametrize("name", sorted(EXPECTED_SKILLS))
def test_skill_cross_references_exist(name, skill_texts):
    text = " ".join(skill_texts[name].split())
    mentioned = set(re.findall(r"\b([a-z0-9]+(?:-[a-z0-9]+)+) skill\b", text))
    assert mentioned <= EXPECTED_SKILLS, sorted(mentioned - EXPECTED_SKILLS)
