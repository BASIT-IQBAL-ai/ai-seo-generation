"""Content writing node for the article generation workflow."""

import logging
from typing import Any

from app.config import get_settings
from app.models.state import ArticleState
from app.services.llm_service import LLMService, MockLLMService

logger = logging.getLogger(__name__)


async def write_content(state: ArticleState) -> dict[str, Any]:
    """
    Generate the full article content based on the outline.

    This node:
    1. Takes the approved outline
    2. Generates full article content section by section
    3. Incorporates SEO feedback from previous validation (if revision)
    4. Ensures proper keyword usage and natural language

    Args:
        state: Current workflow state with outline (and possibly seo_issues)

    Returns:
        Updated state fields: content, revision_count, current_step
    """
    outline = state.get("outline", {})
    serp_analysis = state.get("serp_analysis", {})
    target_word_count = state.get("target_word_count", 1500)
    seo_issues = state.get("seo_issues", [])
    revision_count = state.get("revision_count", 0)
    topic = state["topic"]

    logger.info(
        f"Writing content for: {topic} (revision {revision_count})"
    )

    if not outline:
        return {
            "error": "No outline available",
            "current_step": "content_writing_failed",
        }

    try:
        settings = get_settings()

        # Use mock service if API key is placeholder
        if settings.openai_api_key.startswith("sk-your"):
            logger.info("Using mock LLM service (no API key configured)")
            content = _create_mock_content(outline, serp_analysis, target_word_count)
        else:
            llm_service = LLMService(
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                temperature=0.7,
            )

            prompt = _build_content_prompt(
                outline, serp_analysis, target_word_count, seo_issues
            )
            content = await llm_service.generate_long_content(
                prompt=prompt,
                system_prompt=_get_system_prompt(),
                target_words=target_word_count,
            )

        word_count = len(content.split())
        logger.info(f"Content generated: {word_count} words")

        return {
            "content": content,
            "revision_count": revision_count + 1,
            "current_step": "content_writing_complete",
        }

    except Exception as e:
        logger.error(f"Content writing failed: {e}")
        return {
            "error": f"Content writing failed: {str(e)}",
            "current_step": "content_writing_failed",
        }


def _get_system_prompt() -> str:
    """Get the system prompt for content writing."""
    return """You are an expert SEO content writer who creates engaging, 
high-quality articles. Your writing:

1. Sounds natural and human - never robotic or keyword-stuffed
2. Provides genuine value to readers
3. Uses the primary keyword in the first 100 words
4. Includes secondary keywords naturally throughout
5. Uses proper HTML heading tags (h1, h2, h3)
6. Creates scannable content with varied sentence lengths
7. Includes specific examples and actionable advice
8. Maintains a conversational yet authoritative tone

Write content that ranks well AND keeps readers engaged."""


def _build_content_prompt(
    outline: dict,
    serp_analysis: dict,
    target_word_count: int,
    seo_issues: list[dict],
) -> str:
    """Build the prompt for content generation."""
    sections_text = ""
    for section in outline.get("sections", []):
        level = section.get("level", 2)
        tag = f"h{level}"
        title = section.get("title", "")
        points = section.get("key_points", [])
        target = section.get("target_words", 200)

        sections_text += f"\n<{tag}>{title}</{tag}>\n"
        sections_text += f"Key points: {', '.join(points)}\n"
        sections_text += f"Target: ~{target} words\n"

    revision_guidance = ""
    if seo_issues:
        revision_guidance = "\n## SEO Issues to Fix in This Revision\n"
        for issue in seo_issues:
            if isinstance(issue, dict):
                revision_guidance += f"- {issue.get('message', '')}: {issue.get('suggestion', '')}\n"

    return f"""Write a complete, publish-ready article following this outline:

## Article Details

**Title:** {outline.get('title', '')}
**Meta Description:** {outline.get('meta_description', '')}
**Target Word Count:** {target_word_count} words

## Keywords

**Primary Keyword:** {serp_analysis.get('primary_keyword', '')}
**Secondary Keywords:** {', '.join(serp_analysis.get('secondary_keywords', [])[:10])}

## Article Structure

{sections_text}

## FAQ Section

Answer these questions at the end:
{chr(10).join(f'- {q}' for q in outline.get('faq_questions', [])[:5])}
{revision_guidance}

## Writing Guidelines

1. Start with the H1 title using an <h1> tag
2. Use <h2> and <h3> tags for section headings
3. Include the primary keyword in the first paragraph
4. Write in a natural, engaging tone
5. Add specific examples and actionable tips
6. End with a clear conclusion and call to action
7. Format the FAQ section with Q: and A: labels

Write the complete article now:"""


def _create_mock_content(
    outline: dict,
    serp_analysis: dict,
    target_word_count: int,
) -> str:
    """Create realistic mock content for testing."""
    title = outline.get("title", "Article Title")
    primary_keyword = serp_analysis.get("primary_keyword", "topic")
    sections = outline.get("sections", [])
    faq_questions = outline.get("faq_questions", [])

    content = f"""<h1>{title}</h1>

<p>In today's fast-paced digital world, finding the right {primary_keyword} can make all the difference for your success. Whether you're a seasoned professional or just getting started, understanding what makes {primary_keyword} effective is crucial for achieving your goals.</p>

<p>This comprehensive guide will walk you through everything you need to know about {primary_keyword}, from basic concepts to advanced strategies that industry leaders use to stay ahead of the competition.</p>

"""

    for section in sections[1:]:  # Skip H1 as we already have it
        level = section.get("level", 2)
        section_title = section.get("title", "Section")
        key_points = section.get("key_points", [])

        content += f"<h{level}>{section_title}</h{level}>\n\n"

        content += f"<p>When it comes to {section_title.lower()}, there are several important factors to consider. Understanding these elements will help you make informed decisions and maximize your results.</p>\n\n"

        if key_points:
            content += "<ul>\n"
            for point in key_points:
                content += f"<li><strong>{point}:</strong> This is an essential aspect that deserves careful attention. Many professionals overlook this, but it can significantly impact your outcomes.</li>\n"
            content += "</ul>\n\n"

        content += f"<p>By focusing on these key areas, you'll be well-positioned to leverage {primary_keyword} effectively in your workflow.</p>\n\n"

    # Add FAQ section
    if faq_questions:
        content += "<h2>Frequently Asked Questions</h2>\n\n"
        for i, question in enumerate(faq_questions[:5], 1):
            content += f"<h3>Q: {question}</h3>\n"
            content += f"<p><strong>A:</strong> This is a great question that many people ask. The answer depends on your specific situation, but generally speaking, {primary_keyword} can provide significant value when implemented correctly. Consider your unique requirements and budget when making this decision.</p>\n\n"

    # Add conclusion
    content += f"""<h2>Conclusion</h2>

<p>Choosing the right {primary_keyword} is a critical decision that can impact your productivity and success. By following the guidelines and best practices outlined in this article, you'll be well-equipped to make an informed choice.</p>

<p>Remember to evaluate your specific needs, consider your budget, and don't hesitate to try multiple options before settling on the perfect solution. The right {primary_keyword} can transform your workflow and help you achieve your goals more efficiently.</p>

<p>Ready to get started? Take the first step today by evaluating your current situation and identifying areas where {primary_keyword} could make the biggest impact.</p>
"""

    return content
