"""Pytest fixtures for testing the SEO Article Generator."""

import os
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import AsyncClient

# Set test environment variables before importing app
os.environ["OPENAI_API_KEY"] = "sk-your-test-key"
os.environ["SERPAPI_API_KEY"] = "your-test-serpapi-key"
os.environ["APP_ENV"] = "development"

from app.main import app
from app.models.domain import SerpAnalysis, SerpResult
from app.models.state import ArticleState
from app.services.llm_service import MockLLMService
from app.services.serp_service import MockSerpService


@pytest.fixture
def test_client() -> TestClient:
    """Create a test client for synchronous tests."""
    return TestClient(app)


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Create an async test client."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.fixture
def mock_serp_service() -> MockSerpService:
    """Create a mock SERP service."""
    return MockSerpService()


@pytest.fixture
def mock_llm_service() -> MockLLMService:
    """Create a mock LLM service."""
    return MockLLMService()


@pytest.fixture
def sample_serp_results() -> list[SerpResult]:
    """Sample SERP results for testing."""
    return [
        SerpResult(
            rank=1,
            url="https://example.com/article-1",
            title="10 Best Productivity Tools for Remote Teams",
            snippet="Discover the top productivity tools that help remote teams...",
            domain="example.com",
        ),
        SerpResult(
            rank=2,
            url="https://example.com/article-2",
            title="How to Choose Productivity Software: A Guide",
            snippet="Learn how to select the right productivity software...",
            domain="example.com",
        ),
        SerpResult(
            rank=3,
            url="https://example.com/article-3",
            title="Top 5 Tools for Team Collaboration",
            snippet="These collaboration tools will boost your team's efficiency...",
            domain="example.com",
        ),
    ]


@pytest.fixture
def sample_serp_analysis(sample_serp_results: list[SerpResult]) -> SerpAnalysis:
    """Sample SERP analysis for testing."""
    return SerpAnalysis(
        topic="best productivity tools for remote teams",
        results=sample_serp_results,
        themes=["best", "top", "tools", "guide"],
        questions=["What are the best productivity tools?", "How to choose tools?"],
        subtopics=["collaboration", "project management", "communication"],
        primary_keyword="productivity tools for remote teams",
        secondary_keywords=["team collaboration", "remote work", "project management"],
    )


@pytest.fixture
def sample_outline() -> dict:
    """Sample article outline for testing."""
    return {
        "title": "The Best Productivity Tools for Remote Teams in 2025",
        "meta_description": "Discover the top productivity tools that help remote teams collaborate effectively and boost efficiency.",
        "sections": [
            {
                "level": 1,
                "title": "The Best Productivity Tools for Remote Teams",
                "key_points": ["Introduction", "Why productivity matters"],
                "target_words": 150,
            },
            {
                "level": 2,
                "title": "What Are Productivity Tools?",
                "key_points": ["Definition", "Types of tools"],
                "target_words": 250,
            },
            {
                "level": 2,
                "title": "Top 10 Productivity Tools",
                "key_points": ["Tool reviews", "Comparisons"],
                "target_words": 500,
            },
            {
                "level": 2,
                "title": "How to Choose the Right Tool",
                "key_points": ["Criteria", "Budget"],
                "target_words": 300,
            },
            {
                "level": 2,
                "title": "Conclusion",
                "key_points": ["Summary", "Call to action"],
                "target_words": 150,
            },
        ],
        "faq_questions": [
            "What are the best free productivity tools?",
            "How do I implement productivity tools for my team?",
        ],
    }


@pytest.fixture
def sample_content() -> str:
    """Sample article content for testing."""
    return """<h1>The Best Productivity Tools for Remote Teams in 2025</h1>

<p>In today's fast-paced digital world, finding the right productivity tools for remote teams 
can make all the difference for your success. Whether you're a seasoned professional or just 
getting started, understanding what makes productivity tools effective is crucial.</p>

<h2>What Are Productivity Tools?</h2>

<p>Productivity tools are software applications designed to help individuals and teams work 
more efficiently. They include project management platforms, communication apps, and time 
tracking software.</p>

<h2>Top 10 Productivity Tools</h2>

<p>Here are the best productivity tools we recommend for remote teams:</p>

<ul>
<li><strong>Slack:</strong> For team communication</li>
<li><strong>Asana:</strong> For project management</li>
<li><strong>Zoom:</strong> For video conferencing</li>
</ul>

<h2>How to Choose the Right Tool</h2>

<p>When selecting productivity tools, consider your team's specific needs, budget, and 
integration requirements.</p>

<h2>Frequently Asked Questions</h2>

<h3>Q: What are the best free productivity tools?</h3>
<p><strong>A:</strong> Many excellent tools offer free tiers, including Trello, Slack, and Google Workspace.</p>

<h2>Conclusion</h2>

<p>Choosing the right productivity tools is essential for remote team success. Start evaluating 
your options today!</p>
"""


@pytest.fixture
def sample_article_state(
    sample_serp_analysis: SerpAnalysis,
    sample_outline: dict,
    sample_content: str,
) -> ArticleState:
    """Sample article state for testing."""
    return ArticleState(
        topic="best productivity tools for remote teams",
        target_word_count=1500,
        language="en",
        job_id="test-job-123",
        serp_results=[r.model_dump() for r in sample_serp_analysis.results],
        serp_analysis=sample_serp_analysis.model_dump(),
        outline=sample_outline,
        content=sample_content,
        seo_score=75.0,
        seo_issues=[],
        revision_count=1,
        current_step="completed",
        error=None,
    )


@pytest.fixture
def mock_checkpointer():
    """Mock LangGraph checkpointer for testing."""
    from langgraph.checkpoint.memory import MemorySaver
    return MemorySaver()
