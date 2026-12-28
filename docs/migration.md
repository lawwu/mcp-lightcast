# Migration guide

## Upgrading from 0.7 to 0.8

No tools were renamed or removed. Refresh the tool catalog if your MCP client caches schemas: there are now 56 tools instead of 55, and two gained an optional input. Python 3.14 or newer is still required.

- **Analysis skills.** A new tool, `get_analysis_skill`, returns an [analysis skill](skills.md) to clients that support only tools. Set `MCP_SKILL_TOOL=false` to remove it.
- **Similarity cutoff.** `find_similar_skills` takes `min_score` and `normalize_title_and_get_skills` takes `min_skill_score`. Both default to 0.5, the cutoff already in use, so results are unchanged.
- **Documentation on your server.** Over HTTP, `/docs/` now serves this documentation, and the [landing page](deployment.md#http-landing-page) links to it. `/docs` used to show the landing page, which is now only at `/`.
- **Connection failures.** Connections that can't be opened are retried, up to `LIGHTCAST_MAX_RETRIES`.
- **Docker.** Change a pinned `0.7` image tag to `0.8.0` for this release or `0.8` to follow the new minor series.

## Upgrading from 0.6 to 0.7

This release changes tool names and one input after an MCP quality audit. Refresh the tool catalog if your MCP client caches schemas. The catalog has 55 tools instead of 37: one metadata tool replaces seven, and the rest cover new API families. Python 3.14 or newer is still required.

| Before | Now |
| --- | --- |
| `get_skills_metadata`, `get_titles_metadata`, `get_postings_metadata`, `get_classification_metadata`, `get_similarity_metadata`, `get_benchmark_metadata`, `get_pathways_metadata` | `get_api_metadata` with `api` set to `skills`, `titles`, `postings`, `classification`, `similarity`, `benchmark` or `pathways`. `version` applies to `skills`, `titles` and `classification`. |
| `normalize_title_and_extract_skills` | `classify_title_and_extract_skills`, same inputs and result. The Python function keeps its old name as an alias. |
| `skill_type: "ST1,ST2"` on `search_skills` and `normalize_title_and_get_skills` | `skill_types: ["ST1", "ST2"]` |

Every tool parameter now has a description in its schema, the server reports a display title and icon, and invalid list cursors are rejected with error -32602. Results are unchanged.

The server now also lists [analysis skills](skills.md) as `skill://` resources, two for each skill. A client that lists every resource will see them beside `lightcast://server/info` and `lightcast://server/health`.

- **Access.** Most new API families need their own Lightcast scope. See [API coverage](api-coverage.md) for each one.
- **FastMCP.** The minimum version is now 4.2.2.
- **Docker.** Change a pinned `0.6` image tag to `0.7.0` for this release or `0.7` to follow the new minor series.

## Upgrading from 0.5 to 0.6

Install 0.6.1; 0.6.0 was not published to PyPI. There are no tool, configuration or
credential changes. All 37 tools keep their names,
inputs and results. Python 3.14 or newer is still required.

- **HTTP routes.** `GET /` and `GET /docs` now serve a browser [landing page](deployment.md#http-landing-page) instead of 404. Point liveness checks at `/health`.
- **Docker.** Change a pinned `0.5` image tag to `0.6.1` for this release or `0.6` to follow the new minor series.

## Upgrading from 0.4 to 0.5.0

All 37 tool names remain available. Refresh the tool catalog if your MCP client
caches schemas. Python 3.14 or newer is still required.

- **Configuration.** If you use `--env-file`, put all required file-based Lightcast and server settings in that file. The CLI reads the working directory's `.env` only when you omit the flag. Process environment variables still take precedence.
- **Credentials.** In header mode, direct Python authentication requires request credentials. Applications that intentionally use a configured account should select environment mode.
- **Workflow results.** Check `workflow_metadata.status` before using inferred skills. When `skill_type_filter` is `unavailable`, the returned skills are unfiltered. Pass comma-separated type IDs to `skill_type` and optionally pin `skills_version` for the lookup. Malformed required data raises an error. Optional failures can produce partial results.
- **Core LMI.** Use both `pagination.next_offset` and `pagination.next_limit` for the next request. If `pagination.requires_sort` is true, restart at offset zero with a stable `sortBy`. See [Core LMI](core-lmi.md) for the 5,000-row window.
- **Docker.** Change a pinned `0.4` image tag to `0.5.0` for this release or `0.5` to follow the new minor series.

## Migrating from 0.2 to 0.3

This refresh corrects several public contracts. Review these changes when upgrading existing clients.

### Python requirement

The minimum Python version is now **3.14**. Python 3.12 and 3.13 are no longer supported. Upgrade the interpreter used by your MCP client or install Python 3.14 with `uv python install 3.14`, then recreate the project environment with `uv sync --python 3.14 --all-groups --frozen`. CI covers 3.14 and 3.15; Docker, documentation, and release builds use 3.14.

### API and client changes

| Before | Now |
| --- | --- |
| Default HTTP transport | Default `stdio`; request `--transport streamable-http` for HTTP |
| Hardcoded Titles `5.47`, Skills fallbacks, Classification `2025.8` | `latest` aliases or discovery of an active classifier release |
| Skills `skill_type` treated as a display name | Type IDs such as `ST1`, `ST2`, and `ST3` |
| Skills category/subcategory filters silently forwarded | Removed from the MCP tool; Python calls reject unsupported filters |
| Search/bulk skill results flatten `type` inconsistently | Skill `type` uses the API’s `{id, name}` structure |
| `find_similar_skills` returns an assumed list | Returns the upstream envelope with `data` and any warning |
| Job Postings free-form `query`, `location`, `occupation_ids`, and `version` | Native `filters`, `fields`, `limit`, and `page` |
| Benchmark `region` string and generic `version` | Region object, LOT `dimension`, and `lot_version`; `metrics` names actual datasets |
| One version passed into unrelated workflow APIs | Separate taxonomy, classifier, and LOT version parameters |
| Import from `src.mcp_lightcast` | Import from `mcp_lightcast` |
| Repository-only settings with duplicate fallbacks | One configuration implementation inside the wheel |
| `LIGHTCAST_RATE_LIMIT` (unused hourly setting) | `LIGHTCAST_REQUESTS_PER_SECOND` (enforced per service, per process) |

The old unregistered speculative Python helpers for salary insights, occupation matrices, clustering, arbitrary pathway planning, and title hierarchy were removed. Their invented endpoints were not supported by the published APIs. Use documented queries and compose analyses from real returned data.

The experimental `unified_skills` helper now delegates to the supported workflow; its old source-selection and hardcoded-mapping arguments are retired. It does not return simulated postings or benchmark data.

Update clients to read `workflow_metadata.status` and preserve upstream `warnings`. A partial result is useful, but it does not mean every requested stage succeeded.

### Core LMI and current MCP clients

Version 0.3.0 adds five Core LMI tools and upgrades to FastMCP 4 / MCP SDK 2. The 2026-07-28 protocol and legacy 2025-11-25 clients are both tested. Python code consuming SDK objects should use snake_case attributes; the generated documentation now uses `mcp.list_tools()`.

HTTP now rejects untrusted Host and Origin headers. Configure exact trusted hosts/origins for a reverse proxy; see [MCP practices](mcp-review.md). Strict argument validation also rejects previously coerced values such as a string supplied for an integer limit.

## Upgrading from 0.4.0 to 0.4.1

Existing CLI configuration, credential providers, and all 37 MCP tool contracts
remain compatible. Python applications can optionally supply a `RequestRuntime`
to `create_server` or select it with `runtime.context()` for direct operations.
Reuse an owner across clients and servers sharing an account's rate budget;
separate explicit owners do not coordinate their rates. See the
[runtime example](architecture.md#runtime-example).
