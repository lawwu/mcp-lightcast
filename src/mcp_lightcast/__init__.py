"""MCP server for Lightcast API integration."""

import asyncio
import logging
import os
from importlib.metadata import version
from pathlib import Path
from typing import Literal

import click
from pydantic import ValidationError
from pydantic_settings import SettingsError


@click.command()
@click.option(
    "--env-file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="Path to a .env file.",
)
@click.option(
    "--transport",
    type=click.Choice(["stdio", "streamable-http"]),
    default="stdio",
    show_default=True,
)
@click.option(
    "--log-level",
    type=click.Choice(["DEBUG", "INFO", "WARNING", "ERROR"]),
    default="INFO",
)
@click.option(
    "--quiet", "-q", is_flag=True, help="Suppress logging and the server banner."
)
@click.option(
    "--host", default="127.0.0.1", show_default=True, help="HTTP bind address."
)
@click.option("--port", type=click.IntRange(1, 65535), default=3000, show_default=True)
@click.option(
    "--validate-config",
    is_flag=True,
    help="Verify credentials with Lightcast, then exit.",
)
@click.version_option(version=version("mcp-lightcast"))
@click.pass_context
def main(
    ctx: click.Context,
    env_file: Path | None,
    transport: Literal["stdio", "streamable-http"],
    log_level: str,
    quiet: bool,
    host: str,
    port: int,
    validate_config: bool,
) -> None:
    """Connect MCP clients to Lightcast's labor-market APIs."""
    from .settings import get_server_settings, get_settings, selected_env_file

    # FastMCP also reads a dotenv file at import time. Use the same explicit
    # source without copying the file's credentials into the process environment.
    source = (env_file or Path(".env")).resolve()
    ctx.with_resource(selected_env_file(source))
    if env_file and "FASTMCP_ENV_FILE" not in os.environ:
        os.environ["FASTMCP_ENV_FILE"] = str(source)
        ctx.call_on_close(lambda: os.environ.pop("FASTMCP_ENV_FILE", None))
    try:
        config = get_settings()
        get_server_settings()
    except SettingsError:
        raise click.ClickException(
            "LIGHTCAST_API_SCOPES must be a JSON object mapping API names to scopes."
        ) from None
    except ValidationError as exc:
        error = exc.errors(include_input=False)[0]
        raise click.ClickException(
            f"Invalid {error['loc'][0]}. {error['msg']}."
        ) from None

    effective_level = "CRITICAL" if quiet else log_level
    logging.basicConfig(
        level=getattr(logging, effective_level),
        format="%(levelname)s %(name)s: %(message)s",
    )
    # HTTP request logging can expose query text; keep it off by default.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if config.credential_mode == "headers" and (
        transport != "streamable-http" or validate_config
    ):
        raise click.ClickException(
            "Header credentials require --transport streamable-http and cannot use "
            "--validate-config; credentials are supplied on each HTTP request."
        )
    if config.credential_mode == "environment" and (
        not config.client_id or not config.client_secret
    ):
        raise click.ClickException(
            "Set LIGHTCAST_CLIENT_ID and LIGHTCAST_CLIENT_SECRET (or use --env-file)."
        )
    if validate_config:
        from .auth.oauth import AuthenticationError, LightcastAuth

        try:
            asyncio.run(LightcastAuth(config).get_access_token())
        except AuthenticationError as exc:
            raise click.ClickException(str(exc)) from None
        click.echo("Configuration and authentication verified.", err=True)
        return
    from .server import mcp

    kwargs: dict[str, object] = (
        {"host": host, "port": port, "host_origin_protection": True}
        if transport == "streamable-http"
        else {}
    )
    if transport == "streamable-http" and quiet:
        kwargs["uvicorn_config"] = {"access_log": False}
    mcp.run(
        transport=transport, show_banner=not quiet, log_level=effective_level, **kwargs
    )
