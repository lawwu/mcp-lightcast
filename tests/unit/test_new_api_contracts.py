"""Contracts for the UK/CA/Global postings, Compensation, Companies and US Profiles APIs.

Each test asserts the documented path, body and OAuth scope, and that upstream
shapes, warnings and nulls pass through unchanged.
"""

import json

import pytest
from fastmcp import Client
from pydantic import ValidationError

from mcp_lightcast.apis.base import APIError, InvalidArgument
from mcp_lightcast.apis.companies import CompaniesAPIClient
from mcp_lightcast.apis.compensation import CompensationAPIClient
from mcp_lightcast.apis.international_postings import InternationalPostingsAPIClient
from mcp_lightcast.apis.profiles import ProfilesAPIClient
from mcp_lightcast.server import mcp


def bearer_scope(request) -> str:
    """The synthetic api_mock token is test-<scope>-<n>."""
    return (
        request.headers["Authorization"].removeprefix("Bearer test-").rsplit("-", 1)[0]
    )


@pytest.mark.parametrize(
    ("nation", "root", "scope"),
    [
        ("uk", "/uk-jpa", "postings:uk"),
        ("ca", "/ca-jpa", "postings:ca"),
        ("global", "/global-postings", "postings:global"),
    ],
)
async def test_international_postings_paths_bodies_and_scopes(
    api_mock, nation, root, scope
):
    for data in [
        {"postings": [], "totals": {"unique_postings": 0}},
        {"totals": {"unique_postings": 2}},
        {"ranking": {"buckets": []}},
        {"id": "P1"},
        [{"id": "KS1", "name": "Python"}],
        {"facets": ["skills_name"]},
    ]:
        api_mock.add_response(json={"data": data})
    filters = {"when": {"start": "2026-01", "end": "2026-03", "type": "posted"}}
    async with InternationalPostingsAPIClient(nation) as client:
        await client.search_postings(filters, limit=5, page=2)
        await client.get_totals(filters, ["unique_postings", "median_salary"])
        await client.get_rankings("skills_name", filters, 3, "significance")
        await client.get_posting("P1")
        await client.search_taxonomy("skills", "pyth", 4)
        assert await client.get_api_metadata() == {"facets": ["skills_name"]}
    search, totals, rankings, posting, taxonomy, meta = api_mock.get_requests()
    assert [(r.method, r.url.path) for r in api_mock.get_requests()] == [
        ("POST", f"{root}/postings"),
        ("POST", f"{root}/totals"),
        ("POST", f"{root}/rankings/skills_name"),
        ("GET", f"{root}/postings/P1"),
        ("GET", f"{root}/taxonomies/skills"),
        ("GET", f"{root}/meta"),
    ]
    assert json.loads(search.content) == {
        "filter": filters,
        "limit": 5,
        "page": 2,
        "fields": ["id", "title_raw", "company_name", "city_name", "posted", "url"],
    }
    assert json.loads(totals.content)["metrics"] == ["unique_postings", "median_salary"]
    assert json.loads(rankings.content)["rank"] == {"by": "significance", "limit": 3}
    assert dict(taxonomy.url.params) == {"q": "pyth", "limit": "4"}
    assert {bearer_scope(r) for r in api_mock.get_requests()} == {scope}


async def test_international_postings_require_timeframe_before_network(httpx_mock):
    async with InternationalPostingsAPIClient("uk") as client:
        with pytest.raises(ValidationError):
            await client.get_totals({"skills_name": ["Python (Programming Language)"]})
    assert not httpx_mock.get_requests()


async def test_international_postings_reject_unknown_nation():
    with pytest.raises(ValueError, match="uk"):
        InternationalPostingsAPIClient("us")  # ty: ignore[invalid-argument-type]


async def test_international_posting_warnings_pass_through(api_mock):
    api_mock.add_response(
        json={"data": {"totals": {"unique_postings": 0}}, "warnings": ["sparse"]}
    )
    async with InternationalPostingsAPIClient("global") as client:
        result = await client.get_totals({"when": "active"})
    assert result["warnings"] == ["sparse"]


async def test_compensation_estimate_contract_and_scope(api_mock):
    estimate = {
        "search_parameters": {"socs": ["15-1252"]},
        "national_estimate": {"percentiles": []},
        "regional_estimate": {"percentiles": []},
    }
    api_mock.add_response(json=estimate)
    async with CompensationAPIClient() as client:
        result = await client.estimate(
            {"socs": ["15-1252"], "keyword": "Hadoop OR Hive"},
            msa="42660",
            percentiles=[25, 50, 75],
        )
    assert result == estimate  # No data envelope on this service.
    request = api_mock.get_request()
    assert request.url.path == "/comp/estimate"
    assert json.loads(request.content) == {
        "socs": ["15-1252"],
        "keyword": "Hadoop OR Hive",
        "msa": "42660",
        "percentiles": [25, 50, 75],
    }
    assert bearer_scope(request) == "emsiauth"


async def test_compensation_by_experience_and_by_msa_keep_nulls(api_mock):
    by_msa = {
        "by_msa": [
            {"msa": "1", "employment": 9, "median_hourly": None, "median_annual": None}
        ]
    }
    api_mock.add_response(json={"by_experience": []})
    api_mock.add_response(json=by_msa)
    async with CompensationAPIClient() as client:
        await client.estimate_by_experience(
            {"titles": ["ETCC677E49FBA73537"]}, [1, 5], state="ID"
        )
        result = await client.estimate_by_msa(
            {"socs": ["15-1252"]}, ["1"], experience=-1
        )
    assert result == by_msa
    experience, msa = api_mock.get_requests()
    assert experience.url.path == "/comp/estimate_by_experience"
    assert json.loads(experience.content) == {
        "titles": ["ETCC677E49FBA73537"],
        "state": "ID",
        "experiences": [1, 5],
    }
    assert msa.url.path == "/comp/by_msa"
    assert json.loads(msa.content) == {
        "socs": ["15-1252"],
        "msas": ["1"],
        "experiences": [-1],
    }


@pytest.mark.parametrize(
    ("occupation", "kwargs", "error"),
    [
        ({"keyword": "data"}, {}, ValidationError),
        ({"socs": ["15-1252"]}, {"state": "WA", "msa": "42660"}, InvalidArgument),
        (
            {"socs": ["15-1252"]},
            {"experience": 3, "percentiles": [50]},
            InvalidArgument,
        ),
        ({"socs": ["15-1252"], "lots": ["1"]}, {}, ValidationError),
    ],
)
async def test_compensation_rejects_invalid_requests_before_network(
    httpx_mock, occupation, kwargs, error
):
    async with CompensationAPIClient() as client:
        with pytest.raises(error):
            await client.estimate(occupation, **kwargs)
    assert not httpx_mock.get_requests()


async def test_compensation_metadata_reads_bare_strings(api_mock):
    api_mock.add_response(json="2025.1")
    api_mock.add_response(json="soc_2021")
    api_mock.add_response(json=[{"type": "MSA", "code": "42660", "name": "Seattle"}])
    async with CompensationAPIClient() as client:
        assert await client.get_api_metadata() == {
            "datarun": "2025.1",
            "soc_version": "soc_2021",
        }
        assert (await client.get_geographies())[0]["code"] == "42660"
    assert [r.url.path for r in api_mock.get_requests()] == [
        "/comp/datarun",
        "/comp/soc_version",
        "/comp/geographies",
    ]


async def test_compensation_insufficient_data_is_an_error_not_a_value(api_mock):
    api_mock.add_response(
        status_code=400, json={"errors": ["Not enough data to form an estimate"]}
    )
    async with CompensationAPIClient() as client:
        with pytest.raises(APIError, match="HTTP 400"):
            await client.estimate({"socs": ["15-1252"]})


async def test_companies_contracts_and_default_scope(api_mock):
    api_mock.add_response(json={"data": [{"id": "20", "name": "Amazon"}], "after": 20})
    api_mock.add_response(json={"data": {"id": "20", "name": "Amazon"}})
    api_mock.add_response(json={"data": [{"id": "20", "name": "Amazon"}]})
    api_mock.add_response(json={"data": {"company": {"id": "20", "name": "Amazon"}}})
    async with CompaniesAPIClient() as client:
        page = await client.search_companies("Amazon", 3, ["id", "naics"], "12")
        assert page["after"] == 20
        assert (await client.get_company("20"))["name"] == "Amazon"
        await client.bulk_retrieve_companies(["20"], ["id", "name"])
        normalized = await client.normalize_company("Amazon AWS")
    assert normalized["data"]["company"]["id"] == "20"
    search, detail, bulk, normalize = api_mock.get_requests()
    assert search.url.path == "/companies/versions/latest/companies"
    assert dict(search.url.params) == {
        "q": "Amazon",
        "limit": "3",
        "fields": "id,naics",
        "after": "12",
    }
    assert detail.url.path == "/companies/versions/latest/companies/20"
    assert (bulk.method, bulk.url.path) == (
        "POST",
        "/companies/versions/latest/companies",
    )
    assert json.loads(bulk.content) == {"ids": ["20"], "fields": ["id", "name"]}
    assert normalize.url.path == "/companies/versions/latest/normalize"
    assert json.loads(normalize.content) == {"term": "Amazon AWS"}
    assert {bearer_scope(r) for r in api_mock.get_requests()} == {"emsi_open"}


async def test_companies_metadata_merges_latest_version(api_mock):
    api_mock.add_response(
        json={"data": {"version": "1.43", "fields": ["id"], "companyCount": 2}}
    )
    api_mock.add_response(json={"data": {"latestVersion": "1.43"}})
    api_mock.add_response(json={"data": {"version": "1.42", "fields": ["id"]}})
    async with CompaniesAPIClient() as client:
        latest = await client.get_api_metadata()
        pinned = await client.get_api_metadata("1.42")
    assert latest["latestVersion"] == "1.43" and latest["companyCount"] == 2
    assert pinned == {"version": "1.42", "fields": ["id"]}
    assert [r.url.path for r in api_mock.get_requests()] == [
        "/companies/versions/latest",
        "/companies/meta",
        "/companies/versions/1.42",
    ]


async def test_companies_missing_envelope_is_an_error(api_mock):
    api_mock.add_response(json={"companies": []})
    async with CompaniesAPIClient() as client:
        with pytest.raises(APIError, match="missing or invalid"):
            await client.search_companies("Amazon")


async def test_profiles_aggregate_contracts_and_scope(api_mock):
    api_mock.add_response(json={"data": {"totals": {"profiles": 8448}}})
    api_mock.add_response(json={"data": {"ranking": {"buckets": []}}})
    api_mock.add_response(json={"data": {"facets": ["skills_name"]}})
    filters = {"last_updated": {"start": "2024"}, "company_name": ["Intel"]}
    async with ProfilesAPIClient() as client:
        await client.get_totals(filters, ["profiles", "unique_schools"])
        await client.get_rankings("skills_name", filters, 5, "significance")
        await client.get_api_metadata()
    totals, rankings, meta = api_mock.get_requests()
    assert totals.url.path == "/profiles/totals"
    assert json.loads(totals.content) == {
        "filter": filters,
        "metrics": ["profiles", "unique_schools"],
    }
    assert rankings.url.path == "/profiles/rankings/skills_name"
    assert json.loads(rankings.content)["rank"] == {"by": "significance", "limit": 5}
    assert meta.url.path == "/profiles/meta"
    assert {bearer_scope(r) for r in api_mock.get_requests()} == {"profiles:us"}


async def test_profiles_client_has_no_individual_record_operations():
    for name in ("search", "search_profiles", "get_profile", "sample_profiles"):
        assert not hasattr(ProfilesAPIClient, name)


async def test_scope_override_applies_to_new_families(api_mock, monkeypatch):
    from mcp_lightcast.settings import get_settings

    monkeypatch.setenv("LIGHTCAST_API_SCOPES", '{"postings_ca": "emsi_open"}')
    get_settings.cache_clear()
    api_mock.add_response(json={"data": {}})
    async with InternationalPostingsAPIClient("ca") as client:
        await client.get_api_metadata()
    assert bearer_scope(api_mock.get_request()) == "emsi_open"


@pytest.mark.parametrize(
    ("tool", "arguments", "hint"),
    [
        (
            "get_international_posting_statistics",
            {"nation": "us", "filters": {"when": "active"}},
            "nation",
        ),
        (
            "search_international_job_postings",
            {
                "nation": "uk",
                "filters": {"when": {"start": "2026-12", "end": "2026-01"}},
            },
            "before",
        ),
        (
            "estimate_compensation",
            {"occupation": {"socs": ["15-1252"]}, "state": "WA", "msa": "42660"},
            "at most one geography",
        ),
        ("estimate_compensation", {"occupation": {"keyword": "x"}}, "titles or socs"),
        (
            "estimate_compensation_by_experience",
            {"occupation": {"socs": ["15-1252"]}, "experience_years": [-2]},
            "greater than or equal",
        ),
        ("normalize_company_name", {"name": "  "}, "pattern"),
        (
            "get_profile_rankings",
            {"facet": "skills_name", "filters": {}, "rank_by": "salary"},
            "rank_by",
        ),
    ],
)
async def test_new_tools_reject_invalid_inputs_before_oauth(
    httpx_mock, tool, arguments, hint
):
    async with Client(mcp) as client:
        result = await client.call_tool(tool, arguments, raise_on_error=False)
    assert result.is_error
    assert hint in result.content[0].text.lower()
    assert not httpx_mock.get_requests()


async def test_geography_search_filters_the_documented_list(api_mock):
    api_mock.add_response(
        json=[
            {"type": "MSA", "code": "42660", "name": "Seattle-Tacoma-Bellevue, WA"},
            {"type": "County", "code": "53033", "name": "King", "abbr": "WA"},
            {"type": "MSA", "code": "12060", "name": "Atlanta, GA"},
        ]
    )
    async with Client(mcp) as client:
        result = await client.call_tool(
            "search_compensation_geographies",
            {"query": "seattle", "geography_type": "MSA"},
        )
    assert result.structured_content == {
        "total_matches": 1,
        "geographies": [
            {"type": "MSA", "code": "42660", "name": "Seattle-Tacoma-Bellevue, WA"}
        ],
    }
    assert api_mock.get_request().url.path == "/comp/geographies"


async def test_profile_tool_passes_filters_unchanged(api_mock):
    api_mock.add_response(json={"data": {"totals": {"profiles": 3}}})
    async with Client(mcp) as client:
        result = await client.call_tool(
            "get_profile_statistics",
            {"filters": {"skills_name": {"include": ["SQL (Programming Language)"]}}},
        )
    assert result.structured_content == {"data": {"totals": {"profiles": 3}}}
    assert json.loads(api_mock.get_request().content) == {
        "filter": {"skills_name": {"include": ["SQL (Programming Language)"]}},
        "metrics": ["profiles"],
    }
