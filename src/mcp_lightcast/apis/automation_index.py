"""Occupation Automation Index API: a 100-based automation risk index by occupation.

Above 100 means above-average automation risk; below 100, below average. The
US and UK datasets are separate, each keyed by that nation's occupation codes.
"""

from collections.abc import Sequence
from typing import Any, Literal

from .base import BaseLightcastClient, response_data, segment

AutomationNation = Literal["us", "uk"]


class AutomationIndexAPIClient(BaseLightcastClient):
    def __init__(self) -> None:
        super().__init__("automation_index")

    async def get_api_metadata(self, nation: AutomationNation = "us") -> dict[str, Any]:
        """Attribution text and the occupation taxonomy version for one nation."""
        return response_data(await self.get(f"{segment(nation)}/meta"), dict[str, Any])

    async def get_index(
        self, nation: AutomationNation = "us", codes: Sequence[str] | None = None
    ) -> dict[str, float | None]:
        """Index by occupation code. Unknown or invalid codes map to ``None``.

        Without ``codes``, the service returns every occupation it has.
        """
        if codes is None:
            response = await self.get(f"{segment(nation)}/data")
        else:
            response = await self.post(f"{segment(nation)}/data", data=list(codes))
        return response_data(response, dict[str, float | None])
