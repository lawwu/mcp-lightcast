"""What an agent sees in the catalog: described inputs, clear names, one metadata entry.

These guard the fixes from the 2026-12 MCP audit (mcpscore, CheckMCP and the
official conformance suite).
"""

import base64
from pathlib import Path

import httpx
import pytest
from fastmcp import Client
from mcp.shared.exceptions import MCPError

from mcp_lightcast.apis.automation_index import AutomationIndexAPIClient
from mcp_lightcast.apis.career_pathways import CareerPathwaysAPIClient
from mcp_lightcast.apis.classification import ClassificationAPIClient
from mcp_lightcast.apis.companies import CompaniesAPIClient
from mcp_lightcast.apis.compensation import CompensationAPIClient
from mcp_lightcast.apis.ddn import DDNAPIClient
from mcp_lightcast.apis.international_postings import InternationalPostingsAPIClient
from mcp_lightcast.apis.job_postings import JobPostingsAPIClient
from mcp_lightcast.apis.occupation_benchmark import OccupationBenchmarkAPIClient
from mcp_lightcast.apis.occupational_earnings import OccupationalEarningsAPIClient
from mcp_lightcast.apis.profiles import ProfilesAPIClient
from mcp_lightcast.apis.projected_occupation_growth import (
    ProjectedOccupationGrowthAPIClient,
)
from mcp_lightcast.apis.projected_skill_growth import ProjectedSkillGrowthAPIClient
from mcp_lightcast.apis.salary_boosting_skills import SalaryBoostingSkillsAPIClient
from mcp_lightcast.apis.similarity import SimilarityAPIClient
from mcp_lightcast.apis.skills import SkillsAPIClient
from mcp_lightcast.apis.titles import TitlesAPIClient
from mcp_lightcast.icon import ICON_DATA_URI, ICON_SVG
from mcp_lightcast.server import mcp

ROOT = Path(__file__).resolve().parents[2]


async def test_every_tool_parameter_is_described():
    async with Client(mcp) as client:
        tools = await client.list_tools()
    missing = [
        f"{tool.name}.{name}"
        for tool in tools
        for name, schema in tool.input_schema.get("properties", {}).items()
        if not schema.get("description", "").strip()
    ]
    assert missing == []


async def test_list_results_describe_their_wrapped_value():
    async with Client(mcp) as client:
        tools = await client.list_tools()
    wrapped = [t for t in tools if (t.output_schema or {}).get("x-fastmcp-wrap-result")]
    assert wrapped
    assert all(
        t.output_schema["properties"]["result"].get("description") for t in wrapped
    )


async def test_titles_keep_acronyms_and_names_do_not_collide():
    async with Client(mcp) as client:
        tools = await client.list_tools()
    titles = {t.name: t.title for t in tools}
    assert titles["query_core_lmi"] == "Query Core LMI"
    assert titles["get_api_metadata"] == "Get API Metadata"
    assert not any(" Lmi" in title or " Api " in title for title in titles.values())
    assert "normalize_title_and_extract_skills" not in titles
    assert "classify_title_and_extract_skills" in titles
    assert not any(
        n.endswith("_metadata") and n != "get_api_metadata" and "core_lmi" not in n
        for n in titles
    )


async def test_server_identity_has_title_icon_and_resource_titles():
    async with Client(mcp) as client:
        info = client.server_info
        resources = await client.list_resources()
    assert info.title == "MCP Lightcast"
    assert info.icons and info.icons[0].src == ICON_DATA_URI
    assert all(r.title for r in resources)


def test_icon_matches_documentation_mark():
    assert ICON_SVG == (ROOT / "docs/assets/mark.svg").read_text().strip()
    encoded = ICON_DATA_URI.removeprefix("data:image/svg+xml;base64,")
    assert base64.b64decode(encoded).decode() == ICON_SVG


async def test_invalid_list_cursor_is_rejected():
    async with Client(mcp) as client:
        with pytest.raises(MCPError) as caught:
            await client.list_tools_mcp(cursor="not-a-real-cursor")
    assert caught.value.code == -32602


def _metadata_answer(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/classifications":
        return httpx.Response(200, json={"data": [{"release": "2026.11"}]})
    if request.url.host == "earnings.emsicloud.com":
        if request.url.path == "/v1/us":
            return httpx.Response(200, json=["2025.1", "2025.2", "2024.4"])
        return httpx.Response(200, json=["2023", "2024"])
    if request.url.path.startswith("/comp/"):
        return httpx.Response(200, json=request.url.path.rsplit("/", 1)[-1])
    return httpx.Response(200, json={"data": {"api": request.url.host}})


DIRECT = {
    "skills": lambda: _call(SkillsAPIClient, "get_skills_metadata", "latest"),
    "titles": lambda: _call(TitlesAPIClient, "get_titles_metadata", "latest"),
    "classification": lambda: _call(
        ClassificationAPIClient, "get_version_metadata", "latest"
    ),
    "postings": lambda: _call(JobPostingsAPIClient, "get_postings_metadata"),
    "similarity": lambda: _call(SimilarityAPIClient, "get_api_metadata"),
    "benchmark": lambda: _call(OccupationBenchmarkAPIClient, "get_api_metadata"),
    "pathways": lambda: _call(CareerPathwaysAPIClient, "get_api_metadata"),
    "postings_uk": lambda: _call(_nation("uk"), "get_api_metadata"),
    "postings_ca": lambda: _call(_nation("ca"), "get_api_metadata"),
    "postings_global": lambda: _call(_nation("global"), "get_api_metadata"),
    "compensation": lambda: _call(CompensationAPIClient, "get_api_metadata"),
    "companies": lambda: _call(CompaniesAPIClient, "get_api_metadata", "latest"),
    "profiles": lambda: _call(ProfilesAPIClient, "get_api_metadata"),
    "projected_skill_growth": lambda: _call(
        ProjectedSkillGrowthAPIClient, "get_api_metadata"
    ),
    "projected_occupation_growth": lambda: _call(
        ProjectedOccupationGrowthAPIClient, "get_api_metadata"
    ),
    "salary_boosting_skills": lambda: _call(
        SalaryBoostingSkillsAPIClient, "get_api_metadata"
    ),
    "profiles_ca": lambda: _call(lambda: ProfilesAPIClient("ca"), "get_api_metadata"),
    "profiles_global": lambda: _call(
        lambda: ProfilesAPIClient("global"), "get_api_metadata"
    ),
    "ddn": lambda: _call(DDNAPIClient, "get_api_metadata"),
    "automation_index": lambda: _automation_metadata(),
    "occupational_earnings": lambda: _call(
        OccupationalEarningsAPIClient, "get_api_metadata", "latest"
    ),
}


async def _automation_metadata():
    async with AutomationIndexAPIClient() as client:
        return {
            "us": await client.get_api_metadata("us"),
            "uk": await client.get_api_metadata("uk"),
        }


def _nation(nation):
    return lambda: InternationalPostingsAPIClient(nation)


async def _call(client_type, method, *args):
    async with client_type() as client:
        return await getattr(client, method)(*args)


@pytest.mark.parametrize("api", sorted(DIRECT))
async def test_api_metadata_routes_to_that_apis_own_client(api_mock, api):
    api_mock.add_callback(_metadata_answer, is_reusable=True)
    expected = await DIRECT[api]()
    direct_paths = [str(r.url) for r in api_mock.get_requests()]
    async with Client(mcp) as client:
        result = await client.call_tool("get_api_metadata", {"api": api})
    tool_paths = [str(r.url) for r in api_mock.get_requests()][len(direct_paths) :]
    assert result.structured_content == expected
    assert tool_paths == direct_paths
