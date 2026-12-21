"""Contracts for Profiles (Canada, Global), DDN Skills, the Occupation
Automation Index and Occupational Earnings.

Each test asserts the documented path, body and OAuth scope, and that upstream
warnings and nulls pass through unchanged. Fixtures are synthetic.
"""

import json

import pytest
from fastmcp import Client

from mcp_lightcast.apis.automation_index import AutomationIndexAPIClient
from mcp_lightcast.apis.base import APIError, InvalidArgument
from mcp_lightcast.apis.ddn import DDNAPIClient
from mcp_lightcast.apis.occupational_earnings import OccupationalEarningsAPIClient
from mcp_lightcast.apis.profiles import ProfilesAPIClient
from mcp_lightcast.server import mcp

EARNINGS = "https://earnings.emsicloud.com"


def bearer_scope(request) -> str:
    """The synthetic api_mock token is test-<scope>-<n>."""
    return (
        request.headers["Authorization"].removeprefix("Bearer test-").rsplit("-", 1)[0]
    )


@pytest.mark.parametrize(
    ("nation", "root", "scope"),
    [
        ("us", "/profiles", "profiles:us"),
        ("ca", "/ca-profiles", "profiles:ca"),
        ("global", "/global-profiles", "profiles:global"),
    ],
)
async def test_profiles_nations_paths_and_scopes(api_mock, nation, root, scope):
    api_mock.add_response(json={"data": {"totals": {"profiles": 1}}})
    api_mock.add_response(json={"data": {"ranking": {"buckets": []}}})
    api_mock.add_response(json={"data": {"facets": []}})
    async with ProfilesAPIClient(nation) as client:
        await client.get_totals({}, ["profiles"])
        await client.get_rankings("skills_name", {}, 5, "significance")
        await client.get_api_metadata()
    assert [r.url.path for r in api_mock.get_requests()] == [
        f"{root}/totals",
        f"{root}/rankings/skills_name",
        f"{root}/meta",
    ]
    assert {bearer_scope(r) for r in api_mock.get_requests()} == {scope}


@pytest.mark.parametrize("nation", ["ca", "global"])
async def test_estimated_wage_is_us_only_before_network(httpx_mock, nation):
    async with ProfilesAPIClient(nation) as client:
        with pytest.raises(InvalidArgument, match="US profiles only"):
            await client.get_totals({}, ["profiles", "estimated_wage_p50"])
        with pytest.raises(InvalidArgument, match="US profiles only"):
            await client.get_rankings("skills_name", {}, by="estimated_wage_p50")
    assert not httpx_mock.get_requests()


async def test_profile_tools_route_by_nation(api_mock):
    api_mock.add_response(json={"data": {"totals": {"profiles": 2}}})
    async with Client(mcp) as client:
        result = await client.call_tool(
            "get_profile_statistics", {"filters": {}, "nation": "global"}
        )
    assert result.structured_content == {"data": {"totals": {"profiles": 2}}}
    request = api_mock.get_request()
    assert request.url.path == "/global-profiles/totals"
    assert bearer_scope(request) == "profiles:global"


async def test_ddn_contracts_and_scope(api_mock):
    occupation = {
        "data": {
            "id": "15-1251",
            "name": "Synthetic Occupation",
            "region": {"nation": "us", "level": "nation", "id": "0", "name": "US"},
            "definingSkills": [{"id": "KS1", "name": "Synthetic Skill"}],
            "distinguishingSkills": [],
            "necessarySkills": [],
        }
    }
    bulk = {"data": [occupation["data"]], "warnings": ["'99-9999' is not valid."]}
    skill = {
        "data": {"id": "KS1", "name": "Synthetic Skill", "definingFor": []},
        "warning": "'KS1' is valid, but we do not have sufficient data.",
    }
    api_mock.add_response(json=occupation)
    api_mock.add_response(json=bulk)
    api_mock.add_response(json=skill)
    api_mock.add_response(json={"data": {"dimensions": ["soc"]}})
    async with DDNAPIClient() as client:
        assert await client.get_occupation_skills("15-1251") == occupation
        assert (
            await client.get_occupations_skills(
                ["15-1251", "41-9022"], "soc", "uk", "2"
            )
            == bulk
        )
        assert (
            await client.get_skill_occupations("KS1", "lotspecocc", "ca", "3", "6")
            == skill
        )
        await client.get_api_metadata()
    single, many, occupations, meta = api_mock.get_requests()
    assert [(r.method, r.url.path) for r in api_mock.get_requests()] == [
        ("POST", "/ddn/dimensions/soc"),
        ("POST", "/ddn/dimensions/soc/bulk"),
        ("POST", "/ddn/dimensions/lotspecocc/occupations"),
        ("GET", "/ddn/meta"),
    ]
    assert json.loads(single.content) == {"id": "15-1251"}
    assert json.loads(many.content) == {
        "ids": ["15-1251", "41-9022"],
        "region": {"nation": "uk"},
        "jobSeniority": "2",
    }
    assert json.loads(occupations.content) == {
        "id": "KS1",
        "region": {"nation": "ca"},
        "jobSeniority": "3",
    }
    assert dict(occupations.url.params) == {"lot_version": "6"}
    assert {bearer_scope(r) for r in api_mock.get_requests()} == {"ddn"}


async def test_ddn_rejects_wrong_code_format_before_network(httpx_mock):
    async with DDNAPIClient() as client:
        with pytest.raises(InvalidArgument, match="'151251'"):
            await client.get_occupations_skills(["15-1251", "151251"])
    async with Client(mcp) as client:
        result = await client.call_tool(
            "get_occupation_ddn_skills",
            {"occupation_ids": ["1234"], "dimension": "lotocc"},
            raise_on_error=False,
        )
    assert result.is_error and "6 digits" in result.content[0].text
    assert not httpx_mock.get_requests()


async def test_automation_index_contracts_keep_nulls(api_mock):
    api_mock.add_response(json={"data": {"53-1011": 81.6, "99-0000": None}})
    api_mock.add_response(json={"data": {"53-1011": 81.6}})
    api_mock.add_response(json={"data": {"taxonomies": {"soc": "x"}}})
    async with AutomationIndexAPIClient() as client:
        assert await client.get_index("us", ["53-1011", "99-0000"]) == {
            "53-1011": 81.6,
            "99-0000": None,
        }
        await client.get_index("uk")
        await client.get_api_metadata("uk")
    post, get_all, meta = api_mock.get_requests()
    assert [(r.method, r.url.path) for r in api_mock.get_requests()] == [
        ("POST", "/automation-index/us/data"),
        ("GET", "/automation-index/uk/data"),
        ("GET", "/automation-index/uk/meta"),
    ]
    assert json.loads(post.content) == ["53-1011", "99-0000"]
    assert {bearer_scope(r) for r in api_mock.get_requests()} == {"automation-index"}


async def test_automation_index_tool_returns_the_mapping(api_mock):
    api_mock.add_response(json={"data": {"53-1011": 81.6, "bad": None}})
    async with Client(mcp) as client:
        result = await client.call_tool(
            "get_occupation_automation_index",
            {"occupation_codes": ["53-1011", "bad"]},
        )
    assert result.structured_content == {"53-1011": 81.6, "bad": None}


async def test_earnings_resolves_newest_datarun_and_posts_strings(api_mock):
    percentiles = {
        "datarun": "2025.2",
        "year": 2024,
        "geotype": "fips",
        "areas": ["53075"],
        "occupations": ["15-1252"],
        "classes": [1, 2],
        "wage_per": "hourly",
        "percentiles": [{"percentile": "50.0", "wage": 40.0}],
    }
    api_mock.add_response(url=f"{EARNINGS}/v1/us", json=["2025.1", "2025.2", "2024.4"])
    api_mock.add_response(
        url=f"{EARNINGS}/v1/us/2025.2/percentile_wages", json=percentiles
    )
    api_mock.add_response(
        url=f"{EARNINGS}/v1/us/2024.4/employment_at_wage_by_occ", json={"by": []}
    )
    async with OccupationalEarningsAPIClient() as client:
        assert (
            await client.percentile_wages(
                ["53075"], [1, 2], occupations=["15-1252"], percentiles=[90, 50]
            )
            == percentiles
        )
        await client.employment_at_wage(
            [40, 30.5],
            ["98101"],
            [1],
            "zip",
            wage_per="hourly",
            year=2023,
            datarun="2024.4",
            top_occupations=3,
        )
    _, wages, by_occupation = api_mock.get_requests()
    assert json.loads(wages.content) == {
        "geotype": "fips",
        "areas": ["53075"],
        "classes": [1, 2],
        "occupations": ["15-1252"],
        "percentiles": ["50", "90"],
    }
    assert json.loads(by_occupation.content) == {
        "geotype": "zip",
        "areas": ["98101"],
        "classes": [1],
        "wages": ["30.5", "40"],
        "wage_per": "hourly",
        "year": 2023,
        "topN": 3,
    }
    assert {bearer_scope(r) for r in api_mock.get_requests()} == {"occearn"}


async def test_earnings_metadata_lists_dataruns_and_years(api_mock):
    api_mock.add_response(url=f"{EARNINGS}/v1/us", json=["2024.4", "2025.1"])
    api_mock.add_response(url=f"{EARNINGS}/v1/us/2025.1/years", json=["2023", "2024"])
    api_mock.add_response(url=f"{EARNINGS}/v1/us/2024.4/years", json=["2023"])
    async with OccupationalEarningsAPIClient() as client:
        assert await client.get_api_metadata() == {
            "dataruns": ["2024.4", "2025.1"],
            "datarun": "2025.1",
            "years": ["2023", "2024"],
        }
        assert await client.get_api_metadata("2024.4") == {
            "datarun": "2024.4",
            "years": ["2023"],
        }


async def test_earnings_rejects_bad_shapes_and_inputs(api_mock, httpx_mock):
    async with OccupationalEarningsAPIClient() as client:
        with pytest.raises(InvalidArgument, match="detailed SOC"):
            await client.percentile_wages(["53"], [1], occupations=["15-1200.00"])
        with pytest.raises(InvalidArgument, match="5 digits"):
            await client.employment_at_wage([10], ["981"], [1], "zip")
        api_mock.add_response(url=f"{EARNINGS}/v1/us", json=["latest"])
        with pytest.raises(APIError, match="datarun"):
            await client.get_api_metadata()


async def test_earnings_400_is_an_error_not_a_value(api_mock):
    api_mock.add_response(
        url=f"{EARNINGS}/v1/us/2025.2/percentile_wages",
        status_code=400,
        json=["Invalid classes specified."],
    )
    async with OccupationalEarningsAPIClient() as client:
        with pytest.raises(APIError, match="HTTP 400"):
            await client.percentile_wages(["53"], [9], datarun="2025.2")


@pytest.mark.parametrize(
    ("tool", "arguments", "hint"),
    [
        (
            "get_profile_rankings",
            {"facet": "x", "filters": {}, "nation": "uk"},
            "nation",
        ),
        (
            "get_skill_ddn_occupations",
            {"skill_id": "KS1", "job_seniority": "4"},
            "job_seniority",
        ),
        ("get_occupation_automation_index", {"nation": "ca"}, "nation"),
        (
            "get_occupation_wage_percentiles",
            {"areas": ["53"], "percentiles": [100]},
            "less than",
        ),
        ("estimate_employment_at_wage", {"wages": [], "areas": ["53"]}, "at least 1"),
        (
            "estimate_employment_at_wage",
            {"wages": [10], "areas": ["53"], "top_occupations": 0},
            "greater than or equal",
        ),
    ],
)
async def test_more_tools_reject_invalid_inputs_before_oauth(
    httpx_mock, tool, arguments, hint
):
    async with Client(mcp) as client:
        result = await client.call_tool(tool, arguments, raise_on_error=False)
    assert result.is_error
    assert hint in result.content[0].text.lower()
    assert not httpx_mock.get_requests()
