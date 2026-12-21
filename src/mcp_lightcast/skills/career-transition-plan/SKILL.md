---
name: career-transition-plan
description: Plan a move from one occupation to another with Lightcast Career Pathways, Similarity and benchmarks. Use when someone asks how to move from their current role into a target role, which roles they could move into next, which skills they are missing, or how pay and demand compare between two roles. Covers matching both roles to occupations in the same taxonomy, next-step suggestions, the skill gap, optionally discounting skills the person already has, and comparing pay and demand.
metadata:
  server: mcp-lightcast
---

# Career transition plan

The plan compares a current role with a target role. If there's no target yet,
it first suggests possible next steps. Pathway and similarity scores are model
outputs, not predictions of what will happen to an individual, so present them
as guidance.

## 1. Match both roles to occupations

Career Pathways compares occupations, not job titles. For each role, call
`normalize_title_and_get_skills` with `max_occupations: 3` (see the
role-profile skill for reading `workflow_metadata.status`). Take the LOT
specialized occupation ID that fits best. If two candidates are close, ask the
user which one they mean.

Both IDs must come from the same taxonomy (`lotspecocc`, `lotocc`, `soc` or
`onet`) and the same LOT version. Call `get_api_metadata` with `api: "pathways"`
once to confirm the dimensions, nations, categories and versions the account
supports. Never mix a SOC code with a LOT ID.

## 2. No target yet: suggest next steps

Call `get_career_next_steps` with the current occupation ID and the matching
`dimension`. Use `categories` only with values from the pathways metadata.
Show the top 5 to 10 options with their scores, and ask which ones to explore
before going further.

## 3. The skill gap

Call `get_career_skill_gap` with `source_id`, `destination_id` and the shared
`dimension`. Keep the order returned and any scores or importance values it
gives; don't re-rank by your own judgment without saying so.

If the user shares a résumé or a list of skills they have, run
`extract_skills_from_text` on it (made-up or user-supplied text only; it uses
the limited extraction quota). Remove those skill IDs from the gap and say you
did. Compare by ID, not by name.

To show which existing skills lead toward a gap skill, call
`find_similar_skills` for that gap skill. It needs the separate Similarity
subscription; if it fails with HTTP 401 or 403, use `get_related_skills`
instead, and say the results are related skills rather than scored matches.

## 4. Pay and demand

Call `get_occupation_benchmark` for both occupations with the same `dimension`,
`metrics: ["salary", "demand"]` and region. Check `get_api_metadata` with
`api: "benchmark"` for valid dataset names and regions. Read `warnings`: a
dataset can be unavailable even when the call succeeds. Compare like with like,
for example median with median, in the same region.

For pay by place or experience, use the pay-analysis skill.

## 5. Is the target worth it? (optional)

- **Outlook:** `get_projected_occupation_growth` for both occupations with the
  same `dimension` (`lotocc` or `lotspecocc`) and `state`. For automation risk
  and changing skills, use the occupation-outlook skill.
- **Which gaps to close first:** `get_salary_boosting_skills` for the target
  occupation. Gap skills that appear in this list, matched by ID, are associated
  with higher pay there. It returns no amounts, so don't promise a raise.

## 6. Write the plan

- **Starting point and goal:** each occupation name and ID, with the taxonomy
  and version.
- **Skills to build:** grouped as first steps (largest gap that the person's
  related skills support), then next, then later. Keep the tool's scores beside
  each skill.
- **Pay, demand and outlook:** source, region and horizon, plus any warnings.
- **Caveats:** scores are model outputs, and anything partial or unavailable
  is named.

## Rules

- Use IDs only from tool results.
- If a step fails, keep the steps that succeeded, name the failure and any
  retry delay from a quota (HTTP 429) message, and never fill gaps with
  invented skills or numbers.
