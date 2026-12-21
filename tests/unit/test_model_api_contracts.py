"""Contracts for the Projected Skill Growth, Projected Occupation Growth and
Salary Boosting Skills APIs.

Each test asserts the documented path, body, query and OAuth scope, and that
upstream warnings and empty results pass through unchanged.
"""

import json

import pytest
from fastmcp import Client

from mcp_lightcast.apis.base import APIError, InvalidArgument
from mcp_lightcast.apis.projected_occupation_growth import (
    ProjectedOccupationGrowthAPIClient,
)
from mcp_lightcast.apis.projected_skill_growth import ProjectedSkillGrowthAPIClient
from mcp_lightcast.apis.salary_boosting_skills import SalaryBoostingSkillsAPIClient
from mcp_lightcast.server import mcp


def bearer_scope(request) -> str:
    """The synthetic api_mock token is test-<scope>-<n>."""
    return (
        request.headers["Authorization"].removeprefix("Bearer test-").rsplit("-", 1)[0]
    )


async def test_projected_skill_growth_contract_and_scope(api_mock):
    growth = {
        "data": {
            "id": "KS1",
            "name": "Synthetic Skill",
            "dimension": "skill",
            "growthCategory": "Growing",
            "percentGrowth": 0.12,
        }
    }
    api_mock.add_response(json=growth)
    api_mock.add_response(json=growth)
    api_mock.add_response(json={"data": {"dimensions": ["skill"]}})
    async with ProjectedSkillGrowthAPIClient() as client:
        assert await client.get_projected_growth("KS1") == growth
        await client.get_projected_growth("KC1", "skillcategory", "23131110")
        assert await client.get_api_metadata() == {"dimensions": ["skill"]}
    plain, in_context, meta = api_mock.get_requests()
    assert [(r.method, r.url.path) for r in api_mock.get_requests()] == [
        ("POST", "/projected-skill-growth/dimensions/skill"),
        ("POST", "/projected-skill-growth/dimensions/skillcategory"),
        ("GET", "/projected-skill-growth/meta"),
    ]
    assert json.loads(plain.content) == {"id": "KS1"}
    assert json.loads(in_context.content) == {
        "id": "KC1",
        "lot": {"id": "23131110", "level": "specializedOccupation"},
    }
    assert {bearer_scope(r) for r in api_mock.get_requests()} == {
        "projected-skill-growth"
    }


async def test_projected_skill_growth_keeps_unmodeled_warning(api_mock):
    response = {
        "data": {"id": "KS1", "name": "Synthetic", "dimension": "skill"},
        "warning": "'KS1' is a valid skill, but we do not have sufficient data for projection.",
    }
    api_mock.add_response(json=response)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "get_projected_skill_growth", {"skill_id": "KS1"}
        )
    assert result.structured_content == response


async def test_projected_skill_growth_missing_envelope_is_an_error(api_mock):
    api_mock.add_response(json={"percentGrowth": 0.5})
    async with ProjectedSkillGrowthAPIClient() as client:
        with pytest.raises(APIError):
            await client.get_projected_growth("KS1")


async def test_salary_boosting_skills_contract_and_scope(api_mock):
    modeled = {
        "data": {
            "id": "15-1251",
            "name": "Computer Programmers",
            "skills": [{"id": "KS1", "name": "Synthetic Skill"}],
        }
    }
    api_mock.add_response(json=modeled)
    api_mock.add_response(json={"data": {"id": "23151016", "name": "", "skills": []}})
    api_mock.add_response(json={"data": {"dimensions": ["soc", "onet"]}})
    async with SalaryBoostingSkillsAPIClient() as client:
        assert await client.get_salary_boosting_skills("15-1251") == modeled
        await client.get_salary_boosting_skills("23151016", "lotspecocc", "6", True)
        await client.get_api_metadata(lot_version="7")
    soc, lot, meta = api_mock.get_requests()
    assert [(r.method, r.url.path) for r in api_mock.get_requests()] == [
        ("POST", "/salary-boosting-skills/dimensions/soc"),
        ("POST", "/salary-boosting-skills/dimensions/lotspecocc"),
        ("GET", "/salary-boosting-skills/meta"),
    ]
    assert json.loads(soc.content) == {"id": "15-1251"}
    assert not soc.url.params
    assert json.loads(lot.content) == {"id": "23151016"}
    assert dict(lot.url.params) == {
        "lot_version": "6",
        "new_taxonomy_versions": "true",
    }
    assert dict(meta.url.params) == {"lot_version": "7"}
    assert {bearer_scope(r) for r in api_mock.get_requests()} == {
        "salary-boosting-skills"
    }


async def test_salary_boosting_skills_keeps_no_data_warning(api_mock):
    response = {
        "data": {
            "id": "11-1021",
            "name": "General and Operations Managers",
            "skills": [],
        },
        "warning": "'11-1021' is a valid SOC occupation, but we do not have sufficient data.",
    }
    api_mock.add_response(json=response)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "get_salary_boosting_skills", {"occupation_id": "11-1021"}
        )
    assert result.structured_content == response


@pytest.mark.parametrize(
    ("dimension", "code"),
    [
        ("soc", "151251"),
        ("soc", "15-1251.00"),
        ("onet", "29-1141"),
        ("lotocc", "23151016"),
        ("lotspecocc", "111915"),
    ],
)
async def test_salary_boosting_skills_rejects_wrong_code_format_before_network(
    httpx_mock, dimension, code
):
    async with SalaryBoostingSkillsAPIClient() as client:
        with pytest.raises(InvalidArgument, match=dimension):
            await client.get_salary_boosting_skills(code, dimension)
    assert not httpx_mock.get_requests()


async def test_projected_occupation_growth_contract_and_scope(api_mock):
    growth = {
        "data": {
            "id": "101010",
            "name": "Synthetic Occupation",
            "dimension": "101010",
            "region": {"nation": "us", "level": "state", "id": "25", "name": "X"},
            "baseEmployment": 100,
            "growthPercent": {
                "oneYear": 0.01,
                "twoYear": 0.02,
                "threeYear": 0.03,
                "fiveYear": 0.05,
                "tenYear": 0.1,
            },
        }
    }
    api_mock.add_response(json=growth)
    api_mock.add_response(json=growth)
    api_mock.add_response(json={"data": {"dimensions": ["lotocc", "lotspecocc"]}})
    async with ProjectedOccupationGrowthAPIClient() as client:
        assert await client.get_projected_growth("101010") == growth
        await client.get_projected_growth("23151016", "lotspecocc", "25", "6")
        await client.get_api_metadata()
    national, state, meta = api_mock.get_requests()
    assert [(r.method, r.url.path) for r in api_mock.get_requests()] == [
        ("POST", "/projected-occupation-growth/dimensions/lotocc"),
        ("POST", "/projected-occupation-growth/dimensions/lotspecocc"),
        ("GET", "/projected-occupation-growth/meta"),
    ]
    assert json.loads(national.content) == {"id": "101010"}
    assert not national.url.params
    assert json.loads(state.content) == {
        "id": "23151016",
        "region": {"level": "state", "id": "25"},
    }
    assert dict(state.url.params) == {"lot_version": "6"}
    assert {bearer_scope(r) for r in api_mock.get_requests()} == {
        "projected-occupation-growth"
    }


@pytest.mark.parametrize(
    ("args", "hint"),
    [
        (("15-1251",), "lotocc"),
        (("101010", "lotspecocc"), "lotspecocc"),
        (("101010", "lotocc", "MA"), "FIPS"),
    ],
)
async def test_projected_occupation_growth_rejects_bad_codes_before_network(
    httpx_mock, args, hint
):
    async with ProjectedOccupationGrowthAPIClient() as client:
        with pytest.raises(InvalidArgument, match=hint):
            await client.get_projected_growth(*args)
    assert not httpx_mock.get_requests()


async def test_projected_occupation_growth_tool_passes_response_through(api_mock):
    response = {"data": {"id": "101010", "baseEmployment": None}}
    api_mock.add_response(json=response)
    async with Client(mcp) as client:
        result = await client.call_tool(
            "get_projected_occupation_growth", {"occupation_id": "101010"}
        )
    assert result.structured_content == response


@pytest.mark.parametrize(
    ("tool", "arguments", "hint"),
    [
        (
            "get_projected_skill_growth",
            {"skill_id": "KS1", "dimension": "occupation"},
            "dimension",
        ),
        ("get_projected_skill_growth", {"skill_id": " "}, "pattern"),
        (
            "get_salary_boosting_skills",
            {"occupation_id": "15-1251", "lot_version": "8"},
            "lot_version",
        ),
        (
            "get_salary_boosting_skills",
            {"occupation_id": "1234", "dimension": "lotocc"},
            "6 digits",
        ),
        (
            "get_projected_occupation_growth",
            {"occupation_id": "101010", "dimension": "soc"},
            "dimension",
        ),
        (
            "get_projected_occupation_growth",
            {"occupation_id": "101010", "state": "Massachusetts"},
            "pattern",
        ),
    ],
)
async def test_model_tools_reject_invalid_inputs_before_oauth(
    httpx_mock, tool, arguments, hint
):
    async with Client(mcp) as client:
        result = await client.call_tool(tool, arguments, raise_on_error=False)
    assert result.is_error
    assert hint in result.content[0].text.lower()
    assert not httpx_mock.get_requests()
