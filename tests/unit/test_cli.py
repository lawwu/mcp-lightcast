"""Configuration is loaded before auth; stdout stays available for MCP JSON-RPC."""

import pytest
from click.testing import CliRunner

from mcp_lightcast import main
from mcp_lightcast.auth.oauth import LightcastAuth


def test_env_file_applies_before_auth(tmp_path, monkeypatch):
    for key in ("LIGHTCAST_CLIENT_ID", "LIGHTCAST_CLIENT_SECRET"):
        monkeypatch.delenv(key, raising=False)
    env = tmp_path / "credentials.env"
    env.write_text(
        "LIGHTCAST_CLIENT_ID=from-file\nLIGHTCAST_CLIENT_SECRET=secret-from-file\n"
    )

    async def token(self, scope=None):
        assert self.config.client_id == "from-file"
        assert self.config.client_secret == "secret-from-file"
        return "test-token"

    monkeypatch.setattr(LightcastAuth, "get_access_token", token)
    result = CliRunner().invoke(main, ["--env-file", str(env), "--validate-config"])
    assert result.exit_code == 0, result.output
    assert result.stdout == ""
    assert "verified" in result.stderr
    assert "secret-from-file" not in result.output


def test_stdio_default_has_no_stdout(monkeypatch):
    from mcp_lightcast.server import mcp

    calls = []
    monkeypatch.setattr(mcp, "run", lambda **kwargs: calls.append(kwargs))
    result = CliRunner().invoke(main, [])
    assert result.exit_code == 0, result.output
    assert result.stdout == ""
    assert calls[0]["transport"] == "stdio"


def test_explicit_http_transport(monkeypatch):
    from mcp_lightcast.server import mcp

    calls = []
    monkeypatch.setattr(mcp, "run", lambda **kwargs: calls.append(kwargs))
    result = CliRunner().invoke(
        main, ["--transport", "streamable-http", "--port", "3001"]
    )
    assert result.exit_code == 0
    assert calls[0]["host"] == "127.0.0.1" and calls[0]["port"] == 3001

    assert calls[0]["host_origin_protection"] is True


def test_headers_allow_http_startup_without_server_credentials(monkeypatch):
    from mcp_lightcast.server import mcp

    monkeypatch.setenv("LIGHTCAST_CREDENTIAL_MODE", "headers")
    monkeypatch.setenv("LIGHTCAST_CLIENT_ID", "")
    monkeypatch.setenv("LIGHTCAST_CLIENT_SECRET", "")
    calls = []
    monkeypatch.setattr(mcp, "run", lambda **kwargs: calls.append(kwargs))
    result = CliRunner().invoke(main, ["--transport", "streamable-http"])
    assert result.exit_code == 0, result.output
    assert calls[0]["host_origin_protection"] is True


@pytest.mark.parametrize(
    "args", [[], ["--transport", "streamable-http", "--validate-config"]]
)
def test_headers_reject_stdio_and_local_validation(monkeypatch, args):
    monkeypatch.setenv("LIGHTCAST_CREDENTIAL_MODE", "headers")
    result = CliRunner().invoke(main, args)
    assert result.exit_code != 0
    assert "Header credentials require" in result.output


def test_explicit_file_replaces_cwd_defaults_and_respects_process_env(
    tmp_path, monkeypatch
):
    import os

    from mcp_lightcast.settings import get_server_settings

    monkeypatch.chdir(tmp_path)
    for key in ("LIGHTCAST_OAUTH_URL", "MCP_SERVER_NAME", "FASTMCP_ENV_FILE"):
        monkeypatch.delenv(key, raising=False)
    (tmp_path / ".env").write_text(
        "LIGHTCAST_OAUTH_URL=https://cwd.invalid/token\nMCP_SERVER_NAME=cwd\n"
    )
    selected = tmp_path / "selected.env"
    selected.write_text("LIGHTCAST_CLIENT_ID=ignored\n")
    monkeypatch.setenv("LIGHTCAST_CLIENT_ID", "override")

    async def token(self, scope=None):
        assert self.config.client_id == "override"
        assert self.config.oauth_url == "https://auth.emsicloud.com/connect/token"
        assert get_server_settings().server_name == "lightcast-mcp-server"
        assert os.environ["FASTMCP_ENV_FILE"] == str(selected.resolve())
        return "synthetic"

    monkeypatch.setattr(LightcastAuth, "get_access_token", token)
    result = CliRunner().invoke(
        main, ["--env-file", str(selected), "--validate-config"]
    )
    assert result.exit_code == 0, result.exception
    assert "FASTMCP_ENV_FILE" not in os.environ
    assert get_server_settings().server_name == "cwd"


@pytest.mark.parametrize(
    "key",
    [
        "LIGHTCAST_API_SCOPES",
        "LIGHTCAST_CREDENTIAL_MODE",
        "LIGHTCAST_REQUESTS_PER_SECOND",
        "MASK_ERROR_DETAILS",
    ],
)
def test_invalid_configuration_is_short_and_sanitized(monkeypatch, key):
    monkeypatch.setenv(key, "private-invalid-input")
    result = CliRunner().invoke(main, ["--validate-config"])
    assert result.exit_code == 1
    assert key in result.stderr and "Traceback" not in result.stderr
    assert "private-invalid-input" not in result.stderr


def test_quiet_stdio_subprocess_has_no_startup_logs(tmp_path):
    import subprocess
    import sys

    env = tmp_path / "selected.env"
    env.write_text("LIGHTCAST_CLIENT_ID=test\nLIGHTCAST_CLIENT_SECRET=synthetic\n")
    result = subprocess.run(
        [sys.executable, "-m", "mcp_lightcast", "--env-file", str(env), "--quiet"],
        cwd=tmp_path,
        input="",
        text=True,
        capture_output=True,
        timeout=20,
        check=True,
    )
    assert result.stdout == ""
    assert "Starting MCP server" not in result.stderr
