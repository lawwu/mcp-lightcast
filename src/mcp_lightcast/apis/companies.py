"""Lightcast Companies API: the company library and company-name normalization."""

from typing import Any

from .base import BaseLightcastClient, ResultList, response_data, segment


class CompaniesAPIClient(BaseLightcastClient):
    """Client for the Companies API; uses the default (``emsi_open``) scope."""

    def __init__(self) -> None:
        super().__init__("companies")

    async def get_api_metadata(self, version: str = "latest") -> dict[str, Any]:
        """Version metadata: version, available fields and company count.

        With ``latest``, the service metadata (latest version and attribution) is
        merged in, so callers can pin the resolved version.
        """
        version_meta = response_data(
            await self.get(f"versions/{segment(version)}", version=version),
            dict[str, Any],
        )
        if version != "latest":
            return version_meta
        service_meta = response_data(await self.get("meta"), dict[str, Any])
        return service_meta | version_meta

    async def search_companies(
        self,
        query: str | None = None,
        limit: int = 10,
        fields: list[str] | None = None,
        after: str | None = None,
        version: str = "latest",
    ) -> dict[str, Any]:
        """Companies sorted by ID; ``after`` in the response fetches the next page."""
        params: dict[str, Any] = {"limit": limit}
        if query is not None:
            params["q"] = query
        if fields:
            params["fields"] = ",".join(fields)
        if after is not None:
            params["after"] = after
        response = await self.get(
            f"versions/{segment(version)}/companies", params=params, version=version
        )
        response_data(response, list[dict[str, Any]])
        return response

    async def get_company(
        self, company_id: str, version: str = "latest"
    ) -> dict[str, Any]:
        response = await self.get(
            f"versions/{segment(version)}/companies/{segment(company_id)}",
            version=version,
        )
        return response_data(response, dict[str, Any])

    async def bulk_retrieve_companies(
        self,
        company_ids: list[str],
        fields: list[str] | None = None,
        version: str = "latest",
    ) -> list[dict[str, Any]]:
        data: dict[str, Any] = {"ids": company_ids}
        if fields:
            data["fields"] = fields
        response = await self.post(
            f"versions/{segment(version)}/companies", data=data, version=version
        )
        return ResultList(response, list[dict[str, Any]])

    async def normalize_company(
        self, name: str, fields: list[str] | None = None, version: str = "latest"
    ) -> dict[str, Any]:
        """Best-matching Lightcast company for a raw name. Separately licensed and quota-limited."""
        data: dict[str, Any] = {"term": name}
        if fields:
            data["fields"] = fields
        response = await self.post(
            f"versions/{segment(version)}/normalize", data=data, version=version
        )
        response_data(response, dict[str, Any])
        return response
