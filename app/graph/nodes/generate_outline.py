"""Outline generation node for the article generation workflow."""

import logging
from typing import Any

from pydantic import BaseModel, Field

from app.config import get_settings
from app.models.state import ArticleState
from app.services.llm_service import LLMService, MockLLMService

logger = logging.getLogger(__name__)


class OutlineSection(BaseModel):
    """A section in the article outline."""

    level: int = Field(..., description="Heading level (1, 2, or 3)")
    title: str = Field(..., description="Section heading text")
    key_points: list[str] = Field(
        default_factory=list, description="Key points to cover"
    )
    target_words: int = Field(default=200, description="Target word count")


class GeneratedOutline(BaseModel):
    """LLM response for article outline."""

    title: str = Field(..., description="H1 title with primary keyword")
    meta_description: str = Field(
        ..., description="SEO meta description (150-160 chars)"
    )
    sections: list[OutlineSection] = Field(
        ..., description="Article sections in order"
    )
    faq_questions: list[str] = Field(
        default_factory=list, description="FAQ questions to answer"
    )


async def generate_outline(state: ArticleState) -> dict[str, Any]:
    """
    Generate article outline based on SERP analysis.

    This node:
    1. Uses SERP insights to understand search intent
    2. Creates a structured outline with proper heading hierarchy
    3. Distributes word count across sections
    4. Identifies FAQ questions from SERP data

    Args:
        state: Current workflow state with serp_analysis

    Returns:
        Updated state fields: outline, current_step
    """
    serp_analysis = state.get("serp_analysis", {})
    target_word_count = state.get("target_word_count", 1500)
    topic = state["topic"]

    logger.info(f"Generating outline for: {topic}")

    if not serp_analysis:
        return {
            "error": "No SERP analysis available",
            "current_step": "outline_generation_failed",
        }

    try:
        settings = get_settings()

        # Use mock service if API key is placeholder
        if settings.openai_api_key.startswith("sk-your"):
            logger.info("Using mock LLM service (no API key configured)")
            llm_service = MockLLMService()
            # Return a realistic mock outline
            outline = _create_mock_outline(topic, serp_analysis, target_word_count)
        else:
            llm_service = LLMService(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                temperature=0.7,
            )

            prompt = _build_outline_prompt(serp_analysis, target_word_count)
            outline = await llm_service.generate_structured(
                prompt=prompt,
                response_model=GeneratedOutline,
                system_prompt=_get_system_prompt(),
            )

        # Convert to dict for state storage
        outline_dict = outline.model_dump() if hasattr(outline, "model_dump") else outline

        logger.info(
            f"Outline generated: {len(outline_dict.get('sections', []))} sections"
        )

        return {
            "outline": outline_dict,
            "current_step": "outline_generation_complete",
        }

    except Exception as e:
        logger.error(f"Outline generation failed: {e}")
        return {
            "error": f"Outline generation failed: {str(e)}",
            "current_step": "outline_generation_failed",
        }


def _get_system_prompt() -> str:
    """Get the system prompt for outline generation."""
    return """You are an expert SEO content strategist. Your task is to create 
comprehensive article outlines that:

1. Target the primary keyword naturally in the H1 title
2. Use a logical heading hierarchy (H1 -> H2 -> H3)
3. Cover all relevant subtopics identified from competitor analysis
4. Address common questions users are searching for
5. Follow SEO best practices without keyword stuffing
6. Create engaging, user-focused content structure

The outline should be detailed enough for a writer to create high-quality content."""


def _build_outline_prompt(serp_analysis: dict, target_word_count: int) -> str:
    """Build the prompt for outline generation."""
    return f"""Create a detailed article outline for the topic: "{serp_analysis.get('topic', '')}"

## SERP Analysis Insights

**Primary Keyword:** {serp_analysis.get('primary_keyword', '')}

**Secondary Keywords:** {', '.join(serp_analysis.get('secondary_keywords', [])[:10])}

**Common Themes from Top Results:**
{chr(10).join(f'- {theme}' for theme in serp_analysis.get('themes', []))}

**Questions Users Are Asking:**
{chr(10).join(f'- {q}' for q in serp_analysis.get('questions', [])[:5])}

**Subtopics Covered by Competitors:**
{chr(10).join(f'- {st}' for st in serp_analysis.get('subtopics', [])[:10])}

## Requirements

1. Create an H1 title that includes the primary keyword naturally
2. Write a compelling meta description (150-160 characters)
3. Structure the article with 5-7 H2 sections
4. Add 2-3 H3 subsections where appropriate
5. Target total word count: {target_word_count} words
6. Include 3-5 FAQ questions from the user questions above
7. Each section should have specific key points to cover

Ensure the outline covers what's ranking but adds unique value."""


def _create_mock_outline(
    topic: str, serp_analysis: dict, target_word_count: int
) -> GeneratedOutline:
    """Create a realistic mock outline for testing."""
    primary_keyword = serp_analysis.get("primary_keyword", topic)
    questions = serp_analysis.get("questions", [])

    words_per_section = target_word_count // 6

    return GeneratedOutline(
        title=f"The Complete Guide to {primary_keyword.title()}: Expert Tips & Strategies",
        meta_description=f"Discover the best {primary_keyword} with our comprehensive guide. Expert tips, top tools, and proven strategies for success.",
        sections=[
            OutlineSection(
                level=1,
                title=f"The Complete Guide to {primary_keyword.title()}",
                key_points=["Introduction to the topic", "Why this matters"],
                target_words=150,
            ),
            OutlineSection(
                level=2,
                title=f"What Are {primary_keyword.title()}?",
                key_points=[
                    "Definition and overview",
                    "Key characteristics",
                    "Common use cases",
                ],
                target_words=words_per_section,
            ),
            OutlineSection(
                level=2,
                title=f"Top Benefits of {primary_keyword.title()}",
                key_points=[
                    "Increased efficiency",
                    "Cost savings",
                    "Better collaboration",
                ],
                target_words=words_per_section,
            ),
            OutlineSection(
                level=2,
                title=f"How to Choose the Right {primary_keyword.title()}",
                key_points=[
                    "Key features to look for",
                    "Budget considerations",
                    "Integration requirements",
                ],
                target_words=words_per_section,
            ),
            OutlineSection(
                level=3,
                title="Essential Features",
                key_points=["Must-have capabilities", "Nice-to-have features"],
                target_words=150,
            ),
            OutlineSection(
                level=2,
                title=f"Best Practices for Using {primary_keyword.title()}",
                key_points=[
                    "Implementation tips",
                    "Common mistakes to avoid",
                    "Success strategies",
                ],
                target_words=words_per_section,
            ),
            OutlineSection(
                level=2,
                title="Conclusion",
                key_points=["Summary of key points", "Call to action"],
                target_words=150,
            ),
        ],
        faq_questions=questions[:5] if questions else [
            f"What are the best {primary_keyword}?",
            f"How much do {primary_keyword} cost?",
            f"Are {primary_keyword} worth it?",
        ],
    )
