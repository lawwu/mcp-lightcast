"""Compensation API tools: salary percentile estimates for an occupation and region."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.compensation import (
    CompensationAPIClient,
    CompensationOccupation,
    CountyCodes,
    GeographyType,
    Percentile,
)
from .types import READ_ONLY, Limit, Text

Occupation = Annotated[
    CompensationOccupation,
    Field(
        description=(
            "Who the estimate is for. Give titles (Lightcast title IDs) or socs "
            "(SOC codes), or both; the other fields narrow the postings used. "
            'Example: {"socs": ["15-1252"], "skills": ["Python (Programming Language)"]}.'
        )
    ),
]
State = Annotated[
    Text | None,
    Field(
        description="State FIPS code or abbreviation, e.g. 'ID' or '16'. Set at most one of state, msa and counties; omit all three for a national estimate."
    ),
]
Msa = Annotated[
    Text | None,
    Field(
        description="MSA code, e.g. '42660' for Seattle-Tacoma-Bellevue; search_compensation_geographies finds codes."
    ),
]
Counties = Annotated[
    CountyCodes | None,
    Field(description="County FIPS codes, e.g. ['53033'], combined into one region."),
]
Experience = Annotated[
    int,
    Field(ge=-1, description="Years of experience; -1 means all experience levels."),
]


def register_compensation_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"compensation"}, annotations=READ_ONLY)
    async def estimate_compensation(
        occupation: Occupation,
        state: State = None,
        msa: Msa = None,
        counties: Counties = None,
        experience_years: Annotated[
            Experience | None,
            Field(
                description="Estimate for this many years of experience. Cannot be combined with percentiles."
            ),
        ] = None,
        percentiles: Annotated[
            list[Percentile] | None,
            Field(
                min_length=1,
                description="Percentiles from 0 to 100 to return. The service defaults to 10, 25, 50, 75 and 90.",
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Estimate annual and hourly salary percentiles, nationally and for one region. Requires the Compensation API license; HTTP 400 can mean too little data for an estimate."""
        async with CompensationAPIClient() as client:
            return await client.estimate(
                occupation,
                state=state,
                msa=msa,
                counties=counties,
                experience=experience_years,
                percentiles=percentiles,
            )

    @mcp.tool(tags={"compensation"}, annotations=READ_ONLY)
    async def estimate_compensation_by_experience(
        occupation: Occupation,
        experience_years: Annotated[
            list[Experience],
            Field(
                min_length=1,
                description="Years of experience to estimate, e.g. [1, 3, 5, 10]; one estimate per value.",
            ),
        ],
        state: State = None,
        msa: Msa = None,
        counties: Counties = None,
    ) -> dict[str, Any]:
        """Estimate salary percentiles at several years of experience in one call."""
        async with CompensationAPIClient() as client:
            return await client.estimate_by_experience(
                occupation, experience_years, state=state, msa=msa, counties=counties
            )

    @mcp.tool(tags={"compensation"}, annotations=READ_ONLY)
    async def compare_compensation_by_msa(
        occupation: Occupation,
        msas: Annotated[
            list[Text],
            Field(
                min_length=1,
                description="MSA codes to compare, e.g. ['42660', '12060']; search_compensation_geographies finds codes.",
            ),
        ],
        experience_years: Annotated[
            Experience | None,
            Field(description="Limit the comparison to this many years of experience."),
        ] = None,
    ) -> dict[str, Any]:
        """Compare employment and median hourly and annual pay across metro areas. A null median means the MSA has too little employment to regionalize, not zero pay."""
        async with CompensationAPIClient() as client:
            return await client.estimate_by_msa(
                occupation, msas, experience=experience_years
            )

    @mcp.tool(tags={"compensation"}, annotations=READ_ONLY)
    async def search_compensation_geographies(
        query: Annotated[
            Text | None,
            Field(
                description="Case-insensitive text to find in the geography name or code, e.g. 'Seattle'. Omit to list all."
            ),
        ] = None,
        geography_type: Annotated[
            GeographyType | None,
            Field(description="Keep only this geography type."),
        ] = None,
        limit: Limit = 25,
    ) -> dict[str, Any]:
        """Find state, MSA and county codes accepted by the compensation estimates."""
        async with CompensationAPIClient() as client:
            geographies = await client.get_geographies()
        needle = query.casefold() if query else None
        matches = [
            g
            for g in geographies
            if (geography_type is None or g.get("type") == geography_type)
            and (
                needle is None
                or needle in str(g.get("name", "")).casefold()
                or needle in str(g.get("code", "")).casefold()
            )
        ]
        return {"total_matches": len(matches), "geographies": matches[:limit]}
