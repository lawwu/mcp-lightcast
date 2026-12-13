"""Lightcast Skills API client."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat

from .base import (
    BaseLightcastClient,
    InvalidArgument,
    ResultList,
    response_data,
    segment,
)


def skill_types(value: str) -> set[str]:
    types = {part.strip() for part in value.split(",")}
    if "" in types:
        raise InvalidArgument("Supply nonempty comma-separated skill types.")
    return types


class SkillType(BaseModel):
    """Skill type model."""

    id: str
    name: str
    description: str | None = None


class SkillSearchResult(BaseModel):
    """Skill search result model."""

    id: str
    name: str
    type: SkillType | None = None
    subcategory: Any | None = None  # Can be string or dict
    category: Any | None = None  # Can be string or dict


class SkillDetail(BaseModel):
    """Detailed skill information."""

    id: str
    name: str
    type: SkillType | None = None
    subcategory: Any | None = None  # Can be string or dict
    category: Any | None = None  # Can be string or dict
    tags: list[Any] | None = None  # Tags can be strings or dict objects
    infoUrl: str | None = None
    description: str | None = None


class ExtractedSkill(BaseModel):
    """Skill extracted from text."""

    skill: SkillDetail
    confidence: float


class _SkillReference(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str = Field(min_length=1)


class SkillMention(BaseModel):
    """Extraction may return only a skill ID. Preserve optional licensed fields."""

    model_config = ConfigDict(extra="allow")
    skill: _SkillReference
    confidence: FiniteFloat = Field(strict=True)


class SkillsVersionMetadata(BaseModel):
    """Skills version metadata."""

    version: str
    fields: list[str]
    skillCount: int
    removedSkillCount: int
    languageSupport: list[str]
    types: list[SkillType]


class SkillsAPIClient(BaseLightcastClient):
    """Client for Lightcast Skills API."""

    def __init__(self) -> None:
        super().__init__(api_name="skills")

    async def search_skills(
        self,
        query: str,
        limit: int = 10,
        skill_type: str | None = None,
        category: str | None = None,
        subcategory: str | None = None,
        version: str = "latest",
    ) -> list[SkillSearchResult]:
        """Search for skills by name and filters."""
        params = {"q": query, "limit": limit}

        if skill_type is not None:
            params["typeIds"] = ",".join(sorted(skill_types(skill_type)))
        if category or subcategory:
            raise ValueError(
                "Skills search does not support category filters. Use Classification taxonomy concepts instead."
            )

        response = await self.get(
            f"versions/{segment(version)}/skills", params=params, version=version
        )
        return ResultList(response, list[SkillSearchResult])

    async def get_skill_by_id(
        self, skill_id: str, version: str = "latest"
    ) -> SkillDetail:
        """Get detailed information about a specific skill."""
        response = await self.get(
            f"versions/{segment(version)}/skills/{segment(skill_id)}", version=version
        )
        return response_data(response, SkillDetail)

    async def get_skills_by_ids(
        self, skill_ids: list[str], version: str = "latest"
    ) -> ResultList[SkillDetail]:
        """Get detailed information about multiple skills."""
        return await self.bulk_retrieve_skills(skill_ids, version)

    async def get_related_skills(
        self, skill_id: str, limit: int = 10, version: str = "latest"
    ) -> list[SkillSearchResult]:
        """Get skills related to a specific skill."""
        data = {"ids": [skill_id], "limit": limit}
        response = await self.post(
            f"versions/{segment(version)}/related", data=data, version=version
        )
        return ResultList(response, list[SkillSearchResult])

    async def get_related_skills_bulk(
        self, skill_ids: list[str], version: str = "latest"
    ) -> list[SkillSearchResult]:
        """Get skills related to multiple skills."""
        data = {"ids": skill_ids}
        response = await self.post(
            f"versions/{segment(version)}/related", data=data, version=version
        )
        return ResultList(response, list[SkillSearchResult])

    async def get_skills_metadata(self, version: str = "latest") -> dict[str, Any]:
        """Get metadata about the skills taxonomy."""
        response = await self.get(f"versions/{segment(version)}", version=version)
        return response_data(response, dict[str, Any])

    async def get_skill_types(
        self, version: str = "latest"
    ) -> list[dict[str, str | None]]:
        """Get all skill types."""
        metadata = await self.get_version_metadata(version)
        return [
            {"id": t.id, "name": t.name, "description": t.description}
            for t in metadata.types
        ]

    async def extract_skills_from_text(
        self, text: str, confidence_threshold: float = 0.5, version: str = "latest"
    ) -> ResultList[dict[str, Any]]:
        """Extract skills from a text description."""
        data = {"text": text, "confidenceThreshold": confidence_threshold}
        response = await self.post(
            f"versions/{segment(version)}/extract", data=data, version=version
        )
        # Validate required evidence, then return the original records intact.
        response_data(response, list[SkillMention])
        return ResultList(response, list[dict[str, Any]])

    async def get_version_metadata(
        self, version: str = "latest"
    ) -> SkillsVersionMetadata:
        """Get comprehensive metadata about a skills version."""
        response = await self.get(f"versions/{segment(version)}", version=version)
        return response_data(response, SkillsVersionMetadata)

    async def bulk_retrieve_skills(
        self, skill_ids: list[str], version: str = "latest"
    ) -> ResultList[SkillDetail]:
        """Retrieve multiple skills by their IDs in a single request."""
        data = {"ids": skill_ids}
        response = await self.post(
            f"versions/{segment(version)}/skills", data=data, version=version
        )
        return ResultList(response, list[SkillDetail])

    async def extract_skills_from_text_simple(
        self, text: str, version: str = "latest"
    ) -> list[ExtractedSkill]:
        """Extract skills from text with default confidence threshold."""
        response = await self.post(
            f"versions/{segment(version)}/extract", data=text, version=version
        )
        return ResultList(response, list[ExtractedSkill])
