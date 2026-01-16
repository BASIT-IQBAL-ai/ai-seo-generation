"""Response models for the API."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from app.models.domain import (
    ExternalReference,
    FAQ,
    InternalLink,
    KeywordAnalysis,
    SEOScore,
)


class JobStatus(str, Enum):
    """Status of an article generation job."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class JobResponse(BaseModel):
    """Response when creating or retrieving a job."""

    job_id: str = Field(..., description="Unique identifier for the job")
    status: JobStatus = Field(..., description="Current status of the job")
    message: str = Field(..., description="Human-readable status message")
    current_step: Optional[str] = Field(
        None, description="Current step in the pipeline"
    )
    created_at: Optional[datetime] = Field(
        None, description="When the job was created"
    )
    completed_at: Optional[datetime] = Field(
        None, description="When the job completed"
    )
    error: Optional[str] = Field(None, description="Error message if failed")


class GeneratedArticle(BaseModel):
    """The complete generated article with all SEO metadata."""

    # Core content
    title: str = Field(..., description="SEO-optimized H1 title")
    meta_description: str = Field(
        ..., description="Meta description (150-160 characters)"
    )
    content: str = Field(..., description="Full article content with HTML headings")

    # SEO Analysis
    keyword_analysis: KeywordAnalysis = Field(
        ..., description="Keyword usage analysis"
    )

    # Linking Strategy
    internal_links: list[InternalLink] = Field(
        default_factory=list,
        description="3-5 internal link suggestions",
    )
    external_references: list[ExternalReference] = Field(
        default_factory=list,
        description="2-4 authoritative external sources",
    )

    # Bonus content
    faq_section: list[FAQ] = Field(
        default_factory=list,
        description="FAQ section generated from search questions",
    )

    # Quality metrics
    seo_score: SEOScore = Field(..., description="SEO quality scores")
    word_count: int = Field(..., description="Actual word count of the article")


class ArticleResponse(BaseModel):
    """Response containing job info and the generated article."""

    job_id: str = Field(..., description="Unique identifier for the job")
    status: JobStatus = Field(..., description="Job status")
    topic: str = Field(..., description="Original topic requested")
    article: Optional[GeneratedArticle] = Field(
        None, description="Generated article (only present when completed)"
    )
    error: Optional[str] = Field(None, description="Error message if failed")
    created_at: datetime = Field(..., description="When the job was created")
    completed_at: Optional[datetime] = Field(
        None, description="When the job completed"
    )


class JobListItem(BaseModel):
    """Summary of a job for list views."""

    job_id: str = Field(..., description="Unique identifier for the job")
    topic: str = Field(..., description="Article topic")
    status: JobStatus = Field(..., description="Current status")
    current_step: Optional[str] = Field(None, description="Current pipeline step")
    created_at: datetime = Field(..., description="Creation timestamp")
    completed_at: Optional[datetime] = Field(None, description="Completion timestamp")


class JobListResponse(BaseModel):
    """Paginated list of jobs."""

    jobs: list[JobListItem] = Field(default_factory=list, description="List of jobs")
    total: int = Field(..., description="Total number of jobs matching the query")
    limit: int = Field(..., description="Number of jobs per page")
    offset: int = Field(..., description="Current offset")


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    timestamp: datetime = Field(..., description="Current server time")
