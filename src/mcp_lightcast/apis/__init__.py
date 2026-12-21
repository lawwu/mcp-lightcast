"""API client modules for different Lightcast APIs."""

from .automation_index import AutomationIndexAPIClient
from .base import APIError, BaseLightcastClient, RateLimitError
from .career_pathways import CareerPathwaysAPIClient
from .classification import ClassificationAPIClient
from .companies import CompaniesAPIClient
from .compensation import CompensationAPIClient
from .ddn import DDNAPIClient
from .international_postings import InternationalPostingsAPIClient
from .job_postings import JobPostingsAPIClient
from .occupation_benchmark import OccupationBenchmarkAPIClient
from .occupational_earnings import OccupationalEarningsAPIClient
from .profiles import ProfilesAPIClient
from .projected_occupation_growth import ProjectedOccupationGrowthAPIClient
from .projected_skill_growth import ProjectedSkillGrowthAPIClient
from .salary_boosting_skills import SalaryBoostingSkillsAPIClient
from .similarity import SimilarityAPIClient
from .skills import SkillsAPIClient
from .titles import TitlesAPIClient

__all__ = [
    "BaseLightcastClient",
    "APIError",
    "RateLimitError",
    "SkillsAPIClient",
    "TitlesAPIClient",
    "ClassificationAPIClient",
    "SimilarityAPIClient",
    "OccupationBenchmarkAPIClient",
    "CareerPathwaysAPIClient",
    "JobPostingsAPIClient",
    "InternationalPostingsAPIClient",
    "CompensationAPIClient",
    "CompaniesAPIClient",
    "ProfilesAPIClient",
    "ProjectedSkillGrowthAPIClient",
    "ProjectedOccupationGrowthAPIClient",
    "SalaryBoostingSkillsAPIClient",
    "DDNAPIClient",
    "AutomationIndexAPIClient",
    "OccupationalEarningsAPIClient",
]
