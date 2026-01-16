"""Domain models for SEO article generation."""

from typing import Optional

from pydantic import BaseModel, Field


class SerpResult(BaseModel):
    """A single search engine result."""

    rank: int = Field(..., description="Position in search results (1-10)")
    url: str = Field(..., description="URL of the result")
    title: str = Field(..., description="Title of the result")
    snippet: str = Field(..., description="Description snippet from search results")
    domain: Optional[str] = Field(None, description="Domain name extracted from URL")


class SerpAnalysis(BaseModel):
    """Analysis of SERP results for a topic."""

    topic: str = Field(..., description="The original search topic")
    results: list[SerpResult] = Field(
        default_factory=list, description="Top 10 search results"
    )
    themes: list[str] = Field(
        default_factory=list, description="Common themes across results"
    )
    questions: list[str] = Field(
        default_factory=list, description="Questions found in search results"
    )
    subtopics: list[str] = Field(
        default_factory=list, description="Subtopics covered by top results"
    )
    primary_keyword: str = Field(..., description="Main keyword for the article")
    secondary_keywords: list[str] = Field(
        default_factory=list, description="Related keywords to include"
    )


class OutlineItem(BaseModel):
    """A single item in the article outline."""

    level: int = Field(..., description="Heading level (1=H1, 2=H2, 3=H3)")
    title: str = Field(..., description="Heading text")
    key_points: list[str] = Field(
        default_factory=list, description="Key points to cover in this section"
    )
    target_words: int = Field(
        default=200, description="Target word count for this section"
    )


class ArticleOutline(BaseModel):
    """Complete article outline structure."""

    title: str = Field(..., description="H1 title for the article")
    meta_description: str = Field(
        ..., description="SEO meta description (150-160 chars)"
    )
    sections: list[OutlineItem] = Field(
        default_factory=list, description="Ordered list of sections"
    )
    estimated_word_count: int = Field(
        ..., description="Estimated total word count"
    )


class KeywordAnalysis(BaseModel):
    """Keyword analysis for the generated article."""

    primary_keyword: str = Field(..., description="Main target keyword")
    secondary_keywords: list[str] = Field(
        default_factory=list, description="Secondary keywords used"
    )
    keyword_density: float = Field(
        ..., description="Primary keyword density percentage"
    )
    keyword_occurrences: int = Field(
        ..., description="Number of times primary keyword appears"
    )


class InternalLink(BaseModel):
    """Suggestion for an internal link."""

    anchor_text: str = Field(..., description="Text to use as the link anchor")
    suggested_target: str = Field(
        ..., description="Suggested target page topic or URL"
    )
    placement_context: str = Field(
        ..., description="Where in the article to place this link"
    )


class ExternalReference(BaseModel):
    """An external source to cite."""

    url: str = Field(..., description="URL of the external source")
    title: str = Field(..., description="Title of the source")
    source_type: str = Field(
        ..., description="Type of source (study, report, publication, etc.)"
    )
    citation_context: str = Field(
        ..., description="Context for how to cite this source in the article"
    )


class FAQ(BaseModel):
    """A frequently asked question and answer."""

    question: str = Field(..., description="The question")
    answer: str = Field(..., description="The answer")


class SEOScore(BaseModel):
    """SEO quality scores for the article."""

    overall: float = Field(..., ge=0, le=100, description="Overall SEO score")
    keyword_score: float = Field(
        ..., ge=0, le=100, description="Keyword usage score"
    )
    structure_score: float = Field(
        ..., ge=0, le=100, description="Heading structure score"
    )
    readability_score: float = Field(
        ..., ge=0, le=100, description="Readability score"
    )
    meta_score: float = Field(
        ..., ge=0, le=100, description="Meta tags score"
    )


class SEOIssue(BaseModel):
    """An SEO issue found during validation."""

    category: str = Field(..., description="Category of the issue")
    severity: str = Field(..., description="Severity: error, warning, info")
    message: str = Field(..., description="Description of the issue")
    suggestion: str = Field(..., description="How to fix the issue")
