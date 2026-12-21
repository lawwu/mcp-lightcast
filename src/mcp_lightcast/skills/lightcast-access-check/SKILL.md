---
name: lightcast-access-check
description: Find out which Lightcast APIs, datasets and taxonomy versions the connected account can use, and explain permission, quota and rate-limit errors. Use when a Lightcast tool fails with HTTP 401, 403 or 429, when someone asks what their Lightcast account includes, or before a large multi-step analysis to confirm access and plan quota. Covers cheap metadata probes per API family, reading error messages and the server health resource, and never filling failures with made-up data.
metadata:
  server: mcp-lightcast
---

# Lightcast access check

Lightcast accounts differ. Each API family is licensed separately, and some
operations have small quotas. Check access with cheap metadata calls before
spending quota on data.

## Probe each API family

Probe only the families the task needs. For most of them, call
`get_api_metadata` with one of these `api` values:

| Area | `api` values |
| --- | --- |
| Skills, titles and companies | `skills`, `titles`, `companies` |
| Occupations and careers | `classification`, `similarity`, `pathways`, `benchmark`, `ddn` |
| Job postings | `postings` (US), `postings_uk`, `postings_ca`, `postings_global` |
| Workforce profiles | `profiles` (US), `profiles_ca`, `profiles_global` |
| Pay | `compensation`, `occupational_earnings`, `salary_boosting_skills` |
| Outlook | `projected_skill_growth`, `projected_occupation_growth`, `automation_index` |

Core LMI has its own probe: `list_core_lmi_datasets`. Its catalog shows which
datasets the account includes. For classifier versions, use
`list_classification_releases`.

Access to one family says nothing about another, including the same family for
another country.

The server resource `lightcast://server/info` lists the server version and
supported families. `lightcast://server/health` checks only that the default
credentials can sign in; it doesn't show what each family allows.

Some operations need permission beyond metadata: title and company
normalization, skill extraction, classification and posting details. A
successful metadata call doesn't prove those are allowed. Their first real call
shows it.

## Read errors

- **HTTP 401 or 403** with a hint about scope and subscription: the account
  lacks that API or operation. Say which, and suggest the user check their
  Lightcast contract. Don't retry.
- **HTTP 400:** the request isn't valid for that API, or, for compensation and
  occupational earnings, there is no data for that occupation or area. It isn't
  a permission problem.
- **HTTP 429:** a rate limit or quota is used up. Pass on the retry delay when
  the message gives one ("Retry in N seconds"). If it says the reset time is
  unknown, the account quota may be exhausted. Don't retry in a loop.
- **"Server credential capacity reached; retry later":** the server is busy.
  Wait and retry once.
- **Partial workflow results:** read `workflow_metadata.errors` and report the
  failed step. The completed steps stay valid.

## Plan quota

Classification, normalization, extraction, Core LMI queries and posting searches
use metered quota. Company name normalization is the tightest: the base tier
allows 10 requests a year, so use `search_companies` first. Before a large job,
such as many titles, regions or pages, say roughly how many metered calls it
needs and confirm with the user. Reuse results within the conversation instead
of repeating calls.

## Rules

- Never replace a failed or forbidden call with estimates, typical values or
  remembered figures. Say the data is unavailable and why.
- Never ask the user to paste a Lightcast client secret into the chat. Point
  them to the server's documented credential setup instead.
