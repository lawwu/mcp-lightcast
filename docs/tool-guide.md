# Choose the right tool

Start with metadata when you need to discover valid fields, models, datasets, or taxonomy versions. [`get_api_metadata`](reference/tools.md#get_api_metadata) covers every API family except Core LMI, which has its own discovery tools; pass `api` as `skills`, `titles`, `postings`, `classification`, `similarity`, `benchmark` or `pathways`. Use returned IDs in follow-up calls.

## Skills and titles

<div class="tool-guide" markdown>

| Your question | Tool |
| --- | --- |
| What is the standardized ID for this skill? | [`search_skills`](reference/tools.md#search_skills) |
| What does this skill record contain? | [`get_skill_details`](reference/tools.md#get_skill_details) |
| Which skills are explicitly mentioned in this text? | [`extract_skills_from_text`](reference/tools.md#extract_skills_from_text) |
| Which skills are related to this one? | [`get_related_skills`](reference/tools.md#get_related_skills) |
| What is the standardized job title? | [`normalize_job_title`](reference/tools.md#normalize_job_title) |
| What titles match this phrase? | [`search_job_titles`](reference/tools.md#search_job_titles) |

</div>

Skills search uses **type IDs**: `ST1` for specialized skills, `ST2` for common skills, and `ST3` for certifications. The current search endpoint does not support category filters.

Extraction finds mentions in text. It does not tell you everything a person with that job title should know. For inferred occupational associations, use the title-to-skills workflow.

## Relationships and careers

<div class="tool-guide" markdown>

| Your question | Tool |
| --- | --- |
| Which LOT occupations fit a title and description? | [`classify_occupation`](reference/tools.md#classify_occupation) |
| How do IDs map between taxonomies? | [`list_taxonomy_mappings`](reference/tools.md#list_taxonomy_mappings), then [`map_taxonomy_concepts`](reference/tools.md#map_taxonomy_concepts) |
| Which skills are associated with this occupation? | [`query_similarity`](reference/tools.md#query_similarity) with `lotspecocc-skill` |
| Which occupations are similar? | [`query_similarity`](reference/tools.md#query_similarity) with `soc`, `onet`, or `lotocc` |
| What could be a next career step? | [`get_career_next_steps`](reference/tools.md#get_career_next_steps) |
| What is the skill gap between two occupations? | [`get_career_skill_gap`](reference/tools.md#get_career_skill_gap) |

</div>

The Similarity API returns model scores and can return warnings when evidence is insufficient. Its scores are model outputs, not guarantees of an individual’s career outcome. See [Lightcast’s model documentation](https://docs.lightcast.io/lightcast-api/reference/overview-similarity).

## Labor-market data

<div class="tool-guide" markdown>

| Your question | Tool |
| --- | --- |
| Which US postings match these filters? | [`search_job_postings`](reference/tools.md#search_job_postings) |
| How many matching postings exist? | [`get_posting_statistics`](reference/tools.md#get_posting_statistics) |
| What are the top skills or employers? | [`get_posting_rankings`](reference/tools.md#get_posting_rankings) |
| What does an occupation’s salary or demand look like? | [`get_occupation_benchmark`](reference/tools.md#get_occupation_benchmark) |

</div>

Use [`get_api_metadata`](reference/tools.md#get_api_metadata) with `api: "postings"` to discover supported filters and metrics. Every posting query requires `filters.when`: either `"active"` or a `{ "start": "2026-10", "end": "2026-10" }` range. Benchmark IDs must be LOT occupations or specialized occupations; SOC codes do not belong in this endpoint.

## Combined workflows

[`normalize_title_and_get_skills`](reference/tools.md#normalize_title_and_get_skills) performs normalization, LOT classification, and Similarity lookup. It deduplicates skills by ID, keeps source occupation IDs, and reports partial failures in `workflow_metadata`. To filter by skill type, pass `skill_types` as a list such as `["ST1", "ST2"]`. This adds a Skills lookup. Pin its taxonomy separately with `skills_version`. When `skill_type_filter` is `unavailable`, the workflow keeps unfiltered skills and reports a partial result.

[`analyze_job_posting_skills`](reference/tools.md#analyze_job_posting_skills) normalizes a title and extracts explicit mentions from the title and description. Each combined skill keeps its ID and text source.

[`classify_title_and_extract_skills`](reference/tools.md#classify_title_and_extract_skills) uses the Classification API alone for both normalization and extraction, for accounts licensed for classifiers rather than Titles and Skills. It preserves warnings and uses an active classifier release.

See the [complete input schemas](reference/tools.md) for all 31 tools.

## Core LMI

Use [`list_core_lmi_datasets`](reference/tools.md#list_core_lmi_datasets) → [`get_core_lmi_versions`](reference/tools.md#get_core_lmi_versions) → [`get_core_lmi_metadata`](reference/tools.md#get_core_lmi_metadata) → [`get_core_lmi_dimension`](reference/tools.md#get_core_lmi_dimension) → [`query_core_lmi`](reference/tools.md#query_core_lmi) to move from account access to a reproducible data query. [Core LMI examples](core-lmi.md) cover employment, annual earnings, regional industry analysis, and education completions, plus the observed pagination and cost-of-living limitations.
