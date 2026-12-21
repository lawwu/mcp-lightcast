"""MCP tools exposing Lightcast API functionality."""

from .automation_index_tools import register_automation_index_tools
from .classification_tools import register_classification_tools
from .companies_tools import register_companies_tools
from .compensation_tools import register_compensation_tools
from .ddn_tools import register_ddn_tools
from .international_postings_tools import register_international_postings_tools
from .job_postings_tools import register_job_postings_tools
from .metadata_tools import register_metadata_tools
from .occupation_benchmark_tools import register_occupation_benchmark_tools
from .occupational_earnings_tools import register_occupational_earnings_tools
from .profiles_tools import register_profiles_tools
from .projected_occupation_growth_tools import (
    register_projected_occupation_growth_tools,
)
from .projected_skill_growth_tools import register_projected_skill_growth_tools
from .salary_boosting_skills_tools import register_salary_boosting_skills_tools
from .similarity_tools import register_similarity_tools
from .skills_tools import register_skills_tools
from .titles_tools import register_titles_tools
from .workflow_tools import register_workflow_tools

__all__ = [
    "register_skills_tools",
    "register_titles_tools",
    "register_job_postings_tools",
    "register_metadata_tools",
    "register_classification_tools",
    "register_occupation_benchmark_tools",
    "register_similarity_tools",
    "register_workflow_tools",
    "register_international_postings_tools",
    "register_compensation_tools",
    "register_companies_tools",
    "register_profiles_tools",
    "register_projected_skill_growth_tools",
    "register_salary_boosting_skills_tools",
    "register_projected_occupation_growth_tools",
    "register_ddn_tools",
    "register_automation_index_tools",
    "register_occupational_earnings_tools",
]
