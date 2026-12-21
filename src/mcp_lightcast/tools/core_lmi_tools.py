"""Metadata-led, bounded access to licensed Core LMI datasets."""

from typing import Annotated

from fastmcp import FastMCP
from pydantic import Field

from ..apis.core_lmi import (
    CoreLmiAPIClient,
    CoreLmiQuery,
    DatasetCatalog,
    DatasetMetadata,
    DatasetVersions,
    DimensionResult,
    Offset,
    PageLimit,
    QueryResult,
)
from .types import READ_ONLY, CoreLmiDataset, CoreLmiRelease, Text

PageOffset = Annotated[
    Offset, Field(description="Entries to skip; use pagination.next_offset.")
]


def register_core_lmi_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"core_lmi"}, title="List Core LMI Datasets", annotations=READ_ONLY)
    async def list_core_lmi_datasets(
        query: Annotated[
            str,
            Field(
                description="Text to filter dataset names by, e.g. 'occupation'. Empty lists all."
            ),
        ] = "",
        include_definitions: Annotated[
            bool,
            Field(
                description="Also return dataset descriptions and match query against them."
            ),
        ] = False,
        limit: Annotated[PageLimit, Field(description="Datasets per page.")] = 20,
        offset: PageOffset = 0,
    ) -> DatasetCatalog:
        """Discover the Core LMI datasets and releases your account can query (agnitio scope). Start here for employment, wage and education data."""
        async with CoreLmiAPIClient() as client:
            return await client.list_datasets(query, include_definitions, limit, offset)

    @mcp.tool(tags={"core_lmi"}, title="Get Core LMI Versions", annotations=READ_ONLY)
    async def get_core_lmi_versions(dataset: CoreLmiDataset) -> DatasetVersions:
        """List a Core LMI dataset's releases. Pin one for reproducible queries; base and example releases must be chosen explicitly."""
        async with CoreLmiAPIClient() as client:
            return await client.get_versions(dataset)

    @mcp.tool(tags={"core_lmi"}, title="Get Core LMI Metadata", annotations=READ_ONLY)
    async def get_core_lmi_metadata(
        dataset: CoreLmiDataset,
        version: CoreLmiRelease = "latest",
        metric_query: Annotated[
            str,
            Field(
                description="Substring to filter metric names, e.g. 'Jobs.' or 'Earnings'. Empty lists all."
            ),
        ] = "",
        limit: Annotated[PageLimit, Field(description="Metrics per page.")] = 50,
        offset: Annotated[
            Offset,
            Field(description="Metrics to skip; use metrics_pagination.next_offset."),
        ] = 0,
    ) -> DatasetMetadata:
        """Inspect a Core LMI release's attributes, dimensions and metrics before querying it. A release version is not the same as a metric's year."""
        async with CoreLmiAPIClient() as client:
            return await client.get_metadata(
                dataset, version, metric_query, limit, offset
            )

    @mcp.tool(tags={"core_lmi"}, title="Get Core LMI Dimension", annotations=READ_ONLY)
    async def get_core_lmi_dimension(
        dataset: CoreLmiDataset,
        dimension: Annotated[
            Text,
            Field(
                description="Dimension name from get_core_lmi_metadata, e.g. Area or Occupation."
            ),
        ],
        version: CoreLmiRelease = "latest",
        search: Annotated[
            Text | None,
            Field(
                description="Name or code to search for. Do not combine with level or aggregation_path."
            ),
        ] = None,
        level: Annotated[
            Text | None,
            Field(description="Hierarchy level to browse, instead of searching."),
        ] = None,
        aggregation_path: Annotated[
            Text | None,
            Field(description="Hierarchy path to browse under, instead of searching."),
        ] = None,
        limit: Annotated[PageLimit, Field(description="Codes per page.")] = 50,
        offset: PageOffset = 0,
    ) -> DimensionResult:
        """Find valid codes in a Core LMI dimension, by search or by browsing its hierarchy. Use returned child codes exactly, including leading zeros."""
        async with CoreLmiAPIClient() as client:
            return await client.get_dimension(
                dataset,
                dimension,
                version,
                search,
                level,
                aggregation_path,
                limit,
                offset,
            )

    @mcp.tool(tags={"core_lmi"}, title="Query Core LMI", annotations=READ_ONLY)
    async def query_core_lmi(
        dataset: CoreLmiDataset,
        query: Annotated[
            CoreLmiQuery,
            Field(
                description="Metrics, dimension constraints, sorting and the page to return."
            ),
        ],
        version: CoreLmiRelease = "latest",
    ) -> QueryResult:
        """Query employment, wages, education or other Core LMI measures with metrics and codes from discovery. Consumes quota.

        data is column-oriented: values at the same row index form one record. Missing or suppressed values are not zero. To page, keep the release and sortBy fixed and follow pagination.next_offset and next_limit; if requires_sort is true, restart at offset 0 with sortBy. Only the first 5000 rows are reachable."""
        async with CoreLmiAPIClient() as client:
            return await client.query(dataset, query, version)
