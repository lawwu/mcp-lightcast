# MCP compatibility and practices

**Reviewed November 12, 2026.** The current published MCP revision is **2026-07-28**. This branch upgrades FastMCP from 2.14 to **4.1.8** and the Python MCP SDK to **2.3.0** in the lockfile. Framework versions and protocol revisions are separate identifiers.

## Applied in this update

| Practice | Implementation and evidence |
| --- | --- |
| Support current clients while retaining earlier clients | FastMCP 4 serves the 2026-07-28 protocol and legacy initialization-based clients. Tests exercise both current and 2025-11-25 connections. |
| Validate HTTP origins and hosts | The CLI explicitly enables `host_origin_protection=True`; HTTP still binds to `127.0.0.1` by default. Tests reject an external Origin, the null Origin, and an untrusted Host. |
| Give clients usable schemas | Core LMI inputs and outputs use Pydantic models, including query operations, constraints, and pagination. A protocol test validates the returned structured result against its advertised output schema. |
| Fail clearly without leaking upstream details | Sanitized API and authentication errors are MCP tool errors. Tests assert `isError` and actionable HTTP/scope information while excluding raw upstream response bodies. Unexpected errors remain masked. |
| Validate before spending quota | Strict MCP input validation rejects wrong types, invalid limits, unknown query fields, and malformed constraints before network access. |
| Describe tool effects | Every tool declares read-only, non-destructive, idempotent, open-world behavior. API calls still consume quota. |
| Keep catalogs deterministic | Tools are registered in a fixed order; repeated discovery is tested for identical ordering. |
| Report server identity and intended use | Discovery includes the package version, documentation URL, and guidance to inspect metadata, preserve provenance, and treat upstream text as data. |
| Bound responses and preserve meaning | Core LMI pages have explicit limits, release provenance, and column structure. Missing values remain missing. Native offset behavior is handled explicitly. |
| Preserve cancellation and channel discipline | Async requests remain cancellable; stdio reserves stdout for protocol messages and uses stderr for logs. |

## December 2026 audit

**Audited December 20, 2026**, on v0.6.1, with [mcpscore](https://pypi.org/project/mcpscore/) 1.37.0 (stdio and HTTP), [CheckMCP](https://pypi.org/project/audit-mcp/) 0.6.0, [mcp-scorecard](https://www.npmjs.com/package/mcp-scorecard) 0.5.13 and the official [conformance suite](https://github.com/modelcontextprotocol/conformance) 0.2.0 at both protocol revisions. The conformance suite found no protocol defects: its only failures were scenarios that call the suite's own fixture tools and prompts. The quality findings below were fixed.

| Finding | Change |
| --- | --- |
| 104 of 107 tool parameters had no schema description; guidance sat in tool descriptions | Every parameter now carries a description, enforced by `tests/integration/test_catalog_quality.py`. Ranges stay in the schema (`minimum`, `maxItems`), not repeated in prose. |
| `skill_type` was a comma-separated string | `skill_types` is a list of `ST<n>` IDs, validated before any request. |
| `normalize_title_and_extract_skills` was easily confused with `normalize_title_and_get_skills` | Renamed `classify_title_and_extract_skills`, the Classification-only path. |
| Seven per-API metadata tools differed only in the client they called | One `get_api_metadata` tool with an `api` argument; each family keeps its own client and scope. |
| Generated titles such as "Query Core Lmi"; no server title or icon; untitled resources | Explicit LMI and API titles, `serverInfo.title` "MCP Lightcast", the project mark as an icon, resource titles. |
| Output fields undescribed | Core LMI results, workflow results and wrapped list results describe their fields. |
| An invalid `tools/list` cursor returned a page | `list_page_size` makes the framework validate cursors; an invalid one is error -32602. |

Describing every parameter has a cost: the part of the catalog a model reads (names, descriptions and input schemas) grew from about 5.9k to 7.7k tokens, even with six fewer tools. Most of the growth is in `query_core_lmi`, the most error-prone input.

Left to the framework, which owns transport behavior (see below), and to be rechecked on each FastMCP or MCP SDK upgrade:

- A request that is not valid JSON-RPC is answered with -32602 instead of -32600.
- An `MCP-Protocol-Version` header that contradicts the request body is answered with -32600 instead of -32020.
- `server/discover` lists only 2026-07-28, although legacy 2025-11-25 clients are still served through `initialize`.
- The deprecated `logging` capability is still declared, because legacy clients may call `logging/setLevel`.

Not applicable to a local server: HTTPS, security headers, OAuth discovery metadata and `llms.txt`. Keep the deployment boundary below. CheckMCP's "destructive tool" findings were false positives: its pattern matches "kill" inside "skills".

## Transport changes belong in the framework

The 2026-07-28 specification changes discovery, per-request metadata, result types, sessions, and notification delivery. This server uses the current SDK’s implementation instead of maintaining custom JSON-RPC transport logic. Existing tools and resources remain available to legacy clients.

FastMCP’s default client mode probes the server and selects a mutually supported protocol. SDK model attributes now use Python snake_case; tests run with the deprecated camelCase compatibility bridge disabled. Lightcast’s own payload fields, such as `dimensionName`, remain unchanged.

## Deployment boundaries

The default is a local stdio server. HTTP remains a single-account interface using the configured Lightcast credentials. Host/Origin protection is a request check, not authentication or CORS. Before exposing the service to other people, add inbound authentication and an authorization policy for the account and licensed datasets. Never accept a caller’s arbitrary bearer token and forward it to Lightcast.

For a trusted reverse proxy, configure the precise hostname and browser origins instead of disabling protection:

```bash
export FASTMCP_HTTP_ALLOWED_HOSTS='["mcp.example.com"]'
export FASTMCP_HTTP_ALLOWED_ORIGINS='["https://mcp.example.com","https://trusted-client.example.com"]'
```

These are environment variables for the server process. They do not authenticate a client. The environment may be supplied through the CLI’s `--env-file`. Keep the external authentication gateway in place.

No shared result cache is enabled. Core LMI availability and responses are account-specific; any future cache must be partitioned by authorization context and release. Health checks should not inherit a long-lived catalog cache.

## Follow-up choices

- Add OAuth-based inbound authentication when moving from local use to a shared hosted server.
- Add resource templates or reusable prompts when a concrete client workflow needs them. The five Core LMI tools currently provide discovery and queries to clients that only support tools.
- Consider tool search if the catalog grows substantially. The current 49-tool catalog is kept explicit and stable.
- Add long-running task support only if queries outgrow the current bounded request model.

## Sources

- [Current specification changes](https://modelcontextprotocol.io/specification/2026-07-28/changelog).
- [Version compatibility](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning).
- [Tool schemas, errors, and annotations](https://modelcontextprotocol.io/specification/2026-07-28/server/tools).
- [HTTP security requirements](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http).
- [Local server practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/local-server-security).
- [FastMCP 4 overview](https://gofastmcp.com/docs/getting-started/whats-new), [upgrade from 2](https://gofastmcp.com/docs/getting-started/upgrading/from-fastmcp-2), [upgrade from 3](https://gofastmcp.com/docs/getting-started/upgrading/from-fastmcp-3), and [HTTP protections](https://gofastmcp.com/docs/deployment/http#host-and-origin-protection).
