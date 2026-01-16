"""Tests for individual LangGraph nodes."""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock

from app.models.state import ArticleState


class TestAnalyzeSerpNode:
    """Tests for the analyze_serp node."""

    @pytest.mark.asyncio
    async def test_analyze_serp_success(self):
        """Test successful SERP analysis."""
        from app.graph.nodes.analyze_serp import analyze_serp

        state = ArticleState(
            topic="best productivity tools",
            target_word_count=1500,
            language="en",
            job_id="test-123",
            revision_count=0,
            current_step="started",
        )

        # Mock settings to use mock service
        with patch("app.graph.nodes.analyze_serp.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                serpapi_api_key="your-mock-key",
                serpapi_base_url="https://serpapi.com/search",
            )

            result = await analyze_serp(state)

        assert "serp_results" in result
        assert "serp_analysis" in result
        assert result["current_step"] == "serp_analysis_complete"
        assert len(result["serp_results"]) > 0

    @pytest.mark.asyncio
    async def test_analyze_serp_extracts_themes(self):
        """Test that SERP analysis extracts themes correctly."""
        from app.graph.nodes.analyze_serp import analyze_serp

        state = ArticleState(
            topic="best productivity tools for remote teams",
            target_word_count=1500,
            language="en",
            job_id="test-123",
            revision_count=0,
            current_step="started",
        )

        with patch("app.graph.nodes.analyze_serp.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                serpapi_api_key="your-mock-key",
                serpapi_base_url="https://serpapi.com/search",
            )

            result = await analyze_serp(state)

        analysis = result["serp_analysis"]
        assert "themes" in analysis
        assert "questions" in analysis
        assert "subtopics" in analysis
        assert "primary_keyword" in analysis


class TestGenerateOutlineNode:
    """Tests for the generate_outline node."""

    @pytest.mark.asyncio
    async def test_generate_outline_success(self, sample_serp_analysis):
        """Test successful outline generation."""
        from app.graph.nodes.generate_outline import generate_outline

        state = ArticleState(
            topic="best productivity tools",
            target_word_count=1500,
            language="en",
            job_id="test-123",
            serp_analysis=sample_serp_analysis.model_dump(),
            revision_count=0,
            current_step="serp_analysis_complete",
        )

        with patch("app.graph.nodes.generate_outline.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                openai_api_key="sk-your-mock-key",
                openai_model="gpt-4o",
            )

            result = await generate_outline(state)

        assert "outline" in result
        assert result["current_step"] == "outline_generation_complete"

        outline = result["outline"]
        assert "title" in outline
        assert "meta_description" in outline
        assert "sections" in outline
        assert len(outline["sections"]) > 0

    @pytest.mark.asyncio
    async def test_generate_outline_no_serp_data(self):
        """Test outline generation fails without SERP data."""
        from app.graph.nodes.generate_outline import generate_outline

        state = ArticleState(
            topic="best productivity tools",
            target_word_count=1500,
            language="en",
            job_id="test-123",
            revision_count=0,
            current_step="started",
        )

        result = await generate_outline(state)

        assert "error" in result
        assert result["current_step"] == "outline_generation_failed"


class TestWriteContentNode:
    """Tests for the write_content node."""

    @pytest.mark.asyncio
    async def test_write_content_success(self, sample_serp_analysis, sample_outline):
        """Test successful content writing."""
        from app.graph.nodes.write_content import write_content

        state = ArticleState(
            topic="best productivity tools",
            target_word_count=1500,
            language="en",
            job_id="test-123",
            serp_analysis=sample_serp_analysis.model_dump(),
            outline=sample_outline,
            revision_count=0,
            current_step="outline_generation_complete",
        )

        with patch("app.graph.nodes.write_content.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                openai_api_key="sk-your-mock-key",
                openai_model="gpt-4o",
            )

            result = await write_content(state)

        assert "content" in result
        assert result["current_step"] == "content_writing_complete"
        assert result["revision_count"] == 1
        assert "<h1>" in result["content"]

    @pytest.mark.asyncio
    async def test_write_content_increments_revision(
        self, sample_serp_analysis, sample_outline
    ):
        """Test that revision count is incremented."""
        from app.graph.nodes.write_content import write_content

        state = ArticleState(
            topic="best productivity tools",
            target_word_count=1500,
            language="en",
            job_id="test-123",
            serp_analysis=sample_serp_analysis.model_dump(),
            outline=sample_outline,
            revision_count=1,  # Already revised once
            current_step="seo_validation_complete",
            seo_issues=[{"message": "Keyword density low", "suggestion": "Add more keywords"}],
        )

        with patch("app.graph.nodes.write_content.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                openai_api_key="sk-your-mock-key",
                openai_model="gpt-4o",
            )

            result = await write_content(state)

        assert result["revision_count"] == 2


class TestValidateSeoNode:
    """Tests for the validate_seo node."""

    @pytest.mark.asyncio
    async def test_validate_seo_success(self, sample_content, sample_outline):
        """Test successful SEO validation."""
        from app.graph.nodes.validate_seo import validate_seo

        state = ArticleState(
            topic="best productivity tools for remote teams",
            target_word_count=1500,
            language="en",
            job_id="test-123",
            serp_analysis={"primary_keyword": "productivity tools for remote teams"},
            outline=sample_outline,
            content=sample_content,
            revision_count=1,
            current_step="content_writing_complete",
        )

        result = await validate_seo(state)

        assert "seo_score" in result
        assert "seo_issues" in result
        assert result["current_step"] == "seo_validation_complete"
        assert isinstance(result["seo_score"], float)
        assert 0 <= result["seo_score"] <= 100

    @pytest.mark.asyncio
    async def test_validate_seo_identifies_issues(self, sample_outline):
        """Test that validation identifies SEO issues."""
        from app.graph.nodes.validate_seo import validate_seo

        # Content without proper keyword usage
        bad_content = "<h2>Some Random Title</h2><p>Lorem ipsum dolor sit amet.</p>"

        state = ArticleState(
            topic="best productivity tools",
            target_word_count=1500,
            language="en",
            job_id="test-123",
            serp_analysis={"primary_keyword": "productivity tools"},
            outline=sample_outline,
            content=bad_content,
            revision_count=1,
            current_step="content_writing_complete",
        )

        result = await validate_seo(state)

        assert len(result["seo_issues"]) > 0
        assert result["seo_score"] < 70  # Should fail quality check


class TestBuildOutputNode:
    """Tests for the build_final_output node."""

    @pytest.mark.asyncio
    async def test_build_output_success(self, sample_article_state):
        """Test successful output building."""
        from app.graph.nodes.build_output import build_final_output

        with patch("app.graph.nodes.build_output.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                openai_api_key="sk-your-mock-key",
                openai_model="gpt-4o",
            )

            result = await build_final_output(sample_article_state)

        assert "final_article" in result
        assert result["current_step"] == "completed"

        article = result["final_article"]
        assert "title" in article
        assert "content" in article
        assert "keyword_analysis" in article
        assert "internal_links" in article
        assert "external_references" in article
        assert "seo_score" in article
        assert "word_count" in article

    @pytest.mark.asyncio
    async def test_build_output_extracts_faq(self, sample_article_state):
        """Test that FAQ extraction works."""
        from app.graph.nodes.build_output import build_final_output

        with patch("app.graph.nodes.build_output.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                openai_api_key="sk-your-mock-key",
                openai_model="gpt-4o",
            )

            result = await build_final_output(sample_article_state)

        article = result["final_article"]
        # FAQ extraction from content with Q:/A: format
        assert "faq_section" in article
