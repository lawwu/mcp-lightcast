# Analysis skills

The server ships eleven skills: step-by-step instructions that show an assistant how to combine the tools for common labor-market questions. A skill sets the call order and the IDs to carry between calls. It also says how to read partial results, warnings and quota errors.

Skills are served through the MCP skills extension (`io.modelcontextprotocol/skills`). Each one is a read-only resource at `skill://<name>/SKILL.md`, with a manifest at `skill://<name>/_manifest`. Clients that support the extension discover them automatically. Any MCP client can also list and read them as ordinary resources. For clients that support only tools, the `get_analysis_skill` tool returns the same text; set `MCP_SKILL_TOOL=false` to remove it. Reading a skill needs no Lightcast credentials and makes no Lightcast request.

| Skill | Use it for | Main tools |
| --- | --- | --- |
| `role-profile` | What a job title maps to, its typical, defining and posted skills, pay and demand | `normalize_title_and_get_skills`, `classify_occupation`, `get_occupation_ddn_skills`, `analyze_job_posting_skills`, `get_occupation_benchmark` |
| `employer-profile` | What a company is hiring for, what it advertises, its workforce, and how it compares with a competitor | `search_companies`, `search_posting_taxonomy`, `get_posting_statistics`, `get_posting_rankings`, `get_profile_statistics`, `get_profile_rankings` |
| `regional-demand-brief` | Posting volume, top employers and skills, advertised pay and change over time in the US, UK, Canada or worldwide | `search_posting_taxonomy`, `get_posting_statistics`, `get_posting_rankings` and their international versions |
| `talent-supply-demand` | How hard a role is to hire for, which places have more talent per opening, and who competes for it | `get_posting_statistics`, `get_profile_statistics`, `get_profile_rankings` |
| `pay-analysis` | What a job pays by place, experience or percentile, and which skills go with higher pay | `estimate_compensation`, `compare_compensation_by_msa`, `get_occupation_wage_percentiles`, `get_salary_boosting_skills` |
| `occupation-outlook` | Projected employment growth, automation risk and changing skills | `get_projected_occupation_growth`, `get_occupation_automation_index`, `get_projected_skill_growth` |
| `career-transition-plan` | Next steps, the skill gap between two occupations, and how their pay and outlook compare | `get_career_next_steps`, `get_career_skill_gap`, `find_similar_skills`, `get_occupation_benchmark` |
| `training-program-alignment` | Whether a course teaches the skills its target jobs need, and what to add | `extract_skills_from_text`, `get_skill_ddn_occupations`, `get_occupation_ddn_skills`, `get_projected_skill_growth` |
| `skills-from-text` | Standardized skills mentioned in a résumé, posting or course text, optionally mapped to another taxonomy | `extract_skills_from_text`, `bulk_retrieve_skills`, `list_taxonomy_mappings`, `map_taxonomy_concepts` |
| `core-lmi-analysis` | Employment, earnings, projections, location quotients, shift share and completions | `list_core_lmi_datasets` → `get_core_lmi_versions` → `get_core_lmi_metadata` → `get_core_lmi_dimension` → `query_core_lmi` |
| `lightcast-access-check` | Which APIs the account can use, and what an HTTP 400, 401, 403 or 429 error means | `get_api_metadata`, `list_core_lmi_datasets` |

Skills refer to each other, so an assistant can move from a role profile to a pay analysis without starting over. Most skills span several API families. When the account doesn't include one, the skill says so and continues with the rest.

## What every skill enforces

- **IDs come from tool results.** Lightcast, LOT, SOC and Core LMI codes are never guessed or reused across taxonomies.
- **Failures stay visible.** A partial workflow, an unavailable benchmark dataset or a quota error is reported. Missing values are never filled with estimates. Quota errors pass on the retry delay when the server returns one.
- **Sources stay separate.** Advertised salaries, modeled compensation, benchmark salaries and Core LMI earnings are different measures and are labeled as such.
- **Quota is planned.** Metered calls such as classification, extraction, normalization and Core LMI queries are made once and reused. Large jobs are confirmed before they start.

## Read a skill from Python

```python
import asyncio
from fastmcp import Client
from mcp_lightcast.server import mcp


async def main():
    async with Client(mcp) as client:
        skill = await client.read_resource("skill://role-profile/SKILL.md")
        print(skill[0].text)


asyncio.run(main())
```

## Change or add a skill

Skills live in `src/mcp_lightcast/skills/<name>/SKILL.md`. Each file must follow the [Agent Skills specification](https://agentskills.io/specification). Its frontmatter `name` must match the folder name, and its `description` must say when to use the skill. The server refuses to start if a skill is invalid.

Write a tool argument in a skill as `` `parameter: value` ``, with the value in JSON, such as `` `dimension: "lotspecocc"` ``. `tests/integration/test_skills.py` compares each skill with the live tool catalog. It fails if a skill:

- names a tool, parameter or other skill that doesn't exist;
- passes a value that the parameter doesn't accept;
- uses a field name that isn't in a tool schema or in the test's short list of native Lightcast names.
