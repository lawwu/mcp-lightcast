"""Compensation API: salary percentile estimates from postings and SOC earnings.

Unlike most Lightcast services, responses have no ``data`` envelope:
``/estimate`` returns its object directly, ``/geographies`` a bare array, and
``/datarun`` and ``/soc_version`` bare strings. HTTP 400 can mean there is too
little data for an estimate; that failure is raised, never replaced by a value.
"""

from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from .base import APIError, BaseLightcastClient, InvalidArgument

Code = Annotated[str, Field(min_length=1, pattern=r"\S")]
Codes = Annotated[list[Code], Field(min_length=1)]
CountyCodes = Annotated[
    list[Annotated[str, Field(pattern=r"^[0-9]+$")]], Field(min_length=1)
]
Percentile = Annotated[int, Field(ge=0, le=100)]
GeographyType = Literal["Nation", "State", "County", "MSA"]


class CompensationOccupation(BaseModel):
    """Who the estimate is for: at least one of titles or SOCs, plus optional scope filters."""

    model_config = ConfigDict(extra="forbid")
    titles: Codes | None = Field(
        default=None,
        description="Lightcast title IDs, e.g. from normalize_job_title or search_job_titles.",
    )
    socs: Codes | None = Field(
        default=None,
        description="SOC codes such as 15-1252, in the SOC version that get_api_metadata(api='compensation') reports.",
    )
    keyword: Code | None = Field(
        default=None,
        description="Full-text keyword search over postings; supports boolean syntax such as 'Hadoop OR Hive'.",
    )
    skills: Codes | None = Field(
        default=None,
        description="Exact Lightcast skill names, e.g. 'Java (Programming Language)'.",
    )
    skills_operator: Literal["Or", "And"] | None = Field(
        default=None, description="How to combine skills. The service default is Or."
    )
    industries: Codes | None = Field(
        default=None, description="NAICS industry codes that limit the search scope."
    )
    companies: Codes | None = Field(
        default=None,
        description="Normalized company names that limit the search scope.",
    )

    @model_validator(mode="after")
    def require_occupation(self) -> Self:
        if not self.titles and not self.socs:
            raise ValueError("Provide at least one of titles or socs.")
        return self


def _geography(
    state: str | None, msa: str | None, counties: list[str] | None
) -> dict[str, Any]:
    chosen = {
        key: value
        for key, value in (("state", state), ("msa", msa), ("counties", counties))
        if value
    }
    if len(chosen) > 1:
        raise InvalidArgument(
            "Set at most one geography: state, msa or counties. Omit all three for a national estimate."
        )
    return chosen


def _body(occupation: CompensationOccupation | dict[str, Any]) -> dict[str, Any]:
    if not isinstance(occupation, CompensationOccupation):
        occupation = CompensationOccupation.model_validate(occupation)
    return occupation.model_dump(exclude_none=True)


class CompensationAPIClient(BaseLightcastClient):
    def __init__(self) -> None:
        super().__init__("compensation")

    async def get_api_metadata(self) -> dict[str, Any]:
        """The datarun estimates are modeled from and the SOC version to use for socs."""
        datarun = await self._request_json("GET", "datarun")
        soc_version = await self._request_json("GET", "soc_version")
        if not isinstance(datarun, str) or not isinstance(soc_version, str):
            raise APIError("Lightcast returned an unexpected response shape.")
        return {"datarun": datarun, "soc_version": soc_version}

    async def get_geographies(self) -> list[dict[str, Any]]:
        """Every Nation, State, County and MSA code the estimates accept."""
        result = await self._request_json("GET", "geographies")
        try:
            return TypeAdapter(list[dict[str, Any]]).validate_python(result)
        except ValueError:
            raise APIError("Lightcast returned an unexpected response shape.") from None

    async def estimate(
        self,
        occupation: CompensationOccupation | dict[str, Any],
        *,
        state: str | None = None,
        msa: str | None = None,
        counties: list[str] | None = None,
        experience: int | None = None,
        percentiles: list[int] | None = None,
    ) -> dict[str, Any]:
        if experience is not None and percentiles:
            raise InvalidArgument(
                "Custom percentiles cannot be combined with years of experience."
            )
        body = _body(occupation) | _geography(state, msa, counties)
        if experience is not None:
            body["experiences"] = [experience]
        if percentiles:
            body["percentiles"] = percentiles
        return await self.post("estimate", data=body)

    async def estimate_by_experience(
        self,
        occupation: CompensationOccupation | dict[str, Any],
        experiences: list[int],
        *,
        state: str | None = None,
        msa: str | None = None,
        counties: list[str] | None = None,
    ) -> dict[str, Any]:
        if not experiences:
            raise InvalidArgument("Provide at least one year of experience.")
        body = _body(occupation) | _geography(state, msa, counties)
        body["experiences"] = experiences
        return await self.post("estimate_by_experience", data=body)

    async def estimate_by_msa(
        self,
        occupation: CompensationOccupation | dict[str, Any],
        msas: list[str],
        *,
        experience: int | None = None,
    ) -> dict[str, Any]:
        if not msas:
            raise InvalidArgument("Provide at least one MSA code.")
        body = _body(occupation) | {"msas": msas}
        if experience is not None:
            body["experiences"] = [experience]
        return await self.post("by_msa", data=body)
