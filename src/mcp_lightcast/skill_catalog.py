"""The bundled analysis skills, served with display titles like every resource.

FastMCP names skill resources by path and leaves their titles empty. Clients
that show a resource list would then show file paths, so a transform titles
each skill from its folder name.
"""

from collections.abc import Sequence
from pathlib import Path

from fastmcp import FastMCP
from fastmcp.resources.base import Resource
from fastmcp.server.transforms import GetResourceNext, Transform
from fastmcp.skills.provider import SkillsDirectoryProvider
from fastmcp.utilities.versions import VersionSpec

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
