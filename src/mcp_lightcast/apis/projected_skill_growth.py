"""Projected Skill Growth API: two-year demand projections for a skill.

The service documents one data operation, ``POST /dimensions/{dimension}``,
which projects one skill, skill category or skill subcategory at a time,
optionally in the context of a Lightcast Occupation Taxonomy occupation.
"""

from typing import Any, Literal

from .base import BaseLightcastClient, response_data, segment

SkillGrowthDimension = Literal["skill", "skillcategory", "skillsubcategory"]


class ProjectedSkillGrowthAPIClient(BaseLightcastClient):
    def __init__(self) -> None:
        super().__init__("projected_skill_growth")

    async def get_api_metadata(self) -> dict[str, Any]:
        """Attribution, dimensions, model and taxonomy versions, and model update times."""
        return response_data(await self.get("meta"), dict[str, Any])

    async def get_projected_growth(
        self,
        skill_id: str,
        dimension: SkillGrowthDimension = "skill",
        lot_id: str | None = None,
        lot_level: str = "specializedOccupation",
    ) -> dict[str, Any]:
        """The envelope as returned, so a "valid but not modeled" warning survives."""
        body: dict[str, Any] = {"id": skill_id}
        if lot_id is not None:
            body["lot"] = {"id": lot_id, "level": lot_level}
        response = await self.post(f"dimensions/{segment(dimension)}", data=body)
        response_data(response, dict[str, Any])
        return response
