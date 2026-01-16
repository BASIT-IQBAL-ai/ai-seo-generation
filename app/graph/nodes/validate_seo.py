"""SEO validation node for the article generation workflow."""

import logging
import re
from typing import Any

from pydantic import BaseModel, Field

from app.config import get_settings
from app.models.domain import SEOIssue, SEOScore
from app.models.state import ArticleState
from app.services.llm_service import LLMService, MockLLMService

logger = logging.getLogger(__name__)


class ReadabilityAnalysis(BaseModel):
    """LLM response for readability analysis."""

    score: float = Field(..., ge=0, le=100, description="Readability score 0-100")
    issues: list[str] = Field(default_factory=list, description="Readability issues found")
    suggestions: list[str] = Field(default_factory=list, description="Improvement suggestions")


async def validate_seo(state: ArticleState) -> dict[str, Any]:
    """
    Validate the article against SEO best practices.

    This node:
    1. Checks keyword usage and density
    2. Validates heading structure
    3. Analyzes meta description
    4. Calculates readability scores
    5. Identifies issues and provides suggestions

    Args:
        state: Current workflow state with content and outline

    Returns:
        Updated state fields: seo_score, seo_issues, current_step
    """
    content = state.get("content", "")
    outline = state.get("outline", {})
    serp_analysis = state.get("serp_analysis", {})

    logger.info("Validating SEO quality")

    if not content:
        return {
            "error": "No content available for validation",
            "current_step": "seo_validation_failed",
        }

    try:
        issues: list[SEOIssue] = []

        # 1. Validate keyword usage
        keyword_score, keyword_issues = _validate_keywords(
            content, serp_analysis.get("primary_keyword", "")
        )
        issues.extend(keyword_issues)

        # 2. Validate heading structure
        structure_score, structure_issues = _validate_structure(content)
        issues.extend(structure_issues)

        # 3. Validate meta description
        meta_score, meta_issues = _validate_meta(
            outline.get("meta_description", "")
        )
        issues.extend(meta_issues)

        # 4. Calculate readability (using LLM or heuristics)
        readability_score = await _calculate_readability(content)

        # 5. Calculate overall score (weighted average)
        overall_score = (
            keyword_score * 0.3
            + structure_score * 0.25
            + meta_score * 0.15
            + readability_score * 0.3
        )

        seo_score = SEOScore(
            overall=round(overall_score, 1),
            keyword_score=round(keyword_score, 1),
            structure_score=round(structure_score, 1),
            readability_score=round(readability_score, 1),
            meta_score=round(meta_score, 1),
        )

        logger.info(f"SEO validation complete: overall score {overall_score:.1f}")

        return {
            "seo_score": overall_score,
            "seo_issues": [issue.model_dump() for issue in issues],
            "current_step": "seo_validation_complete",
        }

    except Exception as e:
        logger.error(f"SEO validation failed: {e}")
        return {
            "error": f"SEO validation failed: {str(e)}",
            "current_step": "seo_validation_failed",
        }


def _validate_keywords(
    content: str, primary_keyword: str
) -> tuple[float, list[SEOIssue]]:
    """Validate keyword usage and density."""
    issues = []
    score = 100.0

    if not primary_keyword:
        return 50.0, issues

    content_lower = content.lower()
    keyword_lower = primary_keyword.lower()

    # Count keyword occurrences
    occurrences = content_lower.count(keyword_lower)
    word_count = len(content.split())

    # Calculate density
    keyword_words = len(keyword_lower.split())
    density = (occurrences * keyword_words / word_count) * 100 if word_count > 0 else 0

    # Check keyword in first 100 words
    first_100_words = " ".join(content.split()[:100]).lower()
    if keyword_lower not in first_100_words:
        issues.append(
            SEOIssue(
                category="keyword",
                severity="warning",
                message="Primary keyword not found in first 100 words",
                suggestion=f"Add '{primary_keyword}' to the introduction",
            )
        )
        score -= 15

    # Check keyword density (ideal: 1-2%)
    if density < 0.5:
        issues.append(
            SEOIssue(
                category="keyword",
                severity="warning",
                message=f"Keyword density too low ({density:.2f}%)",
                suggestion="Increase natural usage of the primary keyword",
            )
        )
        score -= 10
    elif density > 3.0:
        issues.append(
            SEOIssue(
                category="keyword",
                severity="error",
                message=f"Keyword density too high ({density:.2f}%) - keyword stuffing",
                suggestion="Reduce keyword usage to avoid appearing spammy",
            )
        )
        score -= 25

    # Check keyword in H1
    h1_match = re.search(r"<h1[^>]*>(.*?)</h1>", content, re.IGNORECASE | re.DOTALL)
    if h1_match:
        h1_content = h1_match.group(1).lower()
        if keyword_lower not in h1_content:
            issues.append(
                SEOIssue(
                    category="keyword",
                    severity="warning",
                    message="Primary keyword not in H1 title",
                    suggestion=f"Include '{primary_keyword}' in the main title",
                )
            )
            score -= 10

    return max(0, score), issues


def _validate_structure(content: str) -> tuple[float, list[SEOIssue]]:
    """Validate heading structure."""
    issues = []
    score = 100.0

    # Count headings
    h1_count = len(re.findall(r"<h1[^>]*>", content, re.IGNORECASE))
    h2_count = len(re.findall(r"<h2[^>]*>", content, re.IGNORECASE))
    h3_count = len(re.findall(r"<h3[^>]*>", content, re.IGNORECASE))

    # Check for single H1
    if h1_count == 0:
        issues.append(
            SEOIssue(
                category="structure",
                severity="error",
                message="No H1 heading found",
                suggestion="Add an H1 heading at the beginning of the article",
            )
        )
        score -= 25
    elif h1_count > 1:
        issues.append(
            SEOIssue(
                category="structure",
                severity="warning",
                message=f"Multiple H1 headings found ({h1_count})",
                suggestion="Use only one H1 heading per page",
            )
        )
        score -= 15

    # Check for H2 sections
    if h2_count < 3:
        issues.append(
            SEOIssue(
                category="structure",
                severity="warning",
                message=f"Too few H2 sections ({h2_count})",
                suggestion="Add more H2 sections to improve content structure",
            )
        )
        score -= 10

    # Check heading hierarchy (H3 should follow H2)
    heading_pattern = re.findall(r"<h([1-3])[^>]*>", content, re.IGNORECASE)
    prev_level = 0
    for level_str in heading_pattern:
        level = int(level_str)
        if level > prev_level + 1 and prev_level != 0:
            issues.append(
                SEOIssue(
                    category="structure",
                    severity="info",
                    message="Heading hierarchy skip detected",
                    suggestion="Ensure headings follow proper hierarchy (H1 -> H2 -> H3)",
                )
            )
            score -= 5
            break
        prev_level = level

    # Check word count distribution (rough check)
    word_count = len(content.split())
    if word_count < 500:
        issues.append(
            SEOIssue(
                category="structure",
                severity="warning",
                message=f"Content too short ({word_count} words)",
                suggestion="Expand content to at least 500 words",
            )
        )
        score -= 20

    return max(0, score), issues


def _validate_meta(meta_description: str) -> tuple[float, list[SEOIssue]]:
    """Validate meta description."""
    issues = []
    score = 100.0

    if not meta_description:
        issues.append(
            SEOIssue(
                category="meta",
                severity="error",
                message="No meta description provided",
                suggestion="Add a compelling meta description",
            )
        )
        return 0.0, issues

    length = len(meta_description)

    if length < 120:
        issues.append(
            SEOIssue(
                category="meta",
                severity="warning",
                message=f"Meta description too short ({length} chars)",
                suggestion="Expand to 150-160 characters for better SERP display",
            )
        )
        score -= 15
    elif length > 160:
        issues.append(
            SEOIssue(
                category="meta",
                severity="warning",
                message=f"Meta description too long ({length} chars)",
                suggestion="Shorten to 150-160 characters to avoid truncation",
            )
        )
        score -= 10

    return max(0, score), issues


async def _calculate_readability(content: str) -> float:
    """Calculate readability score using heuristics."""
    # Strip HTML tags for analysis
    text = re.sub(r"<[^>]+>", "", content)
    text = re.sub(r"\s+", " ", text).strip()

    if not text:
        return 50.0

    # Simple readability heuristics
    sentences = re.split(r"[.!?]+", text)
    sentences = [s.strip() for s in sentences if s.strip()]
    words = text.split()
    word_count = len(words)
    sentence_count = len(sentences)

    if sentence_count == 0 or word_count == 0:
        return 50.0

    # Average sentence length
    avg_sentence_length = word_count / sentence_count

    # Average word length
    avg_word_length = sum(len(w) for w in words) / word_count

    # Simplified Flesch-like score
    # Lower sentence length and word length = higher readability
    score = 100 - (avg_sentence_length * 1.5) - (avg_word_length * 5)
    score = max(0, min(100, score + 50))  # Normalize to 0-100

    return score
