"""Lightcast taxonomy discovery, mapping, and current classifiers."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, FiniteFloat

from .base import (
    APIError,
    BaseLightcastClient,
    response_data,
    response_warnings,
    segment,
)


class Occupation(BaseModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)


class OccupationMatch(BaseModel):
    concept: Occupation
    confidence: FiniteFloat = Field(strict=True)


class SkillExtractionResult(BaseModel):
    concept: dict[str, Any]
    confidence: float


class SkillsExtractionResult(BaseModel):
    concepts: list[SkillExtractionResult]
    trace: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[Any] = Field(default_factory=list)


def latest_active_release(releases: list[dict[str, Any]], now: datetime) -> str:
    """Select from the current account's catalog, including numeric month ordering."""
    try:
        active = [
            row["release"]
            for row in releases
            if not row.get("removalDate")
            or datetime.fromisoformat(row["removalDate"].replace("Z", "+00:00")) > now
        ]
        if active:
            latest: str = max(
                active, key=lambda release: tuple(map(int, release.split(".")))
            )
            return latest
    except KeyError, AttributeError, TypeError, ValueError:
        raise APIError("Invalid Classification release metadata.") from None
    raise APIError("No active Classification releases are available for this account.")


class ClassificationAPIClient(BaseLightcastClient):
    def __init__(self) -> None:
        super().__init__("classification")

    async def get_releases(self) -> list[dict[str, Any]]:
        return response_data(await self.get("classifications"), list[dict[str, Any]])

    async def get_available_versions(self) -> list[str]:
        return [r["release"] for r in await self.get_releases()]

    async def resolve_release(self, version: str = "latest") -> str:
        if version != "latest":
            return segment(version)
        return latest_active_release(
            await self.get_releases(), self._runtime._clock.utcnow()
        )

    async def get_version_metadata(self, version: str = "latest") -> dict[str, Any]:
        release = await self.resolve_release(version)
        # This endpoint returns source types (a list), not a taxonomy metadata dict.
        return await self.get(f"classifications/{release}")

    async def extract_skills_from_text(
        self,
        text: str,
        confidence_threshold: float = 0.6,
        trace: bool = True,
        input_locale: str = "en-US",
        output_locale: str = "en-US",
        version: str = "latest",
    ) -> SkillsExtractionResult:
        release = await self.resolve_release(version)
        response = await self.post(
            f"classifications/{release}/skills/extract",
            data={
                "text": text,
                "confidenceThreshold": confidence_threshold,
                "trace": trace,
                "inputLocale": input_locale,
                "outputLocale": output_locale,
            },
        )
        extracted = response_data(response, SkillsExtractionResult)
        extracted.warnings.extend(response_warnings(response))
        return extracted

    async def normalize_title(
        self,
        title_text: str,
        confidence_threshold: float = 0.6,
        version: str = "latest",
    ) -> dict[str, Any]:
        release = await self.resolve_release(version)
        response = await self.post(
            f"classifications/{release}/titles/normalize",
            data={
                "terms": [title_text],
                "limit": 1,
                "confidenceThreshold": confidence_threshold,
                "fields": ["id", "name"],
            },
        )

        if not isinstance(response.get("data"), (dict, list)):
            raise APIError("Lightcast returned invalid classifier normalization data.")
        return response

    async def classify_occupation(
        self,
        title: str,
        description: str = "",
        limit: int = 5,
        confidence_threshold: float = 0.5,
        version: str = "latest",
    ) -> dict[str, Any]:
        release = await self.resolve_release(version)
        return await self.post(
            f"classifications/{release}/lot/classify",
            data={
                "title": title,
                "description": description,
                "limit": limit,
                "confidenceThreshold": confidence_threshold,
                "fields": ["id", "name", "level", "parentId"],
            },
        )

    async def get_available_mappings(self) -> list[dict[str, Any]]:
        return response_data(await self.get("mappings"), list[dict[str, Any]])

    async def map_concepts(
        self, mapping_name: str, id_list: list[str]
    ) -> dict[str, Any]:
        return await self.post(
            f"mappings/{segment(mapping_name)}", data={"ids": id_list}
        )

    async def get_taxonomies(self) -> dict[str, Any]:
        return await self.get("taxonomies")

    async def get_api_status(self) -> dict[str, Any]:
        return await self.get("status")
