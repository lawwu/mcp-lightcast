"""Validation and descriptions shared by MCP tool inputs.

Every tool parameter carries a description in its schema: agents read the
parameter, not the tool docstring, when they fill in a call. The aliases below
are shared only where the meaning is identical across tools; a signature adds
its own ``Field(description=...)`` otherwise.
"""

from typing import Annotated, Literal

from pydantic import Field

Text = Annotated[str, Field(min_length=1, pattern=r"\S")]
Limit = Annotated[int, Field(ge=1, le=100, description="Maximum results.")]
Confidence = Annotated[
    float,
    Field(
        ge=0,
        le=1,
        description="Minimum confidence, 0-1; lower returns more, weaker matches.",
    ),
]
IDs = Annotated[list[Text], Field(min_length=1, max_length=1000)]

SkillsVersion = Annotated[
    Text,
    Field(description="Skills taxonomy version, or 'latest'."),
]
TitlesVersion = Annotated[
    Text,
    Field(description="Titles taxonomy version, or 'latest'."),
]
ClassifierRelease = Annotated[
    Text,
    Field(
        description="Classifier release from list_classification_releases, or 'latest'."
    ),
]
LotVersion = Annotated[
    Literal["6", "7"],
    Field(description="LOT taxonomy major version of the IDs."),
]
SkillTypes = Annotated[
    list[Annotated[str, Field(pattern=r"^ST[0-9]+$")]] | None,
    Field(
        min_length=1,
        description=(
            "Skill type IDs to keep: ST1 specialized skills, ST2 common skills, "
            "ST3 certifications. get_api_metadata(api='skills') lists the current "
            "types. Omit to keep every type."
        ),
    ),
]
CoreLmiDataset = Annotated[
    Text, Field(description="Dataset name from list_core_lmi_datasets.")
]
CoreLmiRelease = Annotated[
    Text,
    Field(
        description="Release from get_core_lmi_versions, or 'latest'; pin one across calls."
    ),
]
CareerDimension = Annotated[
    Literal["soc", "onet", "lotocc", "lotspecocc"],
    Field(
        description="Taxonomy of the occupation IDs; lotspecocc is LOT specialized occupation."
    ),
]
Nation = Annotated[
    Text,
    Field(description="Nation code, e.g. 'us'."),
]

READ_ONLY = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": True,
}


def join_skill_types(skill_types: list[str] | None) -> str | None:
    """The comma-separated form the Skills API client and workflows accept."""
    return ",".join(skill_types) if skill_types else None
