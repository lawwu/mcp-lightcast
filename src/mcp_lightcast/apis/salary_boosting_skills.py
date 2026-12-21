"""Salary Boosting Skills API: skills associated with higher pay in an occupation.

The service documents one data operation, ``POST /dimensions/{dimension}``,
for a single occupation code in the SOC, O*NET, LOT occupation or LOT
specialized occupation taxonomy.
"""

import re
from typing import Any, Literal

from .base import BaseLightcastClient, InvalidArgument, response_data, segment

SalaryBoostingDimension = Literal["soc", "onet", "lotocc", "lotspecocc"]
LotVersion = Literal["6", "7"]

# Code formats from the service's request schema.
OCCUPATION_CODE_FORMATS: dict[str, tuple[re.Pattern[str], str]] = {
    "soc": (re.compile(r"\d{2}-\d{4}"), "NN-NNNN, e.g. 41-9022"),
    "onet": (re.compile(r"\d{2}-\d{4}\.\d{2}"), "NN-NNNN.NN, e.g. 29-1141.00"),
    "lotocc": (re.compile(r"\d{6}"), "6 digits, e.g. 111915"),
    "lotspecocc": (re.compile(r"\d{8}"), "8 digits, e.g. 23151016"),
}


def _taxonomy_params(
    lot_version: str | None, new_taxonomy_versions: bool | None
) -> dict[str, Any] | None:
    params: dict[str, Any] = {}
    if lot_version is not None:
        params["lot_version"] = lot_version
    if new_taxonomy_versions is not None:
        params["new_taxonomy_versions"] = str(new_taxonomy_versions).lower()
    return params or None


class SalaryBoostingSkillsAPIClient(BaseLightcastClient):
    def __init__(self) -> None:
        super().__init__("salary_boosting_skills")

    async def get_api_metadata(
        self,
        lot_version: LotVersion | None = None,
        new_taxonomy_versions: bool | None = None,
    ) -> dict[str, Any]:
        """Attribution, dimensions, model version and supported taxonomy versions."""
        response = await self.get(
            "meta", params=_taxonomy_params(lot_version, new_taxonomy_versions)
        )
        return response_data(response, dict[str, Any])

    async def get_salary_boosting_skills(
        self,
        occupation_id: str,
        dimension: SalaryBoostingDimension = "soc",
        lot_version: LotVersion | None = None,
        new_taxonomy_versions: bool | None = None,
    ) -> dict[str, Any]:
        """The envelope as returned, so an "insufficient data" warning survives."""
        pattern, example = OCCUPATION_CODE_FORMATS[dimension]
        if not pattern.fullmatch(occupation_id):
            raise InvalidArgument(
                f"A {dimension} occupation code must be {example}; got {occupation_id!r}."
            )
        response = await self.post(
            f"dimensions/{segment(dimension)}",
            data={"id": occupation_id},
            params=_taxonomy_params(lot_version, new_taxonomy_versions),
        )
        response_data(response, dict[str, Any])
        return response
