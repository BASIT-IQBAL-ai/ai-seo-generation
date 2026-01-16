"""Request models for the API."""

from typing import Optional

from pydantic import BaseModel, Field


class ArticleRequest(BaseModel):
    """Request to generate a new SEO article."""

    topic: str = Field(
        ...,
        min_length=3,
        max_length=500,
        description="The topic or primary keyword for the article",
        examples=["best productivity tools for remote teams"],
    )
    target_word_count: int = Field(
        default=1500,
        ge=500,
        le=5000,
        description="Target word count for the article",
    )
    language: str = Field(
        default="en",
        min_length=2,
        max_length=5,
        description="Language code for the article",
        examples=["en", "es", "fr", "de"],
    )


class ResumeJobRequest(BaseModel):
    """Request to resume a failed job."""

    force: bool = Field(
        default=False,
        description="Force resume even if job is not in failed state",
    )


class ListJobsRequest(BaseModel):
    """Query parameters for listing jobs."""

    status: Optional[str] = Field(
        default=None,
        description="Filter by job status",
    )
    limit: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Maximum number of jobs to return",
    )
    offset: int = Field(
        default=0,
        ge=0,
        description="Number of jobs to skip",
    )
