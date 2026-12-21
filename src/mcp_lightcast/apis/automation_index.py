"""Occupation Automation Index API: automation risk by occupation.

The US and UK datasets use different scales. The US index is 100-based: above
100 means above-average risk. The UK index estimates the share of working time,
from 0% to 100%, spent on tasks at high risk of automation. Each is keyed by
that nation's own occupation codes, and the two must not be compared.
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
