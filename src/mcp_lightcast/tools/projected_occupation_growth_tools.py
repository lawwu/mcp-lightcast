"""Projected Occupation Growth tools: employment growth projections for occupations."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.projected_occupation_growth import (
    OccupationGrowthDimension,
    ProjectedOccupationGrowthAPIClient,
)
from ..apis.salary_boosting_skills import LotVersion
from .types import READ_ONLY, Text


def register_projected_occupation_growth_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"occupation_growth"}, annotations=READ_ONLY)
    async def get_projected_occupation_growth(
        occupation_id: Annotated[
            Text,
            Field(
                description="Lightcast Occupation Taxonomy code: 6 digits for lotocc (e.g. 101010) or 8 digits for lotspecocc (e.g. 23151016). classify_occupation finds LOT codes."
            ),
        ],
        dimension: Annotated[
            OccupationGrowthDimension,
            Field(
                description="lotocc for an occupation or lotspecocc for a specialized occupation."
            ),
        ] = "lotocc",
        state: Annotated[
            str | None,
            Field(
                pattern=r"^\d{2}$",
                description="Optional 2-digit US state FIPS code, e.g. 25 for Massachusetts. Omit for the service's default region.",
            ),
        ] = None,
        lot_version: Annotated[
            LotVersion | None,
            Field(
                description="Lightcast Occupation Taxonomy version of occupation_id. Omit to use the service default."
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Project US employment growth for an occupation: base employment, and growthPercent over one, two, three, five and ten years as the service returns it, with the region the projection covers. Requires the projected-occupation-growth scope."""
        async with ProjectedOccupationGrowthAPIClient() as client:
            return await client.get_projected_growth(
                occupation_id, dimension, state, lot_version
            )
