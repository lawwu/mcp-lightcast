"""Occupational Earnings API: US wage percentiles and employment at or below a wage.

Served from its own host (``LIGHTCAST_OCCUPATIONAL_EARNINGS_URL``). The latest
four dataruns are available; ``GET /v1/us`` lists them. Responses carry no
``data`` envelope and echo the datarun and year they were computed from.
"""

import re
from collections.abc import Sequence
from typing import Any, Literal

from pydantic import TypeAdapter, ValidationError

from .base import APIError, BaseLightcastClient, InvalidArgument, segment

GeoType = Literal["fips", "zip"]
WagePer = Literal["hourly", "annual"]
SOC_DETAILED = re.compile(r"\d{2}-\d{4}")
ZIP_CODE = re.compile(r"\d{5}")
DATARUN = re.compile(r"(\d{4})\.(\d+)")


def _numbers(values: Sequence[float]) -> list[str]:
    """The service wants numeric strings sorted low to high."""
    return [str(value) for value in sorted(values)]


def _latest(dataruns: Sequence[str]) -> str:
    """Dataruns are YYYY.Q and the service does not list them in order."""
    ranked: list[tuple[tuple[int, int], str]] = []
    for run in dataruns:
        match = DATARUN.fullmatch(run)
        if match is None:
            raise APIError("Lightcast returned an unexpected datarun list.")
        ranked.append(((int(match.group(1)), int(match.group(2))), run))
    if not ranked:
        raise APIError("Lightcast returned an empty datarun list.")
    return max(ranked)[1]


class OccupationalEarningsAPIClient(BaseLightcastClient):
    def __init__(self) -> None:
        super().__init__("occupational_earnings")

    async def _strings(self, endpoint: str) -> list[str]:
        result = await self._request_json("GET", endpoint)
        try:
            return TypeAdapter(list[str]).validate_python(result)
        except ValidationError:
            raise APIError("Lightcast returned an unexpected response shape.") from None

    async def get_dataruns(self) -> list[str]:
        """Available dataruns, in the order the service lists them."""
        return await self._strings("v1/us")

    async def resolve_datarun(self, datarun: str | None) -> str:
        if datarun is not None and datarun != "latest":
            return datarun
        return _latest(await self.get_dataruns())

    async def get_years(self, datarun: str) -> list[str]:
        return await self._strings(f"v1/us/{segment(datarun)}/years")

    async def get_api_metadata(self, datarun: str = "latest") -> dict[str, Any]:
        """The resolved datarun and its earnings years; for ``latest``, also
        every available datarun."""
        metadata: dict[str, Any] = {}
        if datarun == "latest":
            metadata["dataruns"] = await self.get_dataruns()
            datarun = _latest(metadata["dataruns"])
        metadata["datarun"] = datarun
        metadata["years"] = await self.get_years(datarun)
        return metadata

    @staticmethod
    def _query(
        areas: Sequence[str],
        classes: Sequence[int],
        geotype: GeoType,
        occupations: Sequence[str] | None,
    ) -> dict[str, Any]:
        if not areas or not classes:
            raise InvalidArgument("At least one area and one class code are required.")
        if geotype == "zip" and (
            bad := [area for area in areas if not ZIP_CODE.fullmatch(area)]
        ):
            raise InvalidArgument(f"ZIP codes must be 5 digits; got {bad!r}.")
        body: dict[str, Any] = {
            "geotype": geotype,
            "areas": list(areas),
            "classes": list(classes),
        }
        if occupations is not None:
            if bad := [occ for occ in occupations if not SOC_DETAILED.fullmatch(occ)]:
                raise InvalidArgument(
                    f"Occupations must be detailed SOC codes such as 15-1252; got {bad!r}."
                )
            body["occupations"] = list(occupations)
        return body

    async def percentile_wages(
        self,
        areas: Sequence[str],
        classes: Sequence[int],
        geotype: GeoType = "fips",
        occupations: Sequence[str] | None = None,
        percentiles: Sequence[float] | None = None,
        datarun: str | None = None,
    ) -> dict[str, Any]:
        body = self._query(areas, classes, geotype, occupations)
        if percentiles is not None:
            body["percentiles"] = _numbers(percentiles)
        run = await self.resolve_datarun(datarun)
        return await self.post(f"v1/us/{segment(run)}/percentile_wages", data=body)

    async def employment_at_wage(
        self,
        wages: Sequence[float],
        areas: Sequence[str],
        classes: Sequence[int],
        geotype: GeoType = "fips",
        occupations: Sequence[str] | None = None,
        wage_per: WagePer | None = None,
        year: int | None = None,
        datarun: str | None = None,
        top_occupations: int | None = None,
    ) -> dict[str, Any]:
        """Jobs at or below each wage; with ``top_occupations``, also the
        occupations with the most such jobs (the ``_by_occ`` endpoint)."""
        if not wages:
            raise InvalidArgument("At least one wage is required.")
        body = self._query(areas, classes, geotype, occupations)
        body["wages"] = _numbers(wages)
        if wage_per is not None:
            body["wage_per"] = wage_per
        if year is not None:
            body["year"] = year
        endpoint = "employment_at_wage"
        if top_occupations is not None:
            endpoint = "employment_at_wage_by_occ"
            body["topN"] = top_occupations
        run = await self.resolve_datarun(datarun)
        return await self.post(f"v1/us/{segment(run)}/{endpoint}", data=body)
