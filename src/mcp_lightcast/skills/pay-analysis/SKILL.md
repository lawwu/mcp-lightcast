---
name: pay-analysis
description: Answer pay questions for a job with Lightcast and pick the right source. Use when someone asks what a job pays in a place, how pay changes with experience, how metro areas compare, where a wage or offer falls in the distribution, how many jobs pay below a given wage, or which skills go with higher pay. Covers choosing between modeled compensation, occupational earnings, benchmark and advertised salaries, finding valid codes, and reporting them without mixing measures.
metadata:
  server: mcp-lightcast
---

# Pay analysis

Lightcast has several pay sources, and they measure different things. Choose
one main source for the question, and add a second only as a labeled
cross-check.

## 1. Choose the source

| Question | Tool | What it measures |
| --- | --- | --- |
| Pay for a role in one US place, optionally with experience or skills | `estimate_compensation` | Modeled from advertised pay and occupational earnings |
| Pay at several experience levels | `estimate_compensation_by_experience` | The same model |
| Pay across US metro areas | `compare_compensation_by_msa` | Median pay and employment by metro |
| The spread of what workers earn in US states, counties or ZIP codes | `get_occupation_wage_percentiles` | Earnings of jobs, by percentile |
| How many jobs pay at or below a wage | `estimate_employment_at_wage` | Count of jobs |
| What employers advertise now | `get_posting_statistics` | Only postings that state pay |
| Pay for a Lightcast (LOT) occupation beside demand | `get_occupation_benchmark` | The benchmark salary dataset |
| Earnings with employment, projections or custom regions | `query_core_lmi` | See the core-lmi-analysis skill |

## 2. Get the codes

- **Occupation.** Compensation takes Lightcast title IDs from
  `normalize_job_title`, or SOC codes. Occupational earnings takes detailed SOC
  codes only. Call `get_api_metadata` with `api: "compensation"` for the SOC
  version it expects. If you only have a LOT ID, find a mapping with
  `list_taxonomy_mappings` and use `map_taxonomy_concepts`. Never guess a SOC
  code from a job title.
- **Place.** Use `search_compensation_geographies` for metro and county codes.
  Set at most one of `state`, `msa` or `counties`; none means national.
  Occupational earnings takes state or county FIPS codes, or ZIP codes with
  `geotype: "zip"`. It combines all the areas in one call, so call once per
  area to compare them.

## 3. Get the numbers

- `estimate_compensation` can't take `experience_years` and `percentiles`
  together. It returns the 10th, 25th, 50th, 75th and 90th percentiles by
  default.
- An HTTP 400 from a compensation estimate can mean there is too little data.
  Widen the place or drop a filter, and say what you changed.
- A `null` metro median means there is too little employment. It doesn't mean
  zero pay.
- For occupational earnings, keep the default `classes` unless the user knows
  the code they need. The codes aren't published in Lightcast's reference, so
  tell the user which ones you used. The response states its datarun and year.
- In `estimate_employment_at_wage`, wages are hourly unless you set
  `wage_per: "annual"`.

## 4. Skills that go with higher pay (optional)

Call `get_salary_boosting_skills` with the occupation code and its matching
`dimension`. It lists skills associated with higher salaries, without dollar
amounts. Don't attach a premium to a skill or say that learning it will raise
someone's pay. An empty list with a warning means too little data.

## What to report

- The occupation and place, with codes.
- The source, what it measures, and its datarun, release or period.
- A range such as the 25th to 75th percentile, not only the median.
- Hourly or annual. Don't convert between them unless the user asks, and then
  state the hours you assumed.
- When two sources differ, show both and explain the difference in what they
  measure. Never average them.

## Rules

- Never fill in a missing figure with an estimate or remembered value.
- A percentile describes a market, not what a person should be paid. Don't
  present it as pay advice for a named person.
- If a call fails, report it with any retry delay from a quota (HTTP 429)
  message, and offer another source from the table.
