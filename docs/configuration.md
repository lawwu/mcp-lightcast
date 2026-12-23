# Configuration

The installed package and repository checkout use the same configuration. Process environment variables take precedence. By default the CLI reads the working directory’s `.env`. With `--env-file`, it reads only the selected file for Lightcast and server settings. Put all required file-based settings there if you previously relied on merging two files. FastMCP also reads the selected file unless the process explicitly sets `FASTMCP_ENV_FILE`.

## Lightcast connection

| Variable | Default | Purpose |
| --- | --- | --- |
| `LIGHTCAST_CREDENTIAL_MODE` | `environment` | Credential source: `environment` or HTTP-only `headers` (available since 0.4.0) |
| `LIGHTCAST_CLIENT_ID` | Required in environment mode | OAuth client ID |
| `LIGHTCAST_CLIENT_SECRET` | Required in environment mode | OAuth client secret |
| `LIGHTCAST_OAUTH_SCOPE` | `emsi_open` | Scope for Skills and Titles; free-tier accounts may need `lightcast_open_free` |
| `LIGHTCAST_OAUTH_URL` | `https://auth.emsicloud.com/connect/token` | Token endpoint |
| `LIGHTCAST_BASE_URL` | `https://api.lightcast.io` | Root for all API families except Classification, Core LMI and Occupational Earnings |
| `LIGHTCAST_CLASSIFICATION_URL` | `https://classification.emsicloud.com` | Classification root |
| `LIGHTCAST_CORE_LMI_URL` | `https://agnitio.emsicloud.com` | Core LMI root |
| `LIGHTCAST_OCCUPATIONAL_EARNINGS_URL` | `https://earnings.emsicloud.com` | Occupational Earnings root |
| `LIGHTCAST_CORE_LMI_REQUESTS_PER_SECOND` | `1` | Separate Core LMI request spacing |
| `LIGHTCAST_API_SCOPES` | `{}` | JSON object overriding scopes by API family |
| `LIGHTCAST_REQUESTS_PER_SECOND` | `5` | Per-service request rate within this process, except Core LMI |
| `LIGHTCAST_TIMEOUT` | `30` | Request timeout in seconds |
| `LIGHTCAST_MAX_RETRIES` | `2` | Retries for failed connections, transient gateway failures and short `Retry-After` responses |

## API scopes

| API | Default scope |
| --- | --- |
| Skills, Titles | `LIGHTCAST_OAUTH_SCOPE` |
| Classification | `classification_api` |
| Similarity | `similarity` |
| Occupation Benchmark | `occupation-benchmark` |
| Career Pathways | `career-pathways` |
| US Job Postings | `postings:us` |
| UK, Canada, Global Job Postings | `postings:uk`, `postings:ca`, `postings:global` |
| Compensation | `emsiauth` |
| Companies | `LIGHTCAST_OAUTH_SCOPE` |
| US, Canada, Global Profiles | `profiles:us`, `profiles:ca`, `profiles:global` |
| Projected Skill Growth | `projected-skill-growth` |
| Salary Boosting Skills | `salary-boosting-skills` |
| Projected Occupation Growth | `projected-occupation-growth` |
| Defining, Distinguishing & Necessary Skills | `ddn` |
| Occupation Automation Index | `automation-index` |
| Occupational Earnings | `occearn` |
| Core LMI | `agnitio` |

For an account assigned `lightcast_open` for Classification:

```dotenv
LIGHTCAST_API_SCOPES={"classification":"lightcast_open"}
```

Override keys for the newer families are `postings_uk`, `postings_ca`, `postings_global`, `compensation`, `companies`, `profiles_us`, `projected_skill_growth`, `salary_boosting_skills`, `projected_occupation_growth`, `profiles_ca`, `profiles_global`, `ddn`, `automation_index`, and `occupational_earnings`. The [API coverage](api-coverage.md) page explains the Canada postings scope, where Lightcast's documents disagree.

Tokens are cached separately for each credential pair, OAuth endpoint, and requested scope. A successful token request does not establish entitlement to every endpoint. Normalization, extraction, postings, and premium datasets may have additional permissions or quotas. See [Lightcast authentication](https://docs.lightcast.io/lightcast-api/docs/authentication-guide).

See [credential providers](credentials.md) for optional HTTP headers and custom providers backed by an authorized secret store. Header mode never falls back to environment credentials. Local stdio installations keep the default environment mode.

## Server options

`MCP_SERVER_NAME` defaults to `lightcast-mcp-server`. `MASK_ERROR_DETAILS=true` hides unexpected tool exception details; sanitized API and authentication errors remain actionable. `MCP_SKILL_TOOL=false` removes the `get_analysis_skill` tool, if your clients already load [analysis skills](skills.md) another way. The CLI supports `--log-level`, `--quiet`, `--host`, `--port`, `--transport`, and `--validate-config`.

## Versions that mean different things

| Parameter | Meaning |
| --- | --- |
| Skills `version` | Skills taxonomy version, or `latest` |
| Titles `version` | Titles taxonomy version, or `latest` |
| Classification `version` | Classifier release; `latest` is resolved through `/classifications` |
| `lot_version` | LOT major version supported by the model, currently `6` or `7` |
| Core LMI `version` | Dataset release; `latest` discovers the newest numeric release, independently of metric year |
| JPA data | Discover available months and taxonomy versions through metadata |

Combined workflows expose separate version parameters. Do not pass a Skills taxonomy version into a title or classifier request. For reproducible research, record metadata and pin compatible versions; classifier releases can expire.

## Rate limits and errors

The client spaces requests across short-lived clients for each service. Limits are process-local; multiple server processes still share your account quota.

A `401` refreshes only the token for the affected scope and retries once. `403` fails immediately. `502`, `503`, `504` and connections that could not be opened use bounded backoff. Token requests are retried only when the connection could not be opened. Read timeouts and connections dropped mid-request are not retried, because Lightcast may already have counted the request against your quota. `429` is retried only when `Retry-After` is present and at most five seconds. For longer waits, the MCP error includes the service and validated retry delay. If timing is unavailable, check your account quota. Python callers can also inspect the reset headers in `RateLimitError.response_data`.

The HTTP CLI enables Host/Origin protection. Trusted reverse-proxy hosts and browser origins can be supplied through `FASTMCP_HTTP_ALLOWED_HOSTS` and `FASTMCP_HTTP_ALLOWED_ORIGINS` as JSON arrays. See [MCP practices](mcp-review.md) before exposing the server to other users.
