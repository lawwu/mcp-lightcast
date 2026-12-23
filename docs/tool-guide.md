# Choose the right tool

Start with metadata when you need to discover valid fields, models, datasets, or taxonomy versions. [`get_api_metadata`](reference/tools.md#get_api_metadata) covers every API family except Core LMI, which has its own discovery tools; pass `api` as `skills`, `titles`, `postings`, `classification`, `similarity`, `benchmark`, `pathways`, `postings_uk`, `postings_ca`, `postings_global`, `compensation`, `companies`, `profiles`, `projected_skill_growth`, `projected_occupation_growth`, `salary_boosting_skills`, `profiles_ca`, `profiles_global`, `ddn`, `automation_index` or `occupational_earnings`. Only `skills`, `titles`, `classification`, `companies` and `occupational_earnings` (a datarun) take a `version`. Use returned IDs in follow-up calls.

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
| Will demand for this skill grow over the next two years? | [`get_projected_skill_growth`](reference/tools.md#get_projected_skill_growth) |
| How is employment in this occupation projected to grow? | [`get_projected_occupation_growth`](reference/tools.md#get_projected_occupation_growth) |
| Which skills are associated with higher pay in this occupation? | [`get_salary_boosting_skills`](reference/tools.md#get_salary_boosting_skills) |
| Which skills define this occupation, set it apart, or are expected of it? | [`get_occupation_ddn_skills`](reference/tools.md#get_occupation_ddn_skills) |
| Which occupations is this skill core to? | [`get_skill_ddn_occupations`](reference/tools.md#get_skill_ddn_occupations) |
| How exposed is this occupation to automation? | [`get_occupation_automation_index`](reference/tools.md#get_occupation_automation_index) |
| Which occupations are similar? | [`query_similarity`](reference/tools.md#query_similarity) with `soc`, `onet`, or `lotocc` |
| What could be a next career step? | [`get_career_next_steps`](reference/tools.md#get_career_next_steps) |
| What is the skill gap between two occupations? | [`get_career_skill_gap`](reference/tools.md#get_career_skill_gap) |

</div>

The Similarity API returns model scores and can return warnings when evidence is insufficient. [`find_similar_skills`](reference/tools.md#find_similar_skills) and [`query_similarity`](reference/tools.md#query_similarity) leave out matches scoring below `min_score`, 0.5 by default; lower it to see weaker matches. Scores are model outputs, not guarantees of an individual’s career outcome. See [Lightcast’s model documentation](https://docs.lightcast.io/lightcast-api/reference/overview-similarity).

Projected Skill Growth, Projected Occupation Growth, and Salary Boosting Skills are model outputs as well, and each needs its own scope. A skill growth projection covers two years and can be narrowed to one LOT specialized occupation. An occupation growth projection takes a LOT occupation or specialized occupation code and reports one- to ten-year growth, for the service's default region or for one US state by FIPS code. Salary boosting skills take an occupation code as SOC, O*NET, LOT occupation, or LOT specialized occupation, and the code's format is checked before any request. Both services return a warning, not a number or a skill list, when a valid ID has too little data. Defining, Distinguishing & Necessary Skills behaves the same way and can model the US, UK, or Canada at a junior, intermediate, or senior level. The US Automation Index is 100-based: above 100 is above-average automation risk. The UK index is a different measure, the share of working time (0–100%) spent on tasks at high risk, so don’t compare the two. A `null` means the code is not in that dataset.

## Labor-market data

<div class="tool-guide" markdown>

| Your question | Tool |
| --- | --- |
| Which US postings match these filters? | [`search_job_postings`](reference/tools.md#search_job_postings) |
| Which ID or exact name does a US posting filter expect? | [`search_posting_taxonomy`](reference/tools.md#search_posting_taxonomy) |
| How many matching postings exist? | [`get_posting_statistics`](reference/tools.md#get_posting_statistics) |
| What are the top skills or employers? | [`get_posting_rankings`](reference/tools.md#get_posting_rankings) |
| What does an occupation’s salary or demand look like? | [`get_occupation_benchmark`](reference/tools.md#get_occupation_benchmark) |
| Which UK, Canadian, or global postings match these filters? | [`search_international_job_postings`](reference/tools.md#search_international_job_postings) |
| How many postings, or which top skills and employers, outside the US? | [`get_international_posting_statistics`](reference/tools.md#get_international_posting_statistics), [`get_international_posting_rankings`](reference/tools.md#get_international_posting_rankings) |
| Which ID does a UK, Canadian, or global filter expect? | [`search_international_posting_taxonomy`](reference/tools.md#search_international_posting_taxonomy) |
| What does this occupation pay here, and with this much experience? | [`estimate_compensation`](reference/tools.md#estimate_compensation), [`estimate_compensation_by_experience`](reference/tools.md#estimate_compensation_by_experience) |
| How does pay compare across metro areas? | [`compare_compensation_by_msa`](reference/tools.md#compare_compensation_by_msa) |
| Which company is this raw employer name? | [`search_companies`](reference/tools.md#search_companies), [`normalize_company_name`](reference/tools.md#normalize_company_name) |
| How many people in the US, Canada, or worldwide have this profile, and what are their top skills or employers? | [`get_profile_statistics`](reference/tools.md#get_profile_statistics), [`get_profile_rankings`](reference/tools.md#get_profile_rankings) |
| What do jobs in this occupation pay, by percentile, in these US areas? | [`get_occupation_wage_percentiles`](reference/tools.md#get_occupation_wage_percentiles) |
| How many US jobs pay at or below this wage, and in which occupations? | [`estimate_employment_at_wage`](reference/tools.md#estimate_employment_at_wage) |

</div>

Use [`get_api_metadata`](reference/tools.md#get_api_metadata) with `api: "postings"` to discover supported filters and metrics. Name filters such as `company_name` need an exact match, so find the name or ID first with [`search_posting_taxonomy`](reference/tools.md#search_posting_taxonomy). UK, Canada, and Global postings take a `nation` argument and use the same `when` rule; their other filter fields differ by country, so look them up first with `api: "postings_uk"`, `"postings_ca"`, or `"postings_global"`. Each nation needs its own license and scope.

Compensation estimates need Lightcast title IDs or SOC codes. Set at most one region: `state`, `msa`, or `counties`. Without one, the estimate is national. Find MSA and county codes with [`search_compensation_geographies`](reference/tools.md#search_compensation_geographies). When there is too little data, the service returns HTTP 400 rather than a number. A `null` median in an MSA comparison means the area has too little employment to report. It never means zero pay.

Profile tools take a `nation` (`us`, `ca`, or `global`) and return only counts and rankings. They never return a person's profile. Estimated wages are a US-only metric. Occupational Earnings answers US wage questions from a quarterly datarun: [`get_occupation_wage_percentiles`](reference/tools.md#get_occupation_wage_percentiles) and [`estimate_employment_at_wage`](reference/tools.md#estimate_employment_at_wage) take FIPS or ZIP areas and detailed SOC codes, use the newest datarun unless you pass one, and report the datarun and year they used. Company normalization is quota-limited; the base tier allows 10 requests a year. Search the company library first when a name is close enough. See [API coverage](api-coverage.md) for scopes and skipped families. Every posting query requires `filters.when`: either `"active"` or a `{ "start": "2026-10", "end": "2026-10" }` range. Benchmark IDs must be LOT occupations or specialized occupations; SOC codes do not belong in this endpoint.

## Combined workflows

[`normalize_title_and_get_skills`](reference/tools.md#normalize_title_and_get_skills) performs normalization, LOT classification, and Similarity lookup. It deduplicates skills by ID, keeps source occupation IDs, and reports partial failures in `workflow_metadata`. To filter by skill type, pass `skill_types` as a list such as `["ST1", "ST2"]`. This adds a Skills lookup. Skills scoring below `min_skill_score`, 0.5 by default, are left out. Pin its taxonomy separately with `skills_version`. When `skill_type_filter` is `unavailable`, the workflow keeps unfiltered skills and reports a partial result.

[`analyze_job_posting_skills`](reference/tools.md#analyze_job_posting_skills) normalizes a title and extracts explicit mentions from the title and description. Each combined skill keeps its ID and text source.

[`classify_title_and_extract_skills`](reference/tools.md#classify_title_and_extract_skills) uses the Classification API alone for both normalization and extraction, for accounts licensed for classifiers rather than Titles and Skills. It preserves warnings and uses an active classifier release.

See the [complete input schemas](reference/tools.md) for all 56 tools.

## Core LMI

Use [`list_core_lmi_datasets`](reference/tools.md#list_core_lmi_datasets) → [`get_core_lmi_versions`](reference/tools.md#get_core_lmi_versions) → [`get_core_lmi_metadata`](reference/tools.md#get_core_lmi_metadata) → [`get_core_lmi_dimension`](reference/tools.md#get_core_lmi_dimension) → [`query_core_lmi`](reference/tools.md#query_core_lmi) to move from account access to a reproducible data query. [Core LMI examples](core-lmi.md) cover employment, annual earnings, regional industry analysis, and education completions, plus the observed pagination and cost-of-living limitations.

## Analysis skills

For multi-step questions, the server serves [analysis skills](skills.md) that show an assistant which tools to call, in what order, and how to report partial results and quota errors. [`get_analysis_skill`](reference/tools.md#get_analysis_skill) returns the same instructions to clients that support only tools.
