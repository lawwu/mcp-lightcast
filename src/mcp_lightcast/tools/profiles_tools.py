"""Profiles tools: aggregate counts and rankings of US, Canadian and global
workforce profiles.

Only aggregate endpoints are exposed; no tool returns an individual's profile.
"""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.profiles import (
    ProfilesAPIClient,
    ProfilesMetric,
    ProfilesNation,
    ProfilesRankingMetric,
)
from .types import READ_ONLY, Limit, Text

ProfileFilters = Annotated[
    dict[str, Any],
    Field(
        description=(
            "Native Profiles filters, e.g. "
            '{"last_updated": {"start": "2024"}, "company_name": ["Intel"], '
            '"skills_name": {"include": ["C++ (Programming Language)"]}}. '
            "Values are lists, or include/exclude objects. Filter fields differ by "
            "nation: get_api_metadata(api='profiles', 'profiles_ca' or "
            "'profiles_global') lists them; {} matches all profiles."
        )
    ),
]
Nation = Annotated[
    ProfilesNation,
    Field(
        description="Profiles dataset: us, ca (Canada) or global. Each needs its own scope: profiles:us, profiles:ca or profiles:global."
    ),
]


def register_profiles_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"profiles"}, annotations=READ_ONLY)
    async def get_profile_statistics(
        filters: ProfileFilters,
        metrics: Annotated[
            list[ProfilesMetric] | None,
            Field(
                min_length=1,
                description="Metrics to total. Defaults to profiles. estimated_wage_p50 is US only.",
            ),
        ] = None,
        nation: Nation = "us",
    ) -> dict[str, Any]:
        """Count workforce profiles in the US, Canada or globally that match the filters, with summary metrics such as unique employers or median tenure."""
        async with ProfilesAPIClient(nation) as client:
            return await client.get_totals(filters, metrics)

    @mcp.tool(tags={"profiles"}, annotations=READ_ONLY)
    async def get_profile_rankings(
        facet: Annotated[
            Text,
            Field(
                description="Field to group profiles by, e.g. skills_name, company_name, city_name or schools_name; get_api_metadata(api='profiles', 'profiles_ca' or 'profiles_global') lists each nation's facets."
            ),
        ],
        filters: ProfileFilters,
        limit: Limit = 10,
        rank_by: Annotated[
            ProfilesRankingMetric,
            Field(
                description="Metric to rank by. significance ranks values over-represented among the filtered profiles. estimated_wage_p50 is US only."
            ),
        ] = "profiles",
        nation: Nation = "us",
    ) -> dict[str, Any]:
        """Rank a facet's values, such as the top skills, schools or employers, among matching workforce profiles in the US, Canada or globally."""
        async with ProfilesAPIClient(nation) as client:
            return await client.get_rankings(facet, filters, limit, rank_by)
