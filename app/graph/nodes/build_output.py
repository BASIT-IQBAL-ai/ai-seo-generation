"""Final output assembly node for the article generation workflow."""

import logging
import re
from typing import Any

from pydantic import BaseModel, Field

from app.config import get_settings
from app.models.domain import (
    ExternalReference,
    FAQ,
    InternalLink,
    KeywordAnalysis,
    SEOScore,
)
from app.models.responses import GeneratedArticle
from app.models.state import ArticleState
from app.services.llm_service import LLMService, MockLLMService

logger = logging.getLogger(__name__)


class LinkingSuggestions(BaseModel):
    """LLM response for linking suggestions."""

    internal_links: list[dict] = Field(
        default_factory=list,
        description="Internal link suggestions with anchor_text, suggested_target, placement_context",
    )
    external_references: list[dict] = Field(
        default_factory=list,
        description="External references with url, title, source_type, citation_context",
    )


async def build_final_output(state: ArticleState) -> dict[str, Any]:
    """
    Assemble the final article output with all metadata.

    This node:
    1. Compiles the article content and metadata
    2. Generates internal link suggestions
    3. Identifies external reference opportunities
    4. Extracts FAQ section
    5. Calculates final keyword analysis

    Args:
        state: Current workflow state with all generated data

    Returns:
        Updated state fields: final_article, current_step
    """
    content = state.get("content", "")
    outline = state.get("outline", {})
    serp_analysis = state.get("serp_analysis", {})
    seo_issues = state.get("seo_issues", [])
    seo_score_value = state.get("seo_score", 0)

    logger.info("Building final output")

    if not content:
        return {
            "error": "No content available for output",
            "current_step": "output_build_failed",
        }

    try:
        # Extract title from content
        title = outline.get("title", "")
        h1_match = re.search(r"<h1[^>]*>(.*?)</h1>", content, re.IGNORECASE | re.DOTALL)
        if h1_match:
            title = re.sub(r"<[^>]+>", "", h1_match.group(1)).strip()

        # Get meta description
        meta_description = outline.get("meta_description", "")

        # Calculate keyword analysis
        keyword_analysis = _calculate_keyword_analysis(
            content, serp_analysis.get("primary_keyword", ""), serp_analysis.get("secondary_keywords", [])
        )

        # Generate linking suggestions
        internal_links, external_refs = await _generate_linking_suggestions(
            content, serp_analysis
        )

        # Extract FAQ section from content
        faq_section = _extract_faq_section(content)

        # Build SEO score object
        seo_score = SEOScore(
            overall=seo_score_value,
            keyword_score=seo_score_value,  # Simplified for now
            structure_score=seo_score_value,
            readability_score=seo_score_value,
            meta_score=seo_score_value,
        )

        # Calculate word count
        text_only = re.sub(r"<[^>]+>", "", content)
        word_count = len(text_only.split())

        # Build final article
        final_article = GeneratedArticle(
            title=title,
            meta_description=meta_description,
            content=content,
            keyword_analysis=keyword_analysis,
            internal_links=internal_links,
            external_references=external_refs,
            faq_section=faq_section,
            seo_score=seo_score,
            word_count=word_count,
        )

        logger.info(f"Final output built: {word_count} words, score {seo_score_value}")

        return {
            "final_article": final_article.model_dump(),
            "current_step": "completed",
        }

    except Exception as e:
        logger.error(f"Output build failed: {e}")
        return {
            "error": f"Output build failed: {str(e)}",
            "current_step": "output_build_failed",
        }


def _calculate_keyword_analysis(
    content: str, primary_keyword: str, secondary_keywords: list[str]
) -> KeywordAnalysis:
    """Calculate keyword usage statistics."""
    content_lower = content.lower()
    text_only = re.sub(r"<[^>]+>", "", content_lower)
    word_count = len(text_only.split())

    # Count primary keyword occurrences
    keyword_lower = primary_keyword.lower()
    occurrences = text_only.count(keyword_lower)

    # Calculate density
    keyword_words = len(keyword_lower.split())
    density = (occurrences * keyword_words / word_count) * 100 if word_count > 0 else 0

    # Find used secondary keywords
    used_secondary = [
        kw for kw in secondary_keywords if kw.lower() in text_only
    ][:10]

    return KeywordAnalysis(
        primary_keyword=primary_keyword,
        secondary_keywords=used_secondary,
        keyword_density=round(density, 2),
        keyword_occurrences=occurrences,
    )


async def _generate_linking_suggestions(
    content: str, serp_analysis: dict
) -> tuple[list[InternalLink], list[ExternalReference]]:
    """Generate internal and external link suggestions."""
    settings = get_settings()
    primary_keyword = serp_analysis.get("primary_keyword", "")
    secondary_keywords = serp_analysis.get("secondary_keywords", [])

    # Use mock suggestions if no API key
    if settings.openai_api_key.startswith("sk-your"):
        return _create_mock_links(primary_keyword, secondary_keywords)

    try:
        llm_service = LLMService(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        )

        prompt = f"""Analyze this article and suggest linking opportunities:

Content (first 2000 chars): {content[:2000]}...

Primary keyword: {primary_keyword}
Related keywords: {', '.join(secondary_keywords[:10])}

Provide:
1. 3-5 internal link suggestions (anchor text + suggested target page topic)
2. 2-4 external reference suggestions (authoritative sources to cite)

Format as JSON with internal_links and external_references arrays."""

        response = await llm_service.generate_structured(
            prompt=prompt,
            response_model=LinkingSuggestions,
        )

        internal_links = [
            InternalLink(
                anchor_text=link.get("anchor_text", ""),
                suggested_target=link.get("suggested_target", ""),
                placement_context=link.get("placement_context", ""),
            )
            for link in response.internal_links[:5]
        ]

        external_refs = [
            ExternalReference(
                url=ref.get("url", ""),
                title=ref.get("title", ""),
                source_type=ref.get("source_type", "article"),
                citation_context=ref.get("citation_context", ""),
            )
            for ref in response.external_references[:4]
        ]

        return internal_links, external_refs

    except Exception as e:
        logger.warning(f"Failed to generate linking suggestions: {e}")
        return _create_mock_links(primary_keyword, secondary_keywords)


def _create_mock_links(
    primary_keyword: str, secondary_keywords: list[str]
) -> tuple[list[InternalLink], list[ExternalReference]]:
    """Create mock linking suggestions."""
    internal_links = [
        InternalLink(
            anchor_text=f"learn more about {primary_keyword}",
            suggested_target=f"/guides/{primary_keyword.replace(' ', '-').lower()}",
            placement_context="In the introduction section",
        ),
        InternalLink(
            anchor_text="best practices guide",
            suggested_target="/resources/best-practices",
            placement_context="When discussing implementation tips",
        ),
        InternalLink(
            anchor_text="comparison chart",
            suggested_target="/tools/comparison",
            placement_context="In the 'How to Choose' section",
        ),
    ]

    if secondary_keywords:
        internal_links.append(
            InternalLink(
                anchor_text=secondary_keywords[0] if secondary_keywords else "related tools",
                suggested_target=f"/topics/{secondary_keywords[0].replace(' ', '-').lower()}" if secondary_keywords else "/topics",
                placement_context="In related topics section",
            )
        )

    external_refs = [
        ExternalReference(
            url="https://www.gartner.com/en/research",
            title="Gartner Research Report",
            source_type="industry_report",
            citation_context="When citing market statistics or trends",
        ),
        ExternalReference(
            url="https://hbr.org/",
            title="Harvard Business Review",
            source_type="publication",
            citation_context="When discussing business strategy or management approaches",
        ),
        ExternalReference(
            url="https://www.mckinsey.com/insights",
            title="McKinsey Insights",
            source_type="consulting_report",
            citation_context="For data on enterprise adoption and ROI statistics",
        ),
    ]

    return internal_links[:5], external_refs[:4]


def _extract_faq_section(content: str) -> list[FAQ]:
    """Extract FAQ questions and answers from content."""
    faqs = []

    # Look for Q: and A: patterns
    qa_pattern = re.findall(
        r"(?:Q:|<h3[^>]*>Q:?\s*)(.*?)(?:</h3>|$).*?(?:A:|<p[^>]*><strong>A:?\s*</strong>)(.*?)(?:</p>|$)",
        content,
        re.IGNORECASE | re.DOTALL,
    )

    for question, answer in qa_pattern[:10]:
        # Clean up HTML
        q_clean = re.sub(r"<[^>]+>", "", question).strip()
        a_clean = re.sub(r"<[^>]+>", "", answer).strip()

        if q_clean and a_clean:
            faqs.append(FAQ(question=q_clean, answer=a_clean))

    # If no Q:/A: format found, look for questions in H3 tags
    if not faqs:
        h3_pattern = re.findall(
            r"<h3[^>]*>(.*?)</h3>\s*<p>(.*?)</p>",
            content,
            re.IGNORECASE | re.DOTALL,
        )

        for heading, paragraph in h3_pattern[:10]:
            heading_clean = re.sub(r"<[^>]+>", "", heading).strip()
            if "?" in heading_clean:
                answer_clean = re.sub(r"<[^>]+>", "", paragraph).strip()
                faqs.append(FAQ(question=heading_clean, answer=answer_clean))

    return faqs[:5]
