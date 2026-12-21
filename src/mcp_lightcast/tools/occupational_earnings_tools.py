"""Occupational Earnings tools: US wage percentiles and employment at a wage."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.occupational_earnings import (
    GeoType,
    OccupationalEarningsAPIClient,
    WagePer,
)
from .types import READ_ONLY, Text

Areas = Annotated[
    list[Text],
    Field(
        min_length=1,
        description="FIPS codes for states or counties (e.g. 53 or 53075) when geotype is fips, or 5-digit ZIP codes when geotype is zip.",
    ),
]
Geo = Annotated[GeoType, Field(description="Code system of areas: fips or zip.")]
Occupations = Annotated[
    list[Text] | None,
    Field(
        min_length=1,
        description="Detailed (6-digit) SOC codes such as 15-1252. Omit for all occupations.",
    ),
]
Classes = Annotated[
    list[int],
    Field(
        min_length=1,
        description="Lightcast class-of-worker codes to include. The reference does not list the codes; its examples use [1, 2], the codes this project's Core LMI examples group as employees.",
    ),
]
Datarun = Annotated[
    Text | None,
    Field(
        description="Datarun such as 2025.2; get_api_metadata(api='occupational_earnings') lists the four available. Omit for the newest."
    ),
]


def register_occupational_earnings_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"earnings"}, annotations=READ_ONLY)
    async def get_occupation_wage_percentiles(
        areas: Areas,
        occupations: Occupations = None,
        geotype: Geo = "fips",
        classes: Classes = [1, 2],  # noqa: B006 - FastMCP copies defaults per call
        percentiles: Annotated[
            list[Annotated[float, Field(gt=0, lt=100)]] | None,
            Field(
                min_length=1,
                description="Percentiles to compute. Defaults to 10, 25, 50, 75 and 90.",
            ),
        ] = None,
        datarun: Datarun = None,
    ) -> dict[str, Any]:
        """Get the US earnings distribution, by percentile, for occupations in one or more areas combined. The response states the datarun, year and wage unit (wage_per). HTTP 400 means an area, occupation or class code is not in the datarun. Requires the occearn scope."""
        async with OccupationalEarningsAPIClient() as client:
            return await client.percentile_wages(
                areas, classes, geotype, occupations, percentiles, datarun
            )

    @mcp.tool(tags={"earnings"}, annotations=READ_ONLY)
    async def estimate_employment_at_wage(
        wages: Annotated[
            list[Annotated[float, Field(ge=0)]],
            Field(
                min_length=1,
                description="Wages to evaluate, e.g. [12.5, 15]; hourly unless wage_per is annual.",
            ),
        ],
        areas: Areas,
        occupations: Occupations = None,
        geotype: Geo = "fips",
        classes: Classes = [1, 2],  # noqa: B006 - FastMCP copies defaults per call
        wage_per: Annotated[
            WagePer | None,
            Field(description="Unit of wages: hourly or annual. Defaults to hourly."),
        ] = None,
        year: Annotated[
            int | None,
            Field(
                description="Earnings year, one of the datarun's years from get_api_metadata(api='occupational_earnings'). Defaults to the latest."
            ),
        ] = None,
        top_occupations: Annotated[
            int | None,
            Field(
                ge=1,
                le=100,
                description="Also rank this many occupations by the number of jobs at or below each wage. Omit for totals only.",
            ),
        ] = None,
        datarun: Datarun = None,
    ) -> dict[str, Any]:
        """Estimate how many US jobs pay at or below each wage, for example how many forklift operator jobs pay $12.50 an hour or less, optionally ranking the occupations with the most such jobs. HTTP 400 means an area, occupation or class code is not in the datarun. Requires the occearn scope."""
        async with OccupationalEarningsAPIClient() as client:
            return await client.employment_at_wage(
                wages,
                areas,
                classes,
                geotype,
                occupations,
                wage_per,
                year,
                datarun,
                top_occupations,
            )
