"""One discovery entry point for the metadata of every Lightcast API family.

Per-API metadata tools differed only in which client they called. One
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
from ..apis.companies import CompaniesAPIClient
from ..apis.compensation import CompensationAPIClient
from ..apis.international_postings import (
    InternationalPostingsAPIClient,
    PostingsNation,
)
from ..apis.job_postings import JobPostingsAPIClient
from ..apis.occupation_benchmark import OccupationBenchmarkAPIClient
from ..apis.profiles import ProfilesAPIClient
from ..apis.projected_occupation_growth import ProjectedOccupationGrowthAPIClient
from ..apis.projected_skill_growth import ProjectedSkillGrowthAPIClient
from ..apis.salary_boosting_skills import SalaryBoostingSkillsAPIClient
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
    "postings_uk",
    "postings_ca",
    "postings_global",
    "compensation",
    "companies",
    "profiles",
    "projected_skill_growth",
    "projected_occupation_growth",
    "salary_boosting_skills",
]
VERSIONED_APIS = frozenset({"skills", "titles", "classification", "companies"})
POSTINGS_NATIONS: dict[str, PostingsNation] = {
    "postings_uk": "uk",
    "postings_ca": "ca",
    "postings_global": "global",
}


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
        case "postings_uk" | "postings_ca" | "postings_global":
            nation = POSTINGS_NATIONS[api]
            async with InternationalPostingsAPIClient(nation) as international:
                return await international.get_api_metadata()
        case "compensation":
            async with CompensationAPIClient() as compensation:
                return await compensation.get_api_metadata()
        case "companies":
            async with CompaniesAPIClient() as companies:
                return await companies.get_api_metadata(version)
        case "profiles":
            async with ProfilesAPIClient() as profiles:
                return await profiles.get_api_metadata()
        case "projected_skill_growth":
            async with ProjectedSkillGrowthAPIClient() as skill_growth:
                return await skill_growth.get_api_metadata()
        case "projected_occupation_growth":
            async with ProjectedOccupationGrowthAPIClient() as occupation_growth:
                return await occupation_growth.get_api_metadata()
        case "salary_boosting_skills":
            async with SalaryBoostingSkillsAPIClient() as salary_boosting:
                return await salary_boosting.get_api_metadata()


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
                    "regions. pathways: dimensions, categories and nations. "
                    "postings_uk, postings_ca, postings_global: that nation's posting "
                    "filters, facets and metrics. compensation: data run and SOC "
                    "version. companies: library version, fields and company count. "
                    "profiles: US profile filters, facets and metrics. "
                    "projected_skill_growth, projected_occupation_growth, "
                    "salary_boosting_skills: model and taxonomy versions and "
                    "dimensions."
                )
            ),
        ],
        version: Annotated[
            Text,
            Field(
                description=(
                    "Version to describe, for skills, titles, classification and "
                    "companies only: a taxonomy or library version, or a classifier "
                    "release from list_classification_releases. 'latest' resolves "
                    "the newest."
                )
            ),
        ] = "latest",
    ) -> dict[str, Any]:
        """Discover what a Lightcast API family accepts before querying it: valid versions, fields, filters, models and codes. Access depends on your account."""
        return await api_metadata(api, version)
