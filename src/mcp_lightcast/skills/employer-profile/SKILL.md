---
name: employer-profile
description: Profile one employer, or compare a few, with Lightcast company records, job postings and workforce profiles. Use when someone asks what a company is hiring for, which roles, skills and places it advertises, what it pays in postings, how its hiring changed, what its workforce looks like, or how it compares with a competitor. Covers matching the employer to the exact name or code each API uses, hiring activity, workforce counts and like-for-like comparison.
metadata:
  server: mcp-lightcast
---

# Employer profile

An employer profile combines three sources: the company library (who the
company is), job postings (what it advertises) and workforce profiles (the
people Lightcast has linked to it). Use only the ones the question needs.

## 1. Identify the company

Call `search_companies` with the name and
`fields: ["id", "name", "naics", "website", "isStaffing", "isFortune1000"]`.
If several companies match, show them with website and industry, and ask which
one the user means. Subsidiaries and brands can be separate companies.

Avoid `normalize_company_name` unless search fails: its base tier allows only
10 requests a year.

## 2. Find the employer in postings and profiles

**Never use a company library ID as a filter.** The library returns numeric
IDs such as `20`. The `company` filter in postings and profiles takes a
different code that starts with `NC`. The `company_v2` filter belongs to
another library, so don't put the ID there either.

`company_name` filters need an exact match, including capitals and
punctuation, and the name can differ from the library's. Confirm it first:

1. **US postings:** call `get_posting_statistics` with
   `filters: {"when": "active", "company_name": ["<library name>"]}`. A count
   above zero confirms the name.
2. **If the count is zero,** the name may be wrong or the employer may have no
   open postings. Try a past period in `when`. Then call `get_posting_rankings`
   with `facet: "company_name"`, filtered to a place or role where the employer
   is likely to hire, and look for its exact name. If you still can't find it,
   say so. Zero results for an unconfirmed name isn't evidence that the company
   isn't hiring.
3. **UK, Canada or global postings:** call
   `search_international_posting_taxonomy` with `facet: "company"` and the name
   as `query`. It returns the ID and name that nation's filters accept.
4. **Profiles:** confirm the name again with `get_profile_statistics`. Don't
   assume that a name found in postings also matches there.

To get the code for a confirmed name, rank `facet: "company"` with that
`company_name` filter. If a code comes back, use it in the `company` filter.
Otherwise keep the exact name.

## 3. Hiring activity

Use the same employer filter and period in every call. For an employer outside
the US, use the international posting tools with the right `nation`.

- **Volume and advertised pay:** `get_posting_statistics` with
  `metrics: ["unique_postings", "median_salary", "median_posting_duration"]`.
- **Roles:** `get_posting_rankings` with
  `facet: "lot_specialized_occupation_name"` or `facet: "title_name"`.
- **Skills:** `facet: "skills_name"`.
- **Places:** `facet: "city_name"`, or `facet: "state_name"` in the US.
- **Change:** repeat the count for two periods of equal length, such as the
  same quarter in two years, and change only `when`.

If the employer is a staffing company (`isStaffing`), its postings are mostly
for clients. Say so instead of describing them as its own jobs.

## 4. Workforce (optional)

Call `get_profile_statistics` with the confirmed employer and
`metrics: ["profiles", "median_years_with_most_recent_company"]`, then
`get_profile_rankings` for top skills, occupations or schools. Use
`rank_by: "significance"` to see what sets the workforce apart rather than what
is common everywhere.

- Lightcast collects profiles from several sources. A profile count is **not** a
  headcount, and the reference doesn't say whether the `company` filter covers
  only current employers.
- `employment_history` filters also match people who used to work there. Use
  them only when the user asks about former employees, and say so.
- Set a `last_updated` range so old profiles don't dominate, and report it.
- These tools return counts and rankings only. Don't try to identify people.

## 5. Compare employers

Repeat steps 1 to 4 for each employer with the same nation, period, filters
and metrics. Compare shares, such as each role's percentage of an employer's
postings, because raw counts mostly reflect size. Advertised pay also reflects
the mix of roles, so compare the same occupation when pay is the question.

## What to report

- The company matched: name, industry and website, and the exact name or code
  used in each source.
- Period, nation and filters for each number.
- Hiring, advertised pay and workforce, each labeled with its source.
- Anything not found, unavailable or unconfirmed.

## Rules

- Use names and codes only from tool results.
- Never estimate headcount, turnover, revenue or pay that the tools didn't
  return.
- If a call fails, report it, including any retry delay from a quota
  (HTTP 429) message, and keep what succeeded. An HTTP 401 or 403 means the
  account may not include that API.
