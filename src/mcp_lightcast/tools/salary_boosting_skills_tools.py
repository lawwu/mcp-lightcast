"""Salary Boosting Skills tools: skills associated with higher pay in an occupation."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.salary_boosting_skills import (
    LotVersion,
    SalaryBoostingDimension,
    SalaryBoostingSkillsAPIClient,
)
from .types import READ_ONLY, Text


def register_salary_boosting_skills_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"salary_boosting"}, annotations=READ_ONLY)
    async def get_salary_boosting_skills(
        occupation_id: Annotated[
            Text,
            Field(
                description="Occupation code in the chosen dimension's format: soc NN-NNNN (41-9022), onet NN-NNNN.NN (29-1141.00), lotocc 6 digits (111915) or lotspecocc 8 digits (23151016)."
            ),
        ],
        dimension: Annotated[
            SalaryBoostingDimension,
            Field(
                description="Occupation taxonomy of occupation_id: soc (6-digit SOC), onet (O*NET), lotocc (Lightcast occupation) or lotspecocc (Lightcast specialized occupation)."
            ),
        ] = "soc",
        lot_version: Annotated[
            LotVersion | None,
            Field(
                description="Lightcast Occupation Taxonomy version for lotocc and lotspecocc codes. Omit to use the service default."
            ),
        ] = None,
    ) -> dict[str, Any]:
        """List the skills most associated with higher salaries in an occupation, as skill IDs and names. The list can be empty, with a warning, when the occupation is valid but has too little data. Requires the salary-boosting-skills scope."""
        async with SalaryBoostingSkillsAPIClient() as client:
            return await client.get_salary_boosting_skills(
                occupation_id, dimension, lot_version
            )
