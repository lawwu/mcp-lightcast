---
name: talent-supply-demand
description: Compare hiring demand with available talent for a role or skill in a place, using Lightcast job postings and workforce profiles. Use when someone asks how hard a role is to hire for, where to open an office or recruit, which places have the most people with a skill, who they compete with for talent, or which skills are scarce. Covers matching filters across both sources, demand and supply counts, comparing places by ratio, competitors, and the limits of profile data.
metadata:
  server: mcp-lightcast
---

# Talent supply and demand

Postings show what employers ask for. Profiles show people Lightcast has data
on. Neither is a full count, so this comparison is useful for ranking places or
roles against each other, not for stating how many candidates exist.

## 1. Match the filters

Supply and demand are comparable only if both sides use the same role and
place.

1. Call `get_api_metadata` with `api: "postings"` and `api: "profiles"`. For
   Canada use `postings_ca` and `profiles_ca`; for other countries use
   `postings_global` and `profiles_global`. There is no UK-only profiles
   dataset, so use global for both sides there.
2. Choose filter fields that appear in **both** lists. For the role, prefer
   `lot_specialized_occupation` with an ID from `classify_occupation`; for a
   skill, `skills` with an ID from `search_skills`. For the place, use the same
   field on both sides, such as `msa` or `state` in the US.
3. If the two sides can't use the same field, say how they differ.

## 2. Demand

Call `get_posting_statistics`, or `get_international_posting_statistics` with a
`nation`, using the shared filters, a stated period in `when`, and
`metrics: ["unique_postings", "unique_companies", "median_posting_duration"]`.

A long posting duration can suggest that jobs are hard to fill. It covers closed
postings only, and employers can also leave postings up, so treat it as a hint.

## 3. Supply

Call `get_profile_statistics` with the shared filters, `nation`, and a
`last_updated` range that excludes old profiles. Use the same range everywhere.

Then call `get_profile_rankings` with:

- `facet: "company_name"` for employers where these people work;
- `facet: "skills_name"` and `rank_by: "significance"` for skills that set them
  apart;
- `facet: "schools_name"` for where they studied.

## 4. Compare

- **Places:** repeat both counts per place, then divide profiles by unique
  postings. A higher ratio means more talent per opening *relative to the other
  places*. Show both counts beside the ratio.
- **Small numbers:** don't rank places where either count is very small. Say so
  instead.
- **Competitors:** `get_posting_rankings` with `facet: "company_name"` shows who
  is advertising for the same role. Use the employer-profile skill to look at
  one of them.
- **Skill gaps:** compare the top skills in postings with the top skills in
  profiles. Skills common in postings but rare in profiles may be scarce, or
  people may just not list them.
- **Pay:** use the pay-analysis skill if the user asks whether pay explains the
  difference.

## What to report

- Role, place, period and `last_updated` range, with the exact filters.
- Both counts and the ratio per place, and that the ratio is only relative.
- Competitors and scarce skills.
- Limits: profiles don't cover every worker, coverage can differ by occupation
  and place, and a profile isn't a person looking for work.

## Rules

- Never call a profile count the size of the workforce. For employment, use the
  core-lmi-analysis skill and label it separately.
- Don't filter or rank by gender or graduation year to choose where or whom to
  recruit. Both can stand in for protected characteristics. If the user is doing
  a legitimate workforce study, state the limits of inferred data.
- These tools return counts only. Don't try to identify people.
- If a call fails, report it with any retry delay from a quota (HTTP 429)
  message. Never estimate the missing side.
