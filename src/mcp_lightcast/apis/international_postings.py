"""UK, Canada, and Global Job Postings APIs.

The three services share the US JPA contract (a required ``filter.when``,
native filter fields, ``/postings``, ``/totals``, ``/rankings/{facet}``, and
``/taxonomies/{facet}``), but each has its own base path and OAuth scope.
"""

from collections.abc import Sequence
from typing import Any, Literal

from .base import BaseLightcastClient, response_data, segment
from .job_postings import PostingFilters

PostingsNation = Literal["uk", "ca", "global"]
TotalsMetric = Literal[
    "unique_postings",
    "duplicate_postings",
    "total_postings",
    "posting_intensity",
    "unique_companies",
    "median_posting_duration",
    "min_salary",
    "median_salary",
    "max_salary",
    "average_salary",
    "median_years_of_experience_required",
]
# The rank-by metrics every one of the three services documents.
RankingMetric = Literal[
    "unique_postings",
    "duplicate_postings",
    "total_postings",
    "posting_intensity",
    "unique_companies",
    "significance",
]

API_NAMES: dict[str, str] = {
    "uk": "postings_uk",
    "ca": "postings_ca",
    "global": "postings_global",
}
# Present in each service's postingFields; the documented default adds the full body.
DEFAULT_FIELDS = ["id", "title_raw", "company_name", "city_name", "posted", "url"]


def _filter(filters: dict[str, Any]) -> dict[str, Any]:
    return PostingFilters.model_validate(filters).model_dump(exclude_unset=True)


class InternationalPostingsAPIClient(BaseLightcastClient):
    """Client for one nation's Job Postings API: ``uk``, ``ca`` or ``global``."""

    def __init__(self, nation: PostingsNation) -> None:
        if nation not in API_NAMES:
            raise ValueError("Postings nation must be 'uk', 'ca' or 'global'.")
        self.nation = nation
        super().__init__(API_NAMES[nation])

    async def get_api_metadata(self) -> dict[str, Any]:
        """Filters, facets, metrics, posting fields, taxonomies and available months."""
        return response_data(await self.get("meta"), dict[str, Any])

    async def search_postings(
        self,
        filters: dict[str, Any],
        limit: int = 10,
        page: int = 1,
        fields: list[str] | None = None,
    ) -> dict[str, Any]:
        return await self.post(
            "postings",
            data={
                "filter": _filter(filters),
                "limit": limit,
                "page": page,
                "fields": fields or DEFAULT_FIELDS,
            },
        )

    async def get_posting(self, posting_id: str) -> dict[str, Any]:
        return await self.get(f"postings/{segment(posting_id)}")

    async def get_totals(
        self, filters: dict[str, Any], metrics: Sequence[str] | None = None
    ) -> dict[str, Any]:
        return await self.post(
            "totals",
            data={
                "filter": _filter(filters),
                "metrics": list(metrics or ["unique_postings"]),
            },
        )

    async def get_rankings(
        self,
        facet: str,
        filters: dict[str, Any],
        limit: int = 10,
        by: str = "unique_postings",
    ) -> dict[str, Any]:
        return await self.post(
            f"rankings/{segment(facet)}",
            data={"filter": _filter(filters), "rank": {"by": by, "limit": limit}},
        )

    async def search_taxonomy(
        self, facet: str, query: str | None = None, limit: int = 10
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"limit": limit}
        if query is not None:
            params["q"] = query
        return await self.get(f"taxonomies/{segment(facet)}", params=params)
