"""Occupation Benchmark tools."""

from typing import Annotated, Any, Literal

from fastmcp import FastMCP
from pydantic import Field

from ..apis.occupation_benchmark import OccupationBenchmarkAPIClient
from .types import READ_ONLY, LotVersion, Text


def register_occupation_benchmark_tools(mcp: FastMCP) -> None:
    @mcp.tool(tags={"benchmarks"}, annotations=READ_ONLY)
    async def get_occupation_benchmark(
        occupation_id: Annotated[
            Text,
            Field(
                description="LOT occupation or specialized-occupation ID matching dimension. SOC codes are not accepted."
            ),
        ],
        metrics: Annotated[
            list[str] | None,
            Field(
                description="Benchmark dataset names, e.g. salary, demand or specializedSkills; get_api_metadata(api='benchmark') lists them. Omit for the defaults."
            ),
        ] = None,
        region: Annotated[
            dict[str, str] | None,
            Field(
                description='Region to benchmark in, e.g. {"nation": "us"}; get_api_metadata(api=\'benchmark\') lists regions.'
            ),
        ] = None,
        dimension: Annotated[
            Literal["lotocc", "lotspecocc"],
            Field(
                description="Taxonomy of occupation_id: lotocc (LOT occupation) or lotspecocc (LOT specialized occupation)."
            ),
        ] = "lotocc",
        lot_version: LotVersion = "7",
    ) -> dict[str, Any]:
        """Benchmark a LOT occupation's salary, demand and skills. Preserves warnings about datasets your account cannot access."""
        async with OccupationBenchmarkAPIClient() as client:
            return await client.get_benchmark_data(
                occupation_id, metrics, region, dimension, lot_version
            )
