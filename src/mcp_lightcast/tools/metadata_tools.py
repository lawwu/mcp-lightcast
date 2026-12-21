"""One discovery entry point for the metadata of every Lightcast API family.

Seven per-API metadata tools differed only in which client they called. One
tool with an ``api`` argument keeps discovery in a single, obvious place and
shortens the catalog every client loads. Each family still uses its own client
and OAuth scope.
"""

from typing import Annotated, Any, Literal

from fastmcp import FastMCP
from pydantic import Field

from ..apis.base import InvalidArgument
from ..apis.career_pathways import CareerPathwaysAPIClient
from ..apis.classification import ClassificationAPIClient
from ..apis.job_postings import JobPostingsAPIClient
from ..apis.occupation_benchmark import OccupationBenchmarkAPIClient
from ..apis.similarity import SimilarityAPIClient
from ..apis.skills import SkillsAPIClient
from ..apis.titles import TitlesAPIClient
from .types import READ_ONLY, Text

MetadataAPI = Literal[
    "skills",
    "titles",
    "postings",
    "classification",
    "similarity",
    "benchmark",
    "pathways",
]
VERSIONED_APIS = frozenset({"skills", "titles", "classification"})


async def api_metadata(api: MetadataAPI, version: str = "latest") -> dict[str, Any]:
    """Fetch one API family's metadata with that family's own client."""
    if version != "latest" and api not in VERSIONED_APIS:
        raise InvalidArgument(
            f"The {api} metadata is not versioned; omit version or use 'latest'."
        )
    match api:
        case "skills":
            async with SkillsAPIClient() as skills:
                return await skills.get_skills_metadata(version)
        case "titles":
            async with TitlesAPIClient() as titles:
                return await titles.get_titles_metadata(version)
        case "classification":
            async with ClassificationAPIClient() as classification:
                return await classification.get_version_metadata(version)
        case "postings":
            async with JobPostingsAPIClient() as postings:
                return await postings.get_postings_metadata()
        case "similarity":
            async with SimilarityAPIClient() as similarity:
                return await similarity.get_api_metadata()
        case "benchmark":
            async with OccupationBenchmarkAPIClient() as benchmark:
                return await benchmark.get_api_metadata()
        case "pathways":
            async with CareerPathwaysAPIClient() as pathways:
                return await pathways.get_api_metadata()


def register_metadata_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"metadata"}, title="Get API Metadata", annotations=READ_ONLY)
    async def get_api_metadata(
        api: Annotated[
            MetadataAPI,
            Field(
                description=(
                    "API family to describe. skills: taxonomy version, fields and "
                    "skill types. titles: taxonomy version and fields. postings: US "
                    "posting filters, metrics and available months. classification: "
                    "source types for a classifier release. similarity: models and "
                    "accepted taxonomy versions. benchmark: dimensions, datasets and "
                    "regions. pathways: dimensions, categories and nations."
                )
            ),
        ],
        version: Annotated[
            Text,
            Field(
                description=(
                    "Version to describe, for skills, titles and classification only: "
                    "a taxonomy version, or a classifier release from "
                    "list_classification_releases. 'latest' resolves the newest."
                )
            ),
        ] = "latest",
    ) -> dict[str, Any]:
        """Discover what a Lightcast API family accepts before querying it: valid versions, fields, filters, models and codes. Access depends on your account."""
        return await api_metadata(api, version)
