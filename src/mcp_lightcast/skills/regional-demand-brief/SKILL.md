---
name: regional-demand-brief
description: Write a brief on hiring demand for a role, skill or industry in a city, state, region or country from Lightcast job postings in the US, UK, Canada or worldwide. Use when someone asks how much demand there is, who is hiring, which skills employers ask for, what postings pay, or how demand changed over a period. Covers choosing the postings service, discovering filters and months, posting counts, top employers and skills, advertised salary, period comparisons and optional US employment context.
metadata:
  server: mcp-lightcast
---

# Regional demand brief

Job postings measure advertised demand. They are not employment counts. A US
brief can add Core LMI employment and earnings for context, but keep the two
sources apart.

## 1. Choose the service and discover its filters

| Place | Metadata | Tools |
| --- | --- | --- |
| US | `api: "postings"` | `get_posting_statistics`, `get_posting_rankings`, `search_job_postings` |
| UK | `api: "postings_uk"` | The international tools below with `nation: "uk"` |
| Canada | `api: "postings_ca"` | The same, with `nation: "ca"` |
| Other countries, or several at once | `api: "postings_global"` | The same, with `nation: "global"` |

The international tools are `get_international_posting_statistics`,
`get_international_posting_rankings` and `search_international_job_postings`.
They work like the US ones, and each nation needs its own license. The steps
below name the US tools; swap in the matching one.

Call `get_api_metadata` with that `api` value first. Use it to:

- confirm the posting fields, filters, metrics and facets the account can use;
- find the available months, so any period you request is inside them;
- get the exact filter names for place and role. They differ by nation:
  `city_name` or `state_name` in the US, `ttwa_name` in the UK, `province_name`
  in Canada and `laa_country_name` worldwide.

Use Lightcast IDs for the role where you can. Get a title ID from
`normalize_job_title` or `search_job_titles`, or a skill ID from
`search_skills`, rather than free text. Get US place and company values from
`search_posting_taxonomy`, because names must match exactly. Outside the US, get
place, title and company values from `search_international_posting_taxonomy`,
because the IDs can differ by nation. Never guess an ID.

## 2. Choose the period

Every postings call needs `filters.when`:

- `"active"` for postings open now;
- `{"start": "YYYY-MM", "end": "YYYY-MM", "type": "posted"}` for postings
  published in a period. `type` can also be `active` or `expired`.

For a trend, run the same filters for two periods of equal length, such as
this quarter and the same quarter last year, and change only `when`. Say
exactly which months each number covers.

## 3. Gather the numbers

- **Volume and pay:** `get_posting_statistics` with
  `metrics: ["unique_postings", "median_salary"]`, plus other metrics the
  metadata lists if the user asks.
- **Who is hiring:** `get_posting_rankings` with `facet: "company_name"`.
- **What employers ask for:** `get_posting_rankings` with
  `facet: "skills_name"`.
- **Examples:** `search_job_postings` with a small `limit` and only the
  `fields` you need. Use `get_job_posting_details` only when the user wants a
  specific posting (`get_international_job_posting` outside the US); it needs
  posting-detail permission.

Use the same filters in every call so the numbers describe the same postings.

To compare countries, use the global service for all of them so that the
definitions match, and don't compare salaries in different currencies.

## 4. Optional: US employment context

For employment, projections or earnings in the same area, follow the
core-lmi-analysis skill. Core LMI area and occupation codes are different from
posting filters, so look them up there and don't reuse posting values.

## 5. Write the brief

- **Scope:** service, place, role or skill (with IDs), period and posting type.
- **Demand:** unique postings, and the change between periods if you compared
  them.
- **Employers and skills:** the top 5 to 10 of each, with counts.
- **Pay:** posting median salary, labeled as advertised pay, kept separate
  from any Core LMI earnings.
- **Context:** Core LMI numbers, if included, with dataset, release and measure
  year.
- **Limits:** months not yet available, filters the account can't use, failed
  calls and anything suppressed or missing.

## Rules

- Never fill in missing months, counts or salaries. Leave them out and say so.
- If a call fails, report it, including any retry delay from a quota (HTTP 429)
  message, and keep what succeeded.
- Postings can be duplicated or reposted. Use unique posting counts, and avoid
  claims more precise than the data supports.
