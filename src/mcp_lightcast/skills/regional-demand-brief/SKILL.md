---
name: regional-demand-brief
description: Write a brief on hiring demand for a role, skill or industry in a US city, state or region from Lightcast job postings, optionally with Core LMI employment and earnings for context. Use when someone asks how much demand there is, who is hiring, which skills employers ask for, what postings pay, or how demand changed over a period somewhere in the US. Covers discovering filters and months, posting counts, top employers and skills, salary, period comparisons and clearly separated sources.
metadata:
  server: mcp-lightcast
---

# Regional demand brief

Job postings measure advertised demand in the US. They are not employment
counts. A brief can add Core LMI employment and earnings for context, but keep
the two sources apart.

## 1. Discover what you can filter on

Call `get_postings_metadata` first. Use it to:

- confirm the posting fields, filters, metrics and facets the account can use;
- find the available months, so any period you request is inside them;
- get the exact filter names for place and role, such as `city_name` or a
  state field.

Use Lightcast IDs for the role where you can. Get a title ID from
`normalize_job_title` or `search_job_titles`, or a skill ID from
`search_skills`, rather than free text. Never guess an ID.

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
  specific posting; it needs posting-detail permission.

Use the same filters in every call so the numbers describe the same postings.

## 4. Optional: employment context

For employment, projections or earnings in the same area, follow the
core-lmi-analysis skill. Core LMI area and occupation codes are different from
posting filters, so look them up there and don't reuse posting values.

## 5. Write the brief

- **Scope:** place, role or skill (with IDs), period and posting type.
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
