"""Projected Skill Growth tools: two-year demand projections for skills."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.projected_skill_growth import (
    ProjectedSkillGrowthAPIClient,
    SkillGrowthDimension,
)
from .types import READ_ONLY, Text


def register_projected_skill_growth_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"skill_growth"}, annotations=READ_ONLY)
    async def get_projected_skill_growth(
        skill_id: Annotated[
            Text,
            Field(
                description="Lightcast ID of the skill, skill category or skill subcategory to project, e.g. KS1261Z68KSKR1X31KS3; search_skills finds skill IDs."
            ),
        ],
        dimension: Annotated[
            SkillGrowthDimension,
            Field(
                description="Whether skill_id is a skill, a skill category or a skill subcategory."
            ),
        ] = "skill",
        lot_specialized_occupation_id: Annotated[
            Text | None,
            Field(
                description="Optional Lightcast Occupation Taxonomy specialized occupation ID, e.g. 23131110, to project the skill's growth within that occupation."
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Project how demand for a skill will change over the next two years: percentGrowth, a growthCategory (Lagging, Stable, Growing or Rapidly Growing) and, when returned, the skill's current share. A warning is returned when the skill is valid but has too little data to project. Requires the projected-skill-growth scope."""
        async with ProjectedSkillGrowthAPIClient() as client:
            return await client.get_projected_growth(
                skill_id, dimension, lot_specialized_occupation_id
            )
