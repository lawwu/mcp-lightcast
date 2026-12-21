---
name: training-program-alignment
description: Check how well a course, curriculum or training program matches what employers ask for, with Lightcast. Use when someone shares a syllabus, course outline or list of learning outcomes and asks whether it teaches the right skills, what to add or update, which jobs it prepares people for, or whether demand supports a new program. Covers extracting the skills taught, choosing target occupations, comparing by skill ID, and checking skill growth, local demand and existing graduates.
metadata:
  server: mcp-lightcast
---

# Training program alignment

Compare the skills a program teaches with the skills its target jobs need, then
check whether those skills and jobs are in demand.

## 1. Skills the program teaches

Follow the skills-from-text skill with the syllabus or outcomes. Send only
course content, without student or instructor details. Extract once: it uses a
limited quota.

Extraction finds only skills the text names, so a short course description
undercounts what is taught. Show the list and let the user correct it before you
compare anything.

## 2. Choose the target occupations

- **The user names a job:** use `classify_occupation` to get its LOT specialized
  occupation ID.
- **The user doesn't know:** for up to 5 of the program's most specific skills,
  call `get_skill_ddn_occupations` with `dimension: "lotspecocc"`. Occupations
  that appear for several skills are candidates. Show them and let the user
  choose. Don't use general skills such as Communication for this.

Keep it to 1 to 3 occupations.

## 3. Compare

Call `get_occupation_ddn_skills` once with all the target IDs and
`dimension: "lotspecocc"`. Set `job_seniority: "1"` for an entry-level program,
and set `nation` if the program is in the UK or Canada. Compare by skill ID, not
by name:

| Occupation skill | Taught | Not taught |
| --- | --- | --- |
| Defining (core to the role) | Strength | Priority gap |
| Necessary (expected baseline) | Covered | Gap, unless students arrive with it |
| Distinguishing (sets the role apart) | Selling point | Optional addition |

For a skill that looks missing, call `get_related_skills` before you call it a
gap. The program may teach a closely related skill under another name. List
those as "possibly covered" for the user to judge.

Skills taught that match none of the three groups aren't necessarily wasted.
They can be foundations, or serve other jobs.

## 4. Check demand (optional)

- **Skill growth:** `get_projected_skill_growth` for the priority gaps and any
  skills the user might drop. It covers two years and is one call per skill.
- **Job growth:** see the occupation-outlook skill.
- **Local demand:** see the regional-demand-brief skill, using the program's
  area.
- **Existing graduates (US):** see the core-lmi-analysis skill for completions
  by program and institution. Compare them with openings cautiously: graduates
  take jobs outside their field and move away.

## What to report

- Target occupations, with IDs, seniority and nation.
- Coverage as counts, such as "6 of 9 defining skills", not as a single score.
- Priority gaps first, each with its group and growth category, then possibly
  covered skills.
- Changes to consider, linked to the evidence. The decision belongs to the
  program's staff.
- The extraction threshold, the taxonomy version, and any warnings or missing
  data.

## Rules

- Use skill and occupation IDs only from tool results.
- The core-skill model uses the last 12 months of job postings. It shows what
  employers advertise, not everything a graduate needs, and says nothing about
  accreditation or licensing rules.
- Don't promise job placement or pay.
- If a call fails, report it with any retry delay from a quota (HTTP 429)
  message, and keep what succeeded.
