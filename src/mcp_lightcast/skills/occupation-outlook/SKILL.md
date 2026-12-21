---
name: occupation-outlook
description: Assess the outlook for an occupation with Lightcast projections, automation risk and changing skill demand. Use when someone asks whether a job is growing or shrinking, how exposed it is to automation, which of its skills are gaining or losing demand, or whether a career or program is a good long-term bet. Covers getting the right code for each model, employment growth, the Automation Index, core skills and their projected growth, and keeping model outputs separate from facts.
metadata:
  server: mcp-lightcast
---

# Occupation outlook

An outlook combines separate models. They use different occupation codes and
different scales, so match the codes first and never merge the results into one
score.

## 1. Get the right code for each model

Start with `normalize_title_and_get_skills` or `classify_occupation` to turn a
job title into a LOT specialized occupation ID (8 digits). If two are close,
ask which one the user means.

| Model | Tool | Codes it takes |
| --- | --- | --- |
| Employment growth (US) | `get_projected_occupation_growth` | LOT: `lotocc` or `lotspecocc` |
| Core skills | `get_occupation_ddn_skills` | `soc`, `onet`, `lotocc` or `lotspecocc` |
| Skill growth | `get_projected_skill_growth` | Skill ID, optionally with a LOT specialized occupation |
| Automation (US, UK) | `get_occupation_automation_index` | That nation's SOC codes |

`get_projected_occupation_growth` and `get_occupation_ddn_skills` don't default
to `lotspecocc`, so always set `dimension: "lotspecocc"` with an 8-digit ID.

For the SOC code, choose a mapping with `list_taxonomy_mappings` and call
`map_taxonomy_concepts`. The Automation Index can use an older SOC version than
other models, so check `get_api_metadata` with `api: "automation_index"` and
map to that version. Never shorten a code or guess one.

## 2. Employment growth

Call `get_projected_occupation_growth`, with a two-digit `state` FIPS code if
the user cares about one US state. Report the base employment, the region
returned, and growth for the horizons that matter. Copy `growthPercent` as
returned and say that it's the service's value; don't rescale it.

For the UK or Canada, or for growth by county, metro or industry, this model
doesn't apply. The core-lmi-analysis skill covers US regions.

## 3. Automation risk

Call `get_occupation_automation_index` with the SOC code and `nation`. The
scales differ:

- **US:** 100 is average risk. Above 100 is above average and below 100 is
  below average. A score of 120 isn't a 120% or 20% chance of anything.
- **UK:** the share of working time, from 0% to 100%, spent on tasks at high
  risk of automation.

Never compare a US score with a UK score. A `null` means the code isn't in the
data, often because it comes from another SOC version. It doesn't mean no risk.
The index describes tasks, so don't turn it into a forecast of job losses.

## 4. Changing skills

1. Call `get_occupation_ddn_skills` once. Defining skills are core to the role,
   distinguishing skills set it apart, and necessary skills are the baseline.
2. For the 5 to 10 that matter most, call `get_projected_skill_growth` with the
   skill ID, and `lot_specialized_occupation_id` to look inside this
   occupation. Each skill is one call, so tell the user before checking many.
3. Group the results by the `growthCategory` returned: Lagging, Stable, Growing
   or Rapidly Growing. The projection covers two years.

A `warning` with no number means too little data. Report it as unknown, not as
no growth.

## What to report

- The occupation, with each code and taxonomy version used.
- Growth, automation risk and skill change as separate findings, each with its
  horizon, region and scale.
- Where the findings point in different directions, such as growing employment
  with high automation risk. Say that both can be true.
- What was unknown, unavailable or not covered.

## Rules

- These are model outputs, not promises. Don't tell someone that a job will
  disappear or is safe.
- Never fill a gap with a remembered projection.
- If a call fails, report it with any retry delay from a quota (HTTP 429)
  message, and keep what succeeded.
