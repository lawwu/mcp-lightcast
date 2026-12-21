"""Occupation Automation Index tools."""

from typing import Annotated

from fastmcp import FastMCP
from pydantic import Field

from ..apis.automation_index import AutomationIndexAPIClient, AutomationNation
from .types import READ_ONLY, IDs


def register_automation_index_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"automation_index"}, annotations=READ_ONLY)
    async def get_occupation_automation_index(
        occupation_codes: Annotated[
            IDs | None,
            Field(
                description="Occupation codes in the nation's taxonomy, e.g. ['53-1011', '53-7064'] for us; get_api_metadata(api='automation_index') names the taxonomy. Omit to get every occupation."
            ),
        ] = None,
        nation: Annotated[
            AutomationNation,
            Field(description="Dataset: us or uk."),
        ] = "us",
    ) -> Annotated[
        dict[str, float | None],
        Field(
            description="Automation index by occupation code; null for codes that are invalid or not in the data."
        ),
    ]:
        """Get the Automation Index, a measure of automation risk by occupation. The scale differs by nation: us is 100-based (above 100 is above-average risk); uk is the share of working time, 0-100%, on tasks at high risk. Do not compare the two. Requires the automation-index scope."""
        async with AutomationIndexAPIClient() as client:
            return await client.get_index(nation, occupation_codes)
