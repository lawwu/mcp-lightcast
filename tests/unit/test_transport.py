"""Transport resilience without retries that exhaust a quota."""

import httpx
import pytest

from mcp_lightcast.apis.base import (
    APIError,
    BaseLightcastClient,
    RateLimitError,
    RequestRuntime,
    segment,
)
from mcp_lightcast.auth.oauth import AuthenticationError


@pytest.mark.parametrize(
    "api,path",
    [
        ("skills", "skills"),
        ("titles", "titles"),
        ("similarity", "similarity"),
        ("job_postings", "jpa"),
        ("occupation_benchmark", "occupation-benchmark"),
        ("career_pathways", "career-pathways"),
    ],
)
async def test_custom_base_url_is_respected(api, path, monkeypatch):
    monkeypatch.setenv("LIGHTCAST_BASE_URL", "https://example.test/api/")
    async with BaseLightcastClient(api) as c:
        assert c.base_url == f"https://example.test/api/{path}"


async def test_scope_override(monkeypatch):
    monkeypatch.setenv("LIGHTCAST_API_SCOPES", '{"classification":"lightcast_open"}')
    async with BaseLightcastClient("classification") as c:
        assert c.required_scope == "lightcast_open"


async def test_short_retry_after_is_honored(api_mock):
    api_mock.add_response(status_code=429, headers={"Retry-After": "0"})
    api_mock.add_response(json={"data": []})
    async with BaseLightcastClient("skills") as c:
        assert await c.get("meta") == {"data": []}
    assert len(api_mock.get_requests()) == 2


@pytest.mark.parametrize(
    "headers", [{"RateLimit-Reset": "9999999999"}, {"Retry-After": "3600"}]
)
async def test_quota_is_not_retried(api_mock, headers):
    api_mock.add_response(status_code=429, headers=headers)
    async with BaseLightcastClient("titles") as c:
        with pytest.raises(RateLimitError) as exc:
            await c.get("meta")
    assert exc.value.status_code == 429
    assert len(api_mock.get_requests()) == 1


async def test_401_refreshes_only_once(api_mock):
    api_mock.add_response(status_code=401)
    api_mock.add_response(status_code=401)
    async with BaseLightcastClient("titles") as c:
        with pytest.raises(APIError) as exc:
            await c.get("meta")
    assert exc.value.status_code == 401
    requests = api_mock.get_requests()
    assert len(requests) == 2
    assert requests[0].headers["Authorization"] != requests[1].headers["Authorization"]


async def test_non_json_response_fails(api_mock):
    api_mock.add_response(text="not JSON")
    async with BaseLightcastClient("skills") as c:
        with pytest.raises(APIError, match="invalid JSON"):
            await c.get("meta")


async def test_transient_retries_are_bounded(api_mock, clock):
    for _ in range(3):
        api_mock.add_response(status_code=503)
    async with BaseLightcastClient("skills") as c:
        with pytest.raises(APIError) as exc:
            await c.get("meta")
    assert exc.value.status_code == 503
    assert len(api_mock.get_requests()) == 3
    assert 0.5 in clock.delays and 1.0 in clock.delays


async def test_transient_backoff_respects_five_configured_retries(
    api_mock, clock, monkeypatch
):
    monkeypatch.setenv("LIGHTCAST_MAX_RETRIES", "5")
    for _ in range(5):
        api_mock.add_response(status_code=503)
    api_mock.add_response(json={"data": []})
    async with BaseLightcastClient("skills") as client:
        assert await client.get("meta") == {"data": []}
    assert 8.0 in clock.delays


async def test_transport_exception_is_sanitized(api_mock):
    api_mock.add_exception(httpx.ReadTimeout("secret request text"))
    async with BaseLightcastClient("skills") as c:
        with pytest.raises(APIError, match="ReadTimeout") as exc:
            await c.get("meta")
    assert "secret request text" not in str(exc.value)


@pytest.mark.parametrize("error", [httpx.ConnectError, httpx.ConnectTimeout])
async def test_unopened_connections_are_retried_within_bounds(api_mock, clock, error):
    api_mock.add_exception(error("refused"))
    api_mock.add_response(json={"data": []})
    async with BaseLightcastClient("skills") as c:
        assert await c.get("meta") == {"data": []}
    assert 0.5 in clock.delays
    for _ in range(3):
        api_mock.add_exception(error("refused"))
    async with BaseLightcastClient("skills") as c:
        with pytest.raises(APIError, match=error.__name__):
            await c.get("meta")
    assert len(api_mock.get_requests()) == 5


@pytest.mark.parametrize(
    "error", [httpx.ReadTimeout, httpx.ReadError, httpx.RemoteProtocolError]
)
async def test_requests_lightcast_may_have_metered_are_not_retried(api_mock, error):
    api_mock.add_exception(error("dropped"))
    async with BaseLightcastClient("companies") as c:
        with pytest.raises(APIError):
            await c.post("versions/latest/normalize", data={"term": "Amazon"})
    assert len(api_mock.get_requests()) == 1


@pytest.mark.parametrize("failures,succeeds", [(2, True), (3, False)])
async def test_token_requests_retry_unopened_connections(clock, failures, succeeds):
    attempts = []

    def respond(request):
        if request.url.path == "/connect/token":
            attempts.append(request)
            if len(attempts) <= failures:
                raise httpx.ConnectError("refused")
            return httpx.Response(
                200,
                json={"access_token": "t", "token_type": "Bearer", "expires_in": 60},
            )
        return httpx.Response(200, json={"data": []})

    runtime = RequestRuntime(
        transport_factory=lambda: httpx.MockTransport(respond), clock=clock
    )
    with runtime.context():
        async with BaseLightcastClient("skills") as c:
            if succeeds:
                assert await c.get("meta") == {"data": []}
            else:
                with pytest.raises(AuthenticationError):
                    await c.get("meta")
    assert len(attempts) == 3
    assert clock.delays[:2] == [0.5, 1.0]


@pytest.mark.parametrize("value", ["", ".", ".."])
def test_bad_segments(value):
    with pytest.raises(ValueError):
        segment(value)


def test_identifiers_are_url_encoded():
    assert segment("a/b?x=y") == "a%2Fb%3Fx%3Dy"


async def test_cancellation_propagates_without_retry(api_mock):
    import asyncio

    api_mock.add_exception(asyncio.CancelledError())
    async with BaseLightcastClient("skills") as client:
        with pytest.raises(asyncio.CancelledError):
            await client.get("meta")
    assert len(api_mock.get_requests()) == 1
