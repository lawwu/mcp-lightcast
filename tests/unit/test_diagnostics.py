"""Exercise the real in-process diagnostic client against synthetic endpoints."""

import logging

import httpx
import pytest

from mcp_lightcast import diagnostics


@pytest.fixture(autouse=True)
def restore_logging():
    logger = logging.getLogger("fastmcp")
    original = logger.level
    yield
    logger.setLevel(original)


async def test_report_records_the_active_release_it_checked(api_mock):
    def answer(request):
        path = request.url.path
        if path == "/classifications":
            data = [{"release": "2026.9"}, {"release": "2026.11"}]
        elif path.startswith("/classifications/"):
            data = ["skills", "titles"]
        else:
            data = {"version": "1.0"}
        return httpx.Response(200, json={"data": data})

    api_mock.add_callback(answer, is_reusable=True)
    report = await diagnostics.run_checks()
    assert report["counts"]["failed"] == 0
    assert report["versions"]["classification"] == "2026.11"
    paths = [req.url.path for req in api_mock.get_requests()]
    assert paths.count("/classifications") == 1
    assert "/classifications/2026.11" in paths


async def test_discovery_alone_does_not_pass_data_checks(api_mock):
    api_mock.add_response(
        json={"datasets": []},
        is_reusable=True,
        url="https://agnitio.emsicloud.com/meta",
    )
    api_mock.add_response(
        json={"datasets": []}, url="https://agnitio.emsicloud.com/meta/definitions"
    )
    api_mock.add_response(json=["base", "example"], is_reusable=True)
    report = await diagnostics.run_core_lmi_checks()
    assert report["counts"] == {"passed": 5, "partial": 3, "failed": 0}
    assert all(
        c["reason"] == "no_numeric_release"
        for c in report["checks"]
        if c["status"] == "partial"
    )
