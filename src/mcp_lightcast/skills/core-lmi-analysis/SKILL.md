---
name: core-lmi-analysis
description: Answer employment, earnings, industry, regional and education-completion questions with Lightcast Core LMI (Agnitio). Use when someone asks for official labor-market measures such as jobs, projections, median earnings, location quotients, shift share or completions by area, occupation, industry or institution. Covers dataset discovery, pinning a release, finding exact dimension codes, building the query and paging results without duplicates. Not for job-posting demand; use regional-demand-brief for that.
metadata:
  server: mcp-lightcast
---

# Core LMI analysis

Core LMI answers questions about measured and projected labor markets: jobs,
earnings, establishments, location quotients, shift share and education
completions. Job postings measure advertised demand, which is a different
question. If the user wants both, say which numbers come from which source.

## Workflow

Run these steps in order. Each step's output supplies the next step's input, so
never guess a dataset name, release, metric name or dimension code.

1. **Find the dataset.** Call `list_core_lmi_datasets` with a short `query`,
   such as `occupation`, `industry` or `completers`. Set
   `include_definitions: true` when the name alone is ambiguous. Follow
   `pagination.next_offset` until you find the right dataset. The catalog
   reflects the user's contract, so a missing dataset means no access, not an
   error to work around.
2. **Pin a release.** Call `get_core_lmi_versions`. Use `latest_numeric` unless
   the user names a release. Never pick `base` or `example` unless the user asks
   for them. Use the same release for every later call.
3. **Inspect the release.** Call `get_core_lmi_metadata` with the dataset and
   pinned release. Narrow metrics with `metric_query` (for example `Jobs.` or
   `Earnings.`) and follow `metrics_pagination.next_offset`. Read `attributes`
   for the measure year: a release such as `2026.4` can report
   `currentYear: 2025`, and `Jobs.2030` is a projection.
4. **Find exact codes.** Call `get_core_lmi_dimension` once per dimension you
   constrain (Area, Occupation, Industry, ClassOfWorker, Program and so on). Use
   either `search` or the hierarchy filters (`level`, `aggregation_path`) in a
   call, not both. Copy the returned `child` codes exactly, including leading
   zeros. Core LMI codes are not Titles, LOT or Skills IDs.
5. **Query.** Call `query_core_lmi` with the pinned `version`. Use at most 20
   metrics and keep `limit` at 500 or fewer. Each key under a constraint's `map`
   becomes an output label, and its array lists the codes combined under that
   label. Use separate labels to keep areas separate, or one label to add them
   together.

## Query patterns

- **Compare places.** Put one label per place in the Area `map` and the same
  occupation or industry and worker classes in the other constraints.
- **Custom region.** Put several area codes under one label, for example
  `{"King + Kitsap": ["53033", "53035"]}`.
- **Concentration.** Use a metric with
  `"operation": {"name": "LocationQuotient", "geoparent": "0", "along": "<dimension>"}`.
- **Change over time.** Use
  `"operation": {"name": "ShiftShare", "geoparent": "0", "along": "<dimension>", "base": "<earlier metric>"}`.
  It returns several component columns; report each by its returned label.
- **Worker scope.** If you constrain `ClassOfWorker`, say which classes the
  numbers include, for example employees only, excluding the self-employed.

## Reading results

- `data` is column-oriented: each column has `name`, `type` and `rows`, and
  values at the same index form one record. Rebuild records before you compare
  rows.
- Keep a missing or suppressed value missing. Never report it as zero or
  estimate it.
- Read units from metadata. Annual earnings, hourly earnings, total industry
  earnings, job counts and advertised salaries are different measures.

## Paging

- Keep the dataset, release, constraints and `sortBy` identical between pages,
  and sort by enough dimensions to make the order stable.
- For the next page, send `pagination.next_offset` as `query.offset` and
  `pagination.next_limit` as `query.limit`.
- If `pagination.requires_sort` is true, restart at offset zero with a stable
  `sortBy`.
- If `has_more` is true but `next_offset` is null, the server's 5,000-row window
  is used up. Narrow the query instead of continuing.
- `pagination.total` is null on purpose. Don't present `totalRows` as the number
  of matching rows.

## Known limitation

`emsi.us.costoflivingindex` can be discovered, but its documented query forms
returned HTTP 400 in this server's review. Don't invent undocumented fields
such as `mapChildren`. If a cost-of-living query fails, say so and suggest the
user confirm the query contract with Lightcast.

## Quota and failures

`query_core_lmi` consumes quota, and later pages re-fetch earlier rows. Plan the
smallest query that answers the question. If a call fails, report the error,
including any retry delay in a quota (HTTP 429) message. Never replace failed
data with estimates.

## What to report

Name the dataset, the release, the measure year or years, the worker classes
included, the code for each area and occupation or industry, and which values
were missing or suppressed.
