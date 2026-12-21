"""Projected Occupation Growth API: employment growth projections for an occupation.

The service documents one data operation, ``POST /dimensions/{dimension}``, for
one Lightcast Occupation Taxonomy (LOT) occupation or specialized occupation,
nationally or for one US state.
"""

import re
from typing import Any, Literal

from .base import BaseLightcastClient, InvalidArgument, response_data, segment
from .salary_boosting_skills import (
    OCCUPATION_CODE_FORMATS,
    LotVersion,
    taxonomy_params,
)

OccupationGrowthDimension = Literal["lotocc", "lotspecocc"]
STATE_FIPS = re.compile(r"\d{2}")


class ProjectedOccupationGrowthAPIClient(BaseLightcastClient):
    def __init__(self) -> None:
        super().__init__("projected_occupation_growth")

    async def get_api_metadata(
        self,
        lot_version: LotVersion | None = None,
        new_taxonomy_versions: bool | None = None,
    ) -> dict[str, Any]:
        """Attribution, dimensions, model and taxonomy versions, and supported regions."""
        response = await self.get(
            "meta", params=taxonomy_params(lot_version, new_taxonomy_versions)
        )
        return response_data(response, dict[str, Any])

    async def get_projected_growth(
        self,
        occupation_id: str,
        dimension: OccupationGrowthDimension = "lotocc",
        state: str | None = None,
        lot_version: LotVersion | None = None,
        new_taxonomy_versions: bool | None = None,
    ) -> dict[str, Any]:
        """The envelope as returned; without ``state`` no region is sent."""
        pattern, example = OCCUPATION_CODE_FORMATS[dimension]
        if not pattern.fullmatch(occupation_id):
            raise InvalidArgument(
                f"A {dimension} occupation code must be {example}; got {occupation_id!r}."
            )
        body: dict[str, Any] = {"id": occupation_id}
        if state is not None:
            if not STATE_FIPS.fullmatch(state):
                raise InvalidArgument(
                    f"state must be a 2-digit state FIPS code, e.g. 25; got {state!r}."
                )
            body["region"] = {"level": "state", "id": state}
        response = await self.post(
            f"dimensions/{segment(dimension)}",
            data=body,
            params=taxonomy_params(lot_version, new_taxonomy_versions),
        )
        response_data(response, dict[str, Any])
        return response
