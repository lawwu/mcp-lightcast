"""US job-postings queries using native Lightcast filters."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.job_postings import JobPostingsAPIClient, PostingFilters
from .types import READ_ONLY, Limit, Text

Filters = Annotated[
    PostingFilters,
    Field(
        description=(
            'Native US posting filters. when is required: "active" or '
            '{"start": "YYYY-MM[-DD]", "end": "YYYY-MM[-DD]"}. Add other filter '
            "fields from get_api_metadata(api='postings') as lists of values, e.g. "
            '{"when": "active", "city_name": ["Seattle, WA"]}. '
            "Names must match exactly; search_posting_taxonomy finds them and their IDs."
        )
    ),
]


def register_job_postings_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"postings"}, annotations=READ_ONLY)
    async def search_job_postings(
        filters: Filters,
        limit: Annotated[
            int, Field(ge=1, le=10, description="Postings per page.")
        ] = 10,
        page: Annotated[
            int, Field(ge=1, description="Page number, starting at 1.")
        ] = 1,
        fields: Annotated[
            list[str] | None,
            Field(
                description="Posting fields to return, from get_api_metadata(api='postings'). Defaults to id, title_raw, company_name, city_name, posted and url."
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Search individual US job postings. Requires the postings:us scope."""
        async with JobPostingsAPIClient() as client:
            return await client.search_postings(
                filters.model_dump(exclude_unset=True), limit, page, fields
            )

    @mcp.tool(tags={"postings"}, annotations=READ_ONLY)
    async def get_job_posting_details(
        posting_id: Annotated[
            Text, Field(description="Posting ID, e.g. from search_job_postings.")
        ],
    ) -> dict[str, Any]:
        """Retrieve one US posting's full record by ID. Requires posting-detail permissions."""
        async with JobPostingsAPIClient() as client:
            return await client.get_posting_details(posting_id)

    @mcp.tool(tags={"postings"}, annotations=READ_ONLY)
    async def get_posting_statistics(
        filters: Filters,
        metrics: Annotated[
            list[str] | None,
            Field(
                description="Metrics to total, from get_api_metadata(api='postings'). Defaults to unique_postings."
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Count and total US postings that match the filters."""
        async with JobPostingsAPIClient() as client:
            return await client.get_postings_summary(
                filters.model_dump(exclude_unset=True), metrics
            )

    @mcp.tool(tags={"postings"}, annotations=READ_ONLY)
    async def get_posting_rankings(
        facet: Annotated[
            Text,
            Field(
                description="Field to rank by, e.g. skills_name or company_name; get_api_metadata(api='postings') lists them."
            ),
        ],
        filters: Filters,
        limit: Limit = 10,
    ) -> dict[str, Any]:
        """Rank a facet's values, such as top skills or employers, by unique US postings."""
        async with JobPostingsAPIClient() as client:
            return await client.get_rankings(
                facet, filters.model_dump(exclude_unset=True), limit
            )

    @mcp.tool(tags={"postings"}, annotations=READ_ONLY)
    async def search_posting_taxonomy(
        facet: Annotated[
            Text,
            Field(
                description="Taxonomy to search: a posting filter's plain name, without _name, e.g. company, title, skills, city, msa, state, soc5 or lot_specialized_occupation."
            ),
        ],
        query: Annotated[
            Text | None,
            Field(
                description="Whole or partial name to search for. Omit to list the first entries."
            ),
        ] = None,
        limit: Limit = 10,
    ) -> dict[str, Any]:
        """Find the IDs and exact names US posting filters accept, such as an employer's company code. Pass an id to the facet's filter (company) or a name to its _name filter (company_name)."""
        async with JobPostingsAPIClient() as client:
            return await client.search_taxonomy(facet, query, limit)
