"""Companies API tools: the Lightcast company library and name normalization."""

from typing import Annotated, Any

from fastmcp import FastMCP
from pydantic import Field

from ..apis.companies import CompaniesAPIClient
from .types import READ_ONLY, IDs, Limit, Text

CompaniesVersion = Annotated[
    Text,
    Field(
        description="Companies library version from get_api_metadata(api='companies'), or 'latest'."
    ),
]
CompanyFields = Annotated[
    list[Text] | None,
    Field(
        min_length=1,
        description="Company fields to return, e.g. id, name, naics, website, isStaffing, isFortune1000, city, state, postal_code. Defaults to id and name.",
    ),
]


def register_companies_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"companies"}, annotations=READ_ONLY)
    async def search_companies(
        query: Annotated[
            Text | None,
            Field(
                description="Company name to search for. Omit to page through all companies."
            ),
        ] = None,
        limit: Limit = 10,
        fields: CompanyFields = None,
        after: Annotated[
            Text | None,
            Field(
                description="The after value from a previous result, to fetch the next page."
            ),
        ] = None,
        version: CompaniesVersion = "latest",
    ) -> dict[str, Any]:
        """Search the Lightcast company library by name. Returns companies and an after cursor for the next page."""
        async with CompaniesAPIClient() as client:
            return await client.search_companies(query, limit, fields, after, version)

    @mcp.tool(tags={"companies"}, annotations=READ_ONLY)
    async def get_company_details(
        company_id: Annotated[
            Text, Field(description="Lightcast company ID, e.g. from search_companies.")
        ],
        version: CompaniesVersion = "latest",
    ) -> dict[str, Any]:
        """Retrieve a company's name, NAICS code, website, location and staffing and Fortune 1000 flags."""
        async with CompaniesAPIClient() as client:
            return await client.get_company(company_id, version)

    @mcp.tool(tags={"companies"}, annotations=READ_ONLY)
    async def bulk_retrieve_companies(
        company_ids: Annotated[IDs, Field(description="Lightcast company IDs.")],
        fields: CompanyFields = None,
        version: CompaniesVersion = "latest",
    ) -> Annotated[
        list[dict[str, Any]],
        Field(description="The requested companies, sorted by ID."),
    ]:
        """Retrieve several companies by ID in one request."""
        async with CompaniesAPIClient() as client:
            return await client.bulk_retrieve_companies(company_ids, fields, version)

    @mcp.tool(tags={"companies"}, annotations=READ_ONLY)
    async def normalize_company_name(
        name: Annotated[
            Text,
            Field(
                max_length=1000,
                description="Raw employer name as written, e.g. 'Amazon AWS'.",
            ),
        ],
        fields: CompanyFields = None,
        version: CompaniesVersion = "latest",
    ) -> dict[str, Any]:
        """Match a raw employer name to the best Lightcast company. Requires normalization permission; the base tier allows only 10 requests a year."""
        async with CompaniesAPIClient() as client:
            return await client.normalize_company(name, fields, version)
