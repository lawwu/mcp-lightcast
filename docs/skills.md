# Analysis skills

The server ships six skills: step-by-step instructions that show an assistant how to combine the tools for common labor-market questions. A skill sets the call order and the IDs to carry between calls. It also says how to read partial results, warnings and quota errors.

Skills are served through the MCP skills extension (`io.modelcontextprotocol/skills`). Each one is a read-only resource at `skill://<name>/SKILL.md`, with a manifest at `skill://<name>/_manifest`. Clients that support the extension discover them automatically. Any MCP client can also list and read them as ordinary resources. Reading a skill needs no Lightcast credentials and makes no Lightcast request.

| Skill | Use it for | Main tools |
| --- | --- | --- |
| `core-lmi-analysis` | Employment, earnings, projections, location quotients, shift share and completions | `list_core_lmi_datasets` → `get_core_lmi_versions` → `get_core_lmi_metadata` → `get_core_lmi_dimension` → `query_core_lmi` |
| `role-profile` | What a job title maps to, its typical and posted skills, pay and demand | `normalize_title_and_get_skills`, `classify_occupation`, `analyze_job_posting_skills`, `get_occupation_benchmark`, `get_posting_statistics` |
| `career-transition-plan` | Next steps, the skill gap between two occupations and how their pay compares | `get_career_next_steps`, `get_career_skill_gap`, `find_similar_skills`, `get_occupation_benchmark` |
| `regional-demand-brief` | Posting volume, top employers and skills, advertised pay and change over time in a US place | `get_postings_metadata`, `get_posting_statistics`, `get_posting_rankings`, `search_job_postings` |
| `skills-from-text` | Standardized skills mentioned in a résumé, posting or course text, optionally mapped to another taxonomy | `extract_skills_from_text`, `bulk_retrieve_skills`, `list_taxonomy_mappings`, `map_taxonomy_concepts` |
| `lightcast-access-check` | Which APIs the account can use, and what an HTTP 401, 403 or 429 error means | Metadata tools for each API family |

## What every skill enforces

- **IDs come from tool results.** Lightcast, LOT, SOC and Core LMI codes are never guessed or reused across taxonomies.
- **Failures stay visible.** A partial workflow, an unavailable benchmark dataset or a quota error is reported. Missing values are never filled with estimates. Quota errors pass on the retry delay when the server returns one.
- **Sources stay separate.** Advertised posting salaries, benchmark salaries and Core LMI earnings are different measures and are labeled as such.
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

Skills live in `src/mcp_lightcast/skills/<name>/SKILL.md`. Each file must follow the [Agent Skills specification](https://agentskills.io/specification). Its frontmatter `name` must match the folder name, and its `description` must say when to use the skill. The server refuses to start if a skill is invalid. `tests/integration/test_skills.py` checks three things: every tool a skill names exists, every other skill it refers to exists, and every skill is served without credentials.
