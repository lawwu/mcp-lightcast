"""The bundled analysis skills, served with display titles like every resource.

FastMCP names skill resources by path and leaves their titles empty. Clients
that show a resource list would then show file paths, so a transform titles
each skill from its folder name.
"""

from collections.abc import Sequence
from pathlib import Path
from typing import Annotated

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.resources.base import Resource
from fastmcp.server.transforms import GetResourceNext, Transform
from fastmcp.skills.provider import SkillsDirectoryProvider
from fastmcp.utilities.versions import VersionSpec
from pydantic import Field

from .tools.types import READ_ONLY

SKILLS_DIR = Path(__file__).parent / "skills"
ACRONYMS = {"lmi": "LMI"}


def skill_title(name: str) -> str:
    """'core-lmi-analysis' becomes 'Core LMI Analysis'."""
    return " ".join(ACRONYMS.get(w, w.capitalize()) for w in name.split("-"))


def _titled(resource: Resource) -> Resource:
    if not str(resource.uri).startswith("skill://"):
        return resource
    skill, _, file = resource.name.partition("/")
    title = skill_title(skill)
    if file == "_manifest":
        title += " (file list)"
    elif file != "SKILL.md":
        title += f" ({file})"
    return resource.model_copy(update={"title": title})


class SkillTitles(Transform):
    async def list_resources(self, resources: Sequence[Resource]) -> Sequence[Resource]:
        return [_titled(resource) for resource in resources]

    async def get_resource(
        self,
        uri: str,
        call_next: GetResourceNext,
        *,
        version: VersionSpec | None = None,
    ) -> Resource | None:
        resource = await call_next(uri, version=version)
        return None if resource is None else _titled(resource)


def add_skills(mcp: FastMCP) -> None:
    """Serve the bundled skills; an invalid SKILL.md raises here, at startup.

    The transform goes on the server because the skills extension ignores any
    provider that carries transforms, and would then list no skills. Before
    FastMCP 4.2.2 it did the same for server transforms, hence the minimum.
    """
    mcp.add_provider(SkillsDirectoryProvider(SKILLS_DIR))
    mcp.add_transform(SkillTitles())


def register_skill_tool(mcp: FastMCP) -> None:
    """Offer the same skills to clients that support only tools."""
    skills = {
        path.parent.name: path.read_text(encoding="utf-8")
        for path in sorted(SKILLS_DIR.glob("*/SKILL.md"))
    }

    @mcp.tool(
        tags={"guides"},
        annotations={**READ_ONLY, "openWorldHint": False},
    )
    async def get_analysis_skill(
        name: Annotated[
            str,
            Field(
                description="Skill matching the question.",
                json_schema_extra={"enum": list(skills)},
            ),
        ],
    ) -> Annotated[str, Field(description="The skill's instructions, in Markdown.")]:
        """Load step-by-step instructions for a multi-step labor-market question: which tools to call, in what order, and how to report the results. Skip this if you already loaded the skill another way. Uses no Lightcast quota."""
        if name not in skills:
            raise ToolError(f"Unknown skill. Choose one of: {', '.join(skills)}.")
        return skills[name]
