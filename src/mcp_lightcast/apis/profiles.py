"""US, Canada and Global Profiles APIs, aggregate endpoints only.

Only ``/meta``, ``/totals`` and ``/rankings/{facet}`` are implemented: they
return counts and rankings. Search, samples and single-profile retrieval return
records about individual people and are deliberately not exposed.
"""

from collections.abc import Sequence
from typing import Any, Literal

from .base import BaseLightcastClient, InvalidArgument, response_data, segment

ProfilesNation = Literal["us", "ca", "global"]
ProfilesMetric = Literal[
    "profiles",
    "unique_schools",
    "unique_companies",
    "estimated_wage_p50",
    "median_years_with_most_recent_company",
    "median_years_in_current_role",
    "median_moves_in_most_recent_company",
    "median_years_of_experience_in_occupation",
]
ProfilesRankingMetric = Literal[
    "profiles",
    "unique_schools",
    "unique_companies",
    "significance",
    "estimated_wage_p50",
]
API_NAMES: dict[str, str] = {
    "us": "profiles_us",
    "ca": "profiles_ca",
    "global": "profiles_global",
}
# The Canada and Global definitions omit estimated wages from totals and ranks.
US_ONLY_METRICS = frozenset({"estimated_wage_p50"})


class ProfilesAPIClient(BaseLightcastClient):
    def __init__(self, nation: ProfilesNation = "us") -> None:
        if nation not in API_NAMES:
            raise ValueError(f"Unknown profiles nation {nation!r}.")
        self.nation = nation
        super().__init__(API_NAMES[nation])

    def _check_metrics(self, metrics: Sequence[str]) -> None:
        unsupported = sorted(set(metrics) & US_ONLY_METRICS)
        if unsupported and self.nation != "us":
            raise InvalidArgument(
                f"{', '.join(unsupported)} is available for US profiles only."
            )

    async def get_api_metadata(self) -> dict[str, Any]:
        """Facets, filters, metrics, taxonomies and the earliest available year."""
        return response_data(await self.get("meta"), dict[str, Any])

    async def get_totals(
        self, filters: dict[str, Any], metrics: Sequence[str] | None = None
    ) -> dict[str, Any]:
        metrics = list(metrics or ["profiles"])
        self._check_metrics(metrics)
        return await self.post("totals", data={"filter": filters, "metrics": metrics})

    async def get_rankings(
        self,
        facet: str,
        filters: dict[str, Any],
        limit: int = 10,
        by: str = "profiles",
    ) -> dict[str, Any]:
        self._check_metrics([by])
        return await self.post(
            f"rankings/{segment(facet)}",
            data={"filter": filters, "rank": {"by": by, "limit": limit}},
        )
