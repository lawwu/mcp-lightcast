"""Defining, Distinguishing & Necessary (DDN) Skills tools."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.ddn import DDNAPIClient, DDNDimension, DDNNation, JobSeniority
from ..apis.salary_boosting_skills import LotVersion
from .types import READ_ONLY, IDs, Text

Dimension = Annotated[
    DDNDimension,
    Field(
        description="Occupation taxonomy: soc (6-digit SOC, NN-NNNN), onet (NN-NNNN.NN), lotocc (6-digit Lightcast occupation) or lotspecocc (8-digit Lightcast specialized occupation)."
    ),
]
Nation = Annotated[
    DDNNation | None,
    Field(
        description="Labor market to model: us, uk or ca. Omit for the service default."
    ),
]
Seniority = Annotated[
    JobSeniority | None,
    Field(
        description="Job seniority: 1 (Junior), 2 (Intermediate) or 3 (Senior). Omit for the service default."
    ),
]
LotTaxonomyVersion = Annotated[
    LotVersion | None,
    Field(
        description="Lightcast Occupation Taxonomy version for lotocc and lotspecocc codes. Omit for the service default."
    ),
]


def register_ddn_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"ddn"}, annotations=READ_ONLY)
    async def get_occupation_ddn_skills(
        occupation_ids: Annotated[
            IDs,
            Field(
                description="Occupation codes in the chosen dimension's format, e.g. ['41-9022', '15-1251'] for soc."
            ),
        ],
        dimension: Dimension = "soc",
        nation: Nation = None,
        job_seniority: Seniority = None,
        lot_version: LotTaxonomyVersion = None,
    ) -> dict[str, Any]:
        """List each occupation's defining skills (core to the role), distinguishing skills (set it apart from similar roles) and necessary skills (expected baseline). Codes that are invalid or lack data come back in warnings. Requires the ddn scope."""
        async with DDNAPIClient() as client:
            return await client.get_occupations_skills(
                occupation_ids, dimension, nation, job_seniority, lot_version
            )

    @mcp.tool(tags={"ddn"}, annotations=READ_ONLY)
    async def get_skill_ddn_occupations(
        skill_id: Annotated[
            Text,
            Field(
                description="Lightcast skill ID, e.g. KS1217P66NK6BW72M9FH; search_skills finds skill IDs."
            ),
        ],
        dimension: Annotated[
            DDNDimension,
            Field(
                description="Occupation taxonomy for the results: soc, onet, lotocc or lotspecocc."
            ),
        ] = "soc",
        nation: Nation = None,
        job_seniority: Seniority = None,
        lot_version: LotTaxonomyVersion = None,
    ) -> dict[str, Any]:
        """List the occupations for which a skill is defining, distinguishing or necessary. A warning is returned when the skill is valid but has too little data. Requires the ddn scope."""
        async with DDNAPIClient() as client:
            return await client.get_skill_occupations(
                skill_id, dimension, nation, job_seniority, lot_version
            )
