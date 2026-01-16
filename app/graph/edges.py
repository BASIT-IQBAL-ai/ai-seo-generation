"""Conditional edge logic for the LangGraph workflow."""

from typing import Literal

from app.config import get_settings
from app.models.state import ArticleState


def should_revise(state: ArticleState) -> Literal["revise", "complete"]:
    """
    Determine if the content needs revision based on SEO score.

    Routes to:
    - "revise": If SEO score is below threshold AND revisions < max
    - "complete": If SEO score meets threshold OR max revisions reached

    Args:
        state: Current workflow state

    Returns:
        Routing decision: "revise" or "complete"
    """
    settings = get_settings()
    seo_score = state.get("seo_score", 0)
    revision_count = state.get("revision_count", 0)

    # Check if we've hit max revisions
    if revision_count >= settings.max_revisions:
        return "complete"

    # Check if quality threshold is met
    if seo_score >= settings.seo_score_threshold:
        return "complete"

    return "revise"


def should_continue(state: ArticleState) -> Literal["continue", "error"]:
    """
    Check if the workflow should continue or handle an error.

    Routes to:
    - "continue": If no error in state
    - "error": If error exists in state

    Args:
        state: Current workflow state

    Returns:
        Routing decision: "continue" or "error"
    """
    if state.get("error"):
        return "error"
    return "continue"
