"""Pydantic models for the SEO Article Generator."""

from app.models.domain import (
    ExternalReference,
    FAQ,
    InternalLink,
    KeywordAnalysis,
    OutlineItem,
    SEOScore,
    SerpAnalysis,
    SerpResult,
)
from app.models.requests import ArticleRequest
from app.models.responses import (
    ArticleResponse,
    GeneratedArticle,
    JobListResponse,
    JobResponse,
    JobStatus,
)
from app.models.state import ArticleState

__all__ = [
    # State
    "ArticleState",
    # Requests
    "ArticleRequest",
    # Responses
    "JobResponse",
    "JobStatus",
    "ArticleResponse",
    "GeneratedArticle",
    "JobListResponse",
    # Domain
    "SerpResult",
    "SerpAnalysis",
    "OutlineItem",
    "KeywordAnalysis",
    "InternalLink",
    "ExternalReference",
    "FAQ",
    "SEOScore",
]
