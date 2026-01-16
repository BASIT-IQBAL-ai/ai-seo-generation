"""SERP analysis node for the article generation workflow."""

import logging
from typing import Any

from app.config import get_settings
from app.models.state import ArticleState
from app.services.serp_service import MockSerpService, SerpService

logger = logging.getLogger(__name__)


async def analyze_serp(state: ArticleState) -> dict[str, Any]:
    """
    Analyze search engine results for the given topic.

    This node:
    1. Fetches top 10 search results from SerpAPI
    2. Extracts common themes, questions, and subtopics
    3. Identifies primary and secondary keywords

    Args:
        state: Current workflow state with topic

    Returns:
        Updated state fields: serp_results, serp_analysis, current_step
    """
    topic = state["topic"]
    language = state.get("language", "en")

    logger.info(f"Analyzing SERP for topic: {topic}")

    try:
        settings = get_settings()

        # Use mock service if API key is placeholder
        if settings.serpapi_api_key.startswith("your-"):
            logger.info("Using mock SERP service (no API key configured)")
            serp_service = MockSerpService()
        else:
            serp_service = SerpService(
                api_key=settings.serpapi_api_key,
                base_url=settings.serpapi_base_url,
            )

        # Fetch and analyze SERP data
        analysis = await serp_service.analyze(topic, language=language)

        # Convert to dict for state storage
        serp_results = [result.model_dump() for result in analysis.results]
        serp_analysis = {
            "topic": analysis.topic,
            "themes": analysis.themes,
            "questions": analysis.questions,
            "subtopics": analysis.subtopics,
            "primary_keyword": analysis.primary_keyword,
            "secondary_keywords": analysis.secondary_keywords,
        }

        logger.info(
            f"SERP analysis complete: {len(serp_results)} results, "
            f"{len(analysis.themes)} themes, {len(analysis.questions)} questions"
        )

        return {
            "serp_results": serp_results,
            "serp_analysis": serp_analysis,
            "current_step": "serp_analysis_complete",
        }

    except Exception as e:
        logger.error(f"SERP analysis failed: {e}")
        return {
            "error": f"SERP analysis failed: {str(e)}",
            "current_step": "serp_analysis_failed",
        }
