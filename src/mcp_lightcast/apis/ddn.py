"""Defining, Distinguishing & Necessary (DDN) Skills API.

For an occupation, the service lists its defining, distinguishing and
necessary skills; for a skill, the occupations it is defining, distinguishing
or necessary for. Both take an optional nation and job seniority.
"""

from collections.abc import Sequence
from typing import Any, Literal

from .base import BaseLightcastClient, InvalidArgument, response_data, segment
from .salary_boosting_skills import OCCUPATION_CODE_FORMATS, LotVersion, taxonomy_params

DDNDimension = Literal["soc", "onet", "lotocc", "lotspecocc"]
DDNNation = Literal["us", "uk", "ca"]
JobSeniority = Literal["1", "2", "3"]


def _check_codes(dimension: str, codes: Sequence[str]) -> None:
    pattern, example = OCCUPATION_CODE_FORMATS[dimension]
    bad = [code for code in codes if not pattern.fullmatch(code)]
    if bad:
        raise InvalidArgument(
            f"A {dimension} occupation code must be {example}; got {', '.join(map(repr, bad))}."
        )


def _options(
    nation: DDNNation | None, job_seniority: JobSeniority | None
) -> dict[str, Any]:
    body: dict[str, Any] = {}
    if nation is not None:
        body["region"] = {"nation": nation}
    if job_seniority is not None:
        body["jobSeniority"] = job_seniority
    return body


class DDNAPIClient(BaseLightcastClient):
    def __init__(self) -> None:
        super().__init__("ddn")

    async def get_api_metadata(
        self,
        lot_version: LotVersion | None = None,
        new_taxonomy_versions: bool | None = None,
    ) -> dict[str, Any]:
        """Attribution, dimensions, model and taxonomy versions, and supported nations."""
        response = await self.get(
            "meta", params=taxonomy_params(lot_version, new_taxonomy_versions)
        )
        return response_data(response, dict[str, Any])

    async def get_occupation_skills(
        self,
        occupation_id: str,
        dimension: DDNDimension = "soc",
        nation: DDNNation | None = None,
        job_seniority: JobSeniority | None = None,
        lot_version: LotVersion | None = None,
    ) -> dict[str, Any]:
        """One occupation; the envelope is returned so a ``warning`` survives."""
        _check_codes(dimension, [occupation_id])
        response = await self.post(
            f"dimensions/{segment(dimension)}",
            data={"id": occupation_id, **_options(nation, job_seniority)},
            params=taxonomy_params(lot_version, None),
        )
        response_data(response, dict[str, Any])
        return response

    async def get_occupations_skills(
        self,
        occupation_ids: Sequence[str],
        dimension: DDNDimension = "soc",
        nation: DDNNation | None = None,
        job_seniority: JobSeniority | None = None,
        lot_version: LotVersion | None = None,
    ) -> dict[str, Any]:
        """Bulk lookup; the envelope is returned so ``warnings`` survive."""
        _check_codes(dimension, occupation_ids)
        response = await self.post(
            f"dimensions/{segment(dimension)}/bulk",
            data={"ids": list(occupation_ids), **_options(nation, job_seniority)},
            params=taxonomy_params(lot_version, None),
        )
        response_data(response, list[dict[str, Any]])
        return response

    async def get_skill_occupations(
        self,
        skill_id: str,
        dimension: DDNDimension = "soc",
        nation: DDNNation | None = None,
        job_seniority: JobSeniority | None = None,
        lot_version: LotVersion | None = None,
    ) -> dict[str, Any]:
        """Occupations in ``dimension`` for which the skill is defining,
        distinguishing or necessary; the envelope keeps any ``warning``."""
        response = await self.post(
            f"dimensions/{segment(dimension)}/occupations",
            data={"id": skill_id, **_options(nation, job_seniority)},
            params=taxonomy_params(lot_version, None),
        )
        response_data(response, dict[str, Any])
        return response
