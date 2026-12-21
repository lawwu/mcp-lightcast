---
name: role-profile
description: Build a profile of a job role from a raw job title, and optionally a job description, with Lightcast. Use when someone asks what a role is, which occupation it maps to, what skills it needs, what it pays or how much demand there is, or wants to compare the skills a posting asks for with the role's typical skills. Covers title normalization, LOT occupation classification, inferred and explicitly mentioned skills, benchmarks and current posting counts, with partial results reported honestly.
metadata:
  server: mcp-lightcast
---

# Role profile

A role profile answers four questions about a job title: what the standard
title is, which occupation it belongs to, which skills go with it, and what the
market looks like. Answer the ones the user asked about. Each extra step uses
quota.

## 1. Title, occupation and typical skills

Call `normalize_title_and_get_skills` with the raw title. It normalizes the
title, classifies it to LOT specialized occupations and looks up the skills
associated with each, in one call.

- Use `max_occupations` of 3 and `max_skills_per_occupation` of 10 to 15 unless
  the user wants more.
- To keep only some skill types, pass a list such as `skill_types: ["ST1"]`
  (`ST1` specialized, `ST2` common, `ST3` certifications). Then use the list as
  filtered only if `workflow_metadata.skill_type_filter` is `applied`. If it is
  `unavailable`, the skills are unfiltered: say so.

Check `workflow_metadata.status` before using anything:

| Status | Meaning | What to do |
| --- | --- | --- |
| `complete` | Every step succeeded. | Use the results. |
| `partial` | Some steps failed; `steps_completed` and `errors` say which. | Use what completed, name what failed, and treat an empty skill list as unknown, not as "no skills". |
| `no_match` | The title couldn't be normalized. | Ask for a more standard title, or try `search_job_titles`. |
| `no_occupation_match` | The title normalized, but no occupation met the confidence threshold. | Report the normalized title, then offer a lower `confidence_threshold` or a description for `classify_occupation`. |

When the top occupations have similar confidence, show them and ask which one
the user means instead of choosing silently. If the user gave a description,
call `classify_occupation` with the title and description to tell close matches
apart. It uses the limited classifier quota.

## 2. Skills the posting actually asks for (optional)

When the user supplies a job description, call `analyze_job_posting_skills`
with the title and description. It returns only skills explicitly mentioned in
the text, each with its source. Compare them with step 1:

- **In both:** core skills for the role.
- **Typical but not mentioned:** possibly assumed, or missing from the posting.
- **Mentioned but not typical:** specific to this employer or team.

Extraction finds mentions. It doesn't infer what the role needs, so don't
describe mentioned skills as the role's full requirements.

## 3. What defines the role (optional)

Step 1 ranks skills by similarity. To see which skills matter most and why, call
`get_occupation_ddn_skills` with the occupation ID and
`dimension: "lotspecocc"`. Defining skills are core to the role, distinguishing
skills set it apart from similar roles, and necessary skills are the expected
baseline. Set `job_seniority` to `1`, `2` or `3` for a junior, intermediate or
senior role. This model needs its own license; without it, use step 1 alone.

## 4. Pay and demand (optional)

- **Benchmark.** Call `get_api_metadata` with `api: "benchmark"` once to see
  which datasets the account has. Then call `get_occupation_benchmark` with an
  occupation ID from step 1, `dimension: "lotspecocc"` for a specialized
  occupation (`lotocc` for a LOT occupation), the datasets you need such as
  `metrics: ["salary", "demand"]`, and `region: {"nation": "us"}` unless the
  user names a region the metadata lists. Read the top-level `warnings`: a
  dataset can be unavailable even when the call succeeds. Never pass a SOC code
  here.
- **Current postings.** Call `get_posting_statistics` with
  `filters: {"when": "active", "title": ["<normalized title ID>"]}`, plus any
  location filter, and `metrics: ["unique_postings", "median_salary"]`. For
  anything beyond a quick count, use the regional-demand-brief skill.
- **Pay in detail.** For pay by place, experience or percentile, use the
  pay-analysis skill.

## Rules

- Use IDs only from tool results. Never construct or guess Lightcast IDs.
- Keep each source's numbers separate. Benchmark salary, posting salary and
  Core LMI earnings measure different things.
- If a call fails for permissions (HTTP 401 or 403), the account may not include
  that API. Report it and continue with the other steps.
- Report the normalized title and confidence, the occupation IDs and names, the
  taxonomy versions returned, and anything partial or unavailable.
