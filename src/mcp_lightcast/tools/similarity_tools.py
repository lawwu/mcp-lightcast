"""Similarity model queries and Career Pathways."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.career_pathways import CareerPathwaysAPIClient
from ..apis.similarity import SimilarityAPIClient
from .types import (
    READ_ONLY,
    CareerDimension,
    Confidence,
    IDs,
    Limit,
    LotVersion,
    Nation,
    Text,
)


def register_similarity_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"similarity"}, annotations=READ_ONLY)
    async def query_similarity(
        model: Annotated[
            Text,
            Field(
                description="Similarity model from get_api_metadata(api='similarity'), e.g. soc, skill, lotspecocc-skill or skill-lotocc."
            ),
        ],
        input: Annotated[
            Text | IDs,
            Field(
                description="ID to compare, in the model's input taxonomy. Only skill-input models accept a list of skill IDs."
            ),
        ],
        limit: Limit = 10,
        min_score: Annotated[
            Confidence,
            Field(description="Minimum similarity score from 0 to 1."),
        ] = 0.5,
        filter_ids: Annotated[
            list[str] | None,
            Field(
                description="Restrict results to these IDs in the model's output taxonomy."
            ),
        ] = None,
        lot_version: LotVersion = "7",
    ) -> dict[str, Any]:
        """Query a Similarity model for scored matches between occupations and skills. Preserves upstream warnings."""
        async with SimilarityAPIClient() as client:
            return await client.query_model(
                model, input, limit, min_score, filter_ids, lot_version
            )

    @mcp.tool(tags={"pathways"}, annotations=READ_ONLY)
    async def get_career_next_steps(
        occupation_id: Annotated[
            Text, Field(description="Current occupation ID, in the dimension taxonomy.")
        ],
        dimension: CareerDimension = "lotspecocc",
        limit: Limit = 10,
        nation: Nation = "us",
        categories: Annotated[
            list[str] | None,
            Field(
                description="Pathway categories to include, from get_api_metadata(api='pathways'). Omit for all."
            ),
        ] = None,
        lot_version: LotVersion = "7",
    ) -> dict[str, Any]:
        """Find likely next occupations from the Career Pathways model."""
        async with CareerPathwaysAPIClient() as client:
            return await client.get_next_steps(
                occupation_id, dimension, limit, nation, categories, lot_version
            )

    @mcp.tool(tags={"pathways"}, annotations=READ_ONLY)
    async def get_career_skill_gap(
        source_id: Annotated[
            Text,
            Field(description="Starting occupation ID, in the dimension taxonomy."),
        ],
        destination_id: Annotated[
            Text, Field(description="Target occupation ID, in the same taxonomy.")
        ],
        dimension: CareerDimension = "lotspecocc",
        limit: Annotated[Limit, Field(description="Maximum skills to return.")] = 20,
        nation: Nation = "us",
        lot_version: LotVersion = "7",
    ) -> dict[str, Any]:
        """List the skills needed to move from one occupation to another in the same taxonomy."""
        async with CareerPathwaysAPIClient() as client:
            return await client.get_skill_gap(
                source_id, destination_id, dimension, limit, nation, lot_version
            )
