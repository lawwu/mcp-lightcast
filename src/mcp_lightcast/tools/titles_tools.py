"""MCP tools for the Titles taxonomy."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.titles import TitlesAPIClient
from .types import READ_ONLY, IDs, Limit, Text, TitlesVersion

TitleList = Annotated[
    list[dict[str, Any]],
    Field(description="Standardized title records, each with id and name."),
]


def register_titles_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"titles"}, annotations=READ_ONLY)
    async def search_job_titles(
        query: Annotated[
            Text,
            Field(description="Job title words to search for, e.g. 'data engineer'."),
        ],
        limit: Limit = 10,
        version: TitlesVersion = "latest",
    ) -> TitleList:
        """Search Lightcast's standardized job titles by keyword."""
        async with TitlesAPIClient() as client:
            return [
                r.model_dump(exclude_none=True)
                for r in await client.search_titles(query, limit, version)
            ]

    @mcp.tool(tags={"titles"}, annotations=READ_ONLY)
    async def get_job_title_details(
        title_id: Annotated[
            Text,
            Field(description="Lightcast title ID, e.g. from search_job_titles."),
        ],
        version: TitlesVersion = "latest",
    ) -> dict[str, Any]:
        """Retrieve a standardized title's full record by its Lightcast ID."""
        async with TitlesAPIClient() as client:
            return (await client.get_title_by_id(title_id, version)).model_dump(
                exclude_none=True
            )

    @mcp.tool(tags={"titles"}, annotations=READ_ONLY)
    async def bulk_retrieve_titles(
        title_ids: Annotated[IDs, Field(description="Lightcast title IDs.")],
        version: TitlesVersion = "latest",
    ) -> TitleList:
        """Retrieve many standardized titles by ID in one request."""
        async with TitlesAPIClient() as client:
            return [
                r.model_dump(exclude_none=True)
                for r in await client.bulk_retrieve_titles(title_ids, version)
            ]

    @mcp.tool(tags={"titles"}, annotations=READ_ONLY)
    async def normalize_job_title(
        title: Annotated[
            Text,
            Field(description="Raw job title as written, e.g. 'Sr. SWE II (Remote)'."),
        ],
        version: TitlesVersion = "latest",
    ) -> dict[str, Any]:
        """Map a raw job title to its standardized Lightcast title, with a confidence score. Requires normalization permission; may consume a limited quota."""
        async with TitlesAPIClient() as client:
            return await client.normalize_title(title, version)
