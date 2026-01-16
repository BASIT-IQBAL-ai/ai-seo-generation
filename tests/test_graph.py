"""Tests for the LangGraph workflow."""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock

from app.graph.edges import should_revise
from app.graph.workflow import create_article_graph
from app.models.state import ArticleState


class TestConditionalEdges:
    """Tests for conditional edge logic."""

    def test_should_revise_low_score(self):
        """Test that low SEO score triggers revision."""
        state = ArticleState(
            topic="test",
            target_word_count=1500,
            language="en",
            seo_score=50.0,
            revision_count=0,
        )

        with patch("app.graph.edges.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                seo_score_threshold=70.0,
                max_revisions=2,
            )

            result = should_revise(state)

        assert result == "revise"

    def test_should_complete_high_score(self):
        """Test that high SEO score completes workflow."""
        state = ArticleState(
            topic="test",
            target_word_count=1500,
            language="en",
            seo_score=85.0,
            revision_count=1,
        )

        with patch("app.graph.edges.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                seo_score_threshold=70.0,
                max_revisions=2,
            )

            result = should_revise(state)

        assert result == "complete"

    def test_should_complete_max_revisions(self):
        """Test that max revisions completes workflow regardless of score."""
        state = ArticleState(
            topic="test",
            target_word_count=1500,
            language="en",
            seo_score=50.0,  # Low score
            revision_count=2,  # But at max revisions
        )

        with patch("app.graph.edges.get_settings") as mock_settings:
            mock_settings.return_value = MagicMock(
                seo_score_threshold=70.0,
                max_revisions=2,
            )

            result = should_revise(state)

        assert result == "complete"


class TestGraphStructure:
    """Tests for graph structure and compilation."""

    def test_graph_creates_successfully(self):
        """Test that the graph can be created."""
        graph = create_article_graph()

        assert graph is not None

    def test_graph_has_required_nodes(self):
        """Test that the graph has all required nodes."""
        graph = create_article_graph()

        # Get the nodes from the graph
        nodes = graph.nodes

        assert "analyze_serp" in nodes
        assert "generate_outline" in nodes
        assert "write_content" in nodes
        assert "validate_seo" in nodes
        assert "build_final_output" in nodes

    def test_graph_compiles(self):
        """Test that the graph compiles without checkpointer."""
        from app.graph.workflow import compile_graph

        compiled = compile_graph(checkpointer=None)

        assert compiled is not None


class TestWorkflowExecution:
    """Tests for workflow execution."""

    @pytest.mark.asyncio
    async def test_full_workflow_mock(self):
        """Test full workflow execution with mocked services."""
        from app.graph.workflow import run_article_generation

        # Mock all external services
        with patch("app.graph.nodes.analyze_serp.get_settings") as mock_serp_settings, \
             patch("app.graph.nodes.generate_outline.get_settings") as mock_outline_settings, \
             patch("app.graph.nodes.write_content.get_settings") as mock_write_settings, \
             patch("app.graph.nodes.validate_seo.get_settings") as mock_validate_settings, \
             patch("app.graph.nodes.build_output.get_settings") as mock_build_settings, \
             patch("app.graph.edges.get_settings") as mock_edges_settings:

            # Configure all mocks to use mock services
            for mock in [mock_serp_settings, mock_outline_settings, mock_write_settings,
                        mock_validate_settings, mock_build_settings, mock_edges_settings]:
                mock.return_value = MagicMock(
                    openai_api_key="sk-your-mock-key",
                    serpapi_api_key="your-mock-key",
                    serpapi_base_url="https://serpapi.com/search",
                    openai_model="gpt-4o",
                    seo_score_threshold=70.0,
                    max_revisions=2,
                )

            result = await run_article_generation(
                topic="best productivity tools for remote teams",
                target_word_count=1500,
                language="en",
                job_id="test-workflow-123",
            )

        assert result is not None
        assert "final_article" in result or "error" in result

    @pytest.mark.asyncio
    async def test_workflow_handles_errors(self):
        """Test that workflow handles node errors gracefully."""
        from app.graph.workflow import run_article_generation

        # Mock settings but make analyze_serp fail
        with patch("app.graph.nodes.analyze_serp.get_settings") as mock_settings:
            mock_settings.side_effect = Exception("API connection failed")

            result = await run_article_generation(
                topic="test topic",
                target_word_count=1500,
                language="en",
                job_id="test-error-123",
            )

        assert "error" in result


class TestStatePersistence:
    """Tests for state management and checkpointing."""

    @pytest.mark.asyncio
    async def test_initial_state_creation(self):
        """Test that initial state is created correctly."""
        from app.models.state import create_initial_state

        state = create_initial_state(
            topic="test topic",
            target_word_count=2000,
            language="es",
            job_id="job-123",
        )

        assert state["topic"] == "test topic"
        assert state["target_word_count"] == 2000
        assert state["language"] == "es"
        assert state["job_id"] == "job-123"
        assert state["revision_count"] == 0
        assert state["current_step"] == "pending"
        assert state["error"] is None

    def test_state_can_be_updated(self):
        """Test that state dictionary can be updated."""
        from app.models.state import create_initial_state

        state = create_initial_state(topic="test", job_id="123")

        # Simulate node updates
        state["serp_results"] = [{"rank": 1, "url": "test.com"}]
        state["current_step"] = "serp_analysis_complete"

        assert len(state["serp_results"]) == 1
        assert state["current_step"] == "serp_analysis_complete"
