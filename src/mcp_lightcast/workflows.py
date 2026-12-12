"""Composed Lightcast workflows, including lifecycle and truthful result policy.

Occupation inference permits partial downstream results. Explicit text extraction
requires every requested stage to succeed. MCP and Python callers share these
operations without owning client lifetimes or result assembly.
"""

from contextlib import AsyncExitStack
from typing import Any, Literal, Self, TypedDict

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, with_config

from .apis.base import APIError, response_data, response_warnings
from .apis.classification import ClassificationAPIClient, OccupationMatch
from .apis.similarity import SimilarityAPIClient
from .apis.skills import SkillsAPIClient, skill_types
from .apis.titles import TitlesAPIClient
from .auth.oauth import AuthenticationError


class _SkillMatches:
    """Keep first-seen skill details, strongest evidence, and every source."""

    def __init__(self, evidence: str, provenance: str) -> None:
        self._evidence = evidence
        self._provenance = provenance
        self._skills: dict[str, dict[str, Any]] = {}

    def add(self, skill: dict[str, Any], strength: float, source: str) -> None:
        sid = skill["id"]
        if sid not in self._skills:
            self._skills[sid] = {
                **skill,
                self._evidence: strength,
                self._provenance: [],
            }
        match = self._skills[sid]
        match[self._evidence] = max(match[self._evidence], strength)
        match[self._provenance].append(source)

    def values(self) -> list[dict[str, Any]]:
        return list(self._skills.values())


class WorkflowMetadata(TypedDict):
    steps_completed: list[str]
    errors: list[str]
    warnings: list[Any]
    status: Literal["complete", "partial", "no_match", "no_occupation_match"]
    skill_type_filter: Literal[
        "not_requested", "not_applicable", "applied", "unavailable"
    ]


class ScoredSkill(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str = Field(min_length=1)
    score: FiniteFloat = Field(strict=True)


@with_config(extra="allow")
class InferredSkill(TypedDict):
    id: str
    score: float
    source_occupations: list[str]


@with_config(extra="allow")
class MentionedSkill(TypedDict):
    id: str
    confidence: float
    sources: list[Literal["title", "description"]]


class PostingAnalysis(TypedDict):
    job_title: str
    normalized_title: dict[str, Any]
    title_skills: list[dict[str, Any]]
    description_skills: list[dict[str, Any]]
    combined_skills: list[MentionedSkill]
    total_unique_skills: int
    warnings: list[Any]


class ClassifierAnalysis(TypedDict):
    title: str
    normalization: dict[str, Any]
    extraction_method: Literal["classification_api"]
    skills: list[dict[str, Any]]
    warnings: list[Any]


class NormalizedTitleWithSkills(BaseModel):
    raw_title: str
    normalized_title: dict[str, Any]
    occupation_mappings: list[dict[str, Any]]
    skills: list[InferredSkill]
    workflow_metadata: WorkflowMetadata


class TitleNormalizationWorkflow:
    def __init__(self) -> None:
        self.titles_client = TitlesAPIClient()
        self.classification_client = ClassificationAPIClient()
        self.similarity_client = SimilarityAPIClient()
        self.skills_client = SkillsAPIClient()
        self._stack = AsyncExitStack()

    async def __aenter__(self) -> Self:
        for client in (
            self.titles_client,
            self.classification_client,
            self.similarity_client,
            self.skills_client,
        ):
            await self._stack.enter_async_context(client)
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> bool | None:
        return await self._stack.__aexit__(exc_type, exc_val, exc_tb)

    async def normalize_title_and_get_skills(
        self,
        raw_title: str,
        max_occupations: int = 5,
        max_skills_per_occupation: int = 20,
        skill_type: str | None = None,
        confidence_threshold: float = 0.5,
        version: str = "latest",
        classification_version: str = "latest",
        lot_version: str = "7",
        skills_version: str = "latest",
    ) -> NormalizedTitleWithSkills:
        types = skill_types(skill_type) if skill_type is not None else set()
        metadata: WorkflowMetadata = {
            "skill_type_filter": "not_applicable" if types else "not_requested",
            "steps_completed": [],
            "errors": [],
            "warnings": [],
            "status": "complete",
        }
        response = await self.titles_client.normalize_title(raw_title, version)
        metadata["steps_completed"].append("title_normalization")
        metadata["warnings"].extend(response_warnings(response))
        data = response["data"]
        title = data.get("title") or {}
        if title and (not isinstance(title.get("name"), str) or not title["name"]):
            raise APIError("Lightcast returned a normalized title without a name.")
        normalized = {**title, "confidence": data.get("confidence")} if title else {}
        occupations: list[dict[str, Any]] = []
        selected: list[dict[str, Any]] | None = None
        skills = _SkillMatches("score", "source_occupations")
        if not title:
            metadata["status"] = "no_match"
            return NormalizedTitleWithSkills(
                raw_title=raw_title,
                normalized_title={},
                occupation_mappings=[],
                skills=[],
                workflow_metadata=metadata,
            )
        try:
            response = await self.classification_client.classify_occupation(
                title["name"],
                limit=max_occupations,
                confidence_threshold=confidence_threshold,
                version=classification_version,
            )
            metadata["warnings"].extend(response_warnings(response))
            classified = response_data(response, list[OccupationMatch])
            metadata["steps_completed"].append("occupation_classification")
            for item in classified:
                concept = item.concept
                occupations.append(
                    {
                        "occupation_id": concept.id,
                        "occupation_name": concept.name,
                        "confidence": item.confidence,
                        "taxonomy": "lotspecocc",
                    }
                )
                try:
                    matches = await self.similarity_client.query_model(
                        "lotspecocc-skill",
                        concept.id,
                        max_skills_per_occupation,
                        lot_version=lot_version,
                    )
                    metadata["warnings"].extend(response_warnings(matches))
                    for skill in response_data(matches, list[ScoredSkill]):
                        skills.add(skill.model_dump(), skill.score, concept.id)
                except (APIError, AuthenticationError) as exc:
                    metadata["errors"].append(f"Skills for {concept.id}: {exc}")
            if not metadata["errors"]:
                metadata["steps_completed"].append("occupation_skills")
            selected = skills.values()
            if types and selected:
                metadata["skill_type_filter"] = "unavailable"
                ids = [skill["id"] for skill in selected]
                details = await self.skills_client.bulk_retrieve_skills(
                    ids, version=skills_version
                )
                metadata["warnings"].extend(details.warnings)
                typed = {s.id: s.type for s in details if s.type}
                if not typed.keys() >= set(ids):
                    raise APIError(
                        "Skill types missing. Returned skills are unfiltered."
                    )
                allowed = {
                    sid
                    for sid, kind in typed.items()
                    if types.intersection((kind.id, kind.name))
                }
                selected = [skill for skill in selected if skill["id"] in allowed]
                metadata["skill_type_filter"] = "applied"
        except (APIError, AuthenticationError) as exc:
            metadata["errors"].append(str(exc))
        if metadata["errors"]:
            metadata["status"] = "partial"
        elif not occupations:
            metadata["status"] = "no_occupation_match"
        return NormalizedTitleWithSkills(
            raw_title=raw_title,
            normalized_title=normalized,
            occupation_mappings=occupations,
            skills=sorted(
                skills.values() if selected is None else selected,
                key=lambda s: s["score"],
                reverse=True,
            ),
            workflow_metadata=metadata,
        )

    async def get_title_skills_simple(
        self, raw_title: str, limit: int = 50, version: str = "latest"
    ) -> dict[str, Any]:
        result = await self.normalize_title_and_get_skills(
            raw_title, max_skills_per_occupation=min(limit, 100), version=version
        )
        return {
            "normalized_title": result.normalized_title.get("name"),
            "confidence": result.normalized_title.get("confidence"),
            "skills": result.skills[:limit],
            "skills_count": len(result.skills),
            "top_occupations": [
                o["occupation_name"] for o in result.occupation_mappings
            ],
            "workflow_metadata": result.workflow_metadata,
        }


async def normalize_title_and_get_skills(
    raw_title: str,
    max_occupations: int = 5,
    max_skills_per_occupation: int = 20,
    skill_type: str | None = None,
    confidence_threshold: float = 0.5,
    version: str = "latest",
    classification_version: str = "latest",
    lot_version: str = "7",
    skills_version: str = "latest",
) -> dict[str, Any]:
    """Infer occupation skills, preserving successful steps on downstream failure."""
    async with TitleNormalizationWorkflow() as workflow:
        return (
            await workflow.normalize_title_and_get_skills(
                raw_title,
                max_occupations=max_occupations,
                max_skills_per_occupation=max_skills_per_occupation,
                skill_type=skill_type,
                confidence_threshold=confidence_threshold,
                version=version,
                classification_version=classification_version,
                lot_version=lot_version,
                skills_version=skills_version,
            )
        ).model_dump()


async def analyze_job_posting_skills(
    job_title: str,
    job_description: str,
    extract_from_description: bool = True,
    confidence_threshold: float = 0.5,
    version: str = "latest",
    skills_version: str = "latest",
) -> dict[str, Any]:
    """Extract explicit skills; every requested extraction must succeed."""
    async with TitlesAPIClient() as titles, SkillsAPIClient() as skills:
        normalized = await titles.normalize_title(job_title, version)
        warnings = response_warnings(normalized)
        title_skills = await skills.extract_skills_from_text(
            job_title, confidence_threshold, skills_version
        )
        warnings.extend(title_skills.warnings)
        description_skills: list[dict[str, Any]] = []
        if extract_from_description and job_description:
            extracted = await skills.extract_skills_from_text(
                job_description, confidence_threshold, skills_version
            )
            warnings.extend(extracted.warnings)
            description_skills = extracted
    combined = _SkillMatches("confidence", "sources")
    for source, items in (("title", title_skills), ("description", description_skills)):
        for item in items:
            combined.add(item["skill"], item["confidence"], source)
    matches = combined.values()
    return {
        "job_title": job_title,
        "normalized_title": normalized["data"],
        "warnings": warnings,
        "title_skills": title_skills,
        "description_skills": description_skills,
        "combined_skills": matches,
        "total_unique_skills": len(matches),
    }


async def normalize_title_and_extract_skills(
    title: str, confidence_threshold: float = 0.6, version: str = "latest"
) -> dict[str, Any]:
    """Run both classifiers against one release; both stages must succeed."""
    async with ClassificationAPIClient() as client:
        release = await client.resolve_release() if version == "latest" else version
        normalized = await client.normalize_title(title, confidence_threshold, release)
        extracted = await client.extract_skills_from_text(
            title, confidence_threshold, version=release
        )
        return {
            "title": title,
            "normalization": normalized,
            "extraction_method": "classification_api",
            "skills": [s.model_dump() for s in extracted.concepts],
            "warnings": extracted.warnings,
        }
