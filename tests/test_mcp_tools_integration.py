"""Opt-in metadata-only tests. For data operations use mcp_lightcast.diagnostics."""

import pytest
from fastmcp import Client

from mcp_lightcast.server import mcp

pytestmark = pytest.mark.live


@pytest.mark.parametrize(
    ("tool", "arguments"),
    [
        *(
            ("get_api_metadata", {"api": api})
            for api in (
                "skills",
                "titles",
                "similarity",
                "benchmark",
                "pathways",
                "postings",
            )
        ),
        ("list_classification_releases", {}),
        ("list_core_lmi_datasets", {}),
    ],
)
async def test_live_metadata(tool, arguments):
    async with Client(mcp) as client:
        result = await client.call_tool(tool, arguments)
        assert result.data
