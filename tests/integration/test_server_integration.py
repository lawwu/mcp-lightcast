"""Exercise the MCP protocol in-process, not just underlying client methods."""

import json
from importlib.metadata import version as package_version

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from mcp_lightcast.server import mcp


def plain(result):
    value = result.structured_content
    return value["result"] if set(value) == {"result"} else value


async def test_catalog_and_resources():
    async with Client(mcp) as client:
        tools = await client.list_tools()
        resources = await client.list_resources()
        info = await client.read_resource("lightcast://server/info")
    assert len(tools) == 56
    uris = {str(resource.uri) for resource in resources}
    assert {"lightcast://server/info", "lightcast://server/health"} <= uris
    # The rest are the bundled skills (SKILL.md plus a manifest each); see test_skills.
    assert all(
        uri.startswith("skill://")
        for uri in uris - {"lightcast://server/info", "lightcast://server/health"}
    )
    assert len(uris) == 2 + 2 * 11
    assert all(t.annotations.read_only_hint for t in tools)
    assert json.loads(info[0].text)["version"] == package_version("mcp-lightcast")


@pytest.mark.parametrize(
    "tool,args",
    [
        ("get_job_title_details", {"title_id": "ET1"}),
        ("bulk_retrieve_titles", {"title_ids": ["ET1"]}),
    ],
)
async def test_title_tools_without_plural_name(api_mock, tool, args):
    data = {"id": "ET1", "name": "Developer"}
    api_mock.add_response(json={"data": [data] if tool.startswith("bulk") else data})
    async with Client(mcp) as client:
        value = plain(await client.call_tool(tool, args))
    assert (value[0] if isinstance(value, list) else value)["id"] == "ET1"


async def test_find_similar_skills_uses_real_method(api_mock):
    api_mock.add_response(
        json={"data": [{"id": "KS2", "name": "SQL", "score": 0.8}]},
        is_reusable=True,
    )
    async with Client(mcp) as client:
        value = plain(
            await client.call_tool("find_similar_skills", {"skill_id": "KS1"})
        )
        await client.call_tool(
            "find_similar_skills", {"skill_id": "KS1", "min_score": 0.2}
        )
    assert value["data"][0]["score"] == 0.8
    assert [
        json.loads(r.content)["filter"]["minScore"] for r in api_mock.get_requests()
    ] == [0.5, 0.2]


@pytest.mark.parametrize(
    "name,args",
    [
        ("search_skills", {"query": "x", "limit": 0}),
        ("get_related_skills", {"skill_id": "KS1", "limit": 101}),
        ("extract_skills_from_text", {"text": "x", "confidence_threshold": 1.1}),
        ("bulk_retrieve_titles", {"title_ids": []}),
        (
            "normalize_title_and_get_skills",
            {"raw_title": "Developer", "max_occupations": 6},
        ),
        ("search_job_postings", {"filters": {}, "page": 0}),
    ],
)
async def test_mcp_rejects_invalid_inputs_before_network(name, args):
    async with Client(mcp) as client:
        with pytest.raises(ToolError):
            await client.call_tool(name, args)


async def test_mcp_api_errors_are_not_successful_results(api_mock):
    api_mock.add_response(status_code=403, json={"error": "private response"})
    async with Client(mcp) as client:
        with pytest.raises(ToolError):
            await client.call_tool("get_skill_details", {"skill_id": "KS1"})
