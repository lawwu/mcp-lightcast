---
name: skills-from-text
description: Pull standardized Lightcast skills out of free text such as a résumé, job description, course outline or project summary, then describe, group and optionally map them to other taxonomies. Use when someone asks which skills a text mentions, wants a skills list for a résumé or posting, or needs skill IDs mapped to another taxonomy. Covers choosing a confidence threshold, extraction, looking up skill details in bulk, grouping by type and taxonomy mapping.
metadata:
  server: mcp-lightcast
---

# Skills from text

Extraction finds skills that a text mentions. It doesn't infer skills the text
leaves out. For the skills typical of a job title, use the role-profile skill.

## 1. Prepare the text

Send only the part of the text that describes work, such as experience,
responsibilities and requirements. Leave out names, contact details and other
personal information: the text goes to Lightcast, and those details don't
improve extraction. Tell the user what you removed.

## 2. Extract

- **A job posting with a title:** call `analyze_job_posting_skills` with
  `job_title` and `job_description`. It normalizes the title and returns
  mentioned skills, each marked as found in the title, the description or both.
- **Any other text:** call `extract_skills_from_text`.

Start with `confidence_threshold: 0.5`. Raise it to 0.6 to 0.7 when the user
wants a short, precise list, and lower it only if they want broader recall and
accept more false matches. Say which threshold you used. Both calls need
extraction permission and use a limited quota, so extract once and reuse the
result.

## 3. Describe and group

Call `bulk_retrieve_skills` once with all the extracted skill IDs to get names,
types and descriptions. Use the same `version` as the extraction. Group the
skills by type: `ST1` specialized, `ST2` common and `ST3` certifications. Keep
each skill's confidence and, for a posting, where it was found, so the user can
check it.

## 4. Map to another taxonomy (optional)

Call `list_taxonomy_mappings` first and choose a mapping whose source taxonomy
and version match these skill IDs. Then call `map_taxonomy_concepts` with that
mapping name and the IDs. Report IDs that didn't map as unmapped. Don't search
for a replacement by name.

## 5. Report

- The skills by type, with ID, name and confidence.
- The threshold and taxonomy version used.
- Any unmapped IDs, low-confidence matches the user should check, and anything
  that failed.

## Rules

- Use only skill IDs the tools return.
- If extraction fails with HTTP 401 or 403, the account may not include
  extraction. Say so rather than guessing skills from the text yourself.
- If a quota error (HTTP 429) gives a retry delay, pass it on.
