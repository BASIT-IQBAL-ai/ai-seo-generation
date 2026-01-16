"""LangGraph state definition for the article generation workflow."""

from typing import Optional, TypedDict


class ArticleState(TypedDict, total=False):
    """
    State that flows through the LangGraph workflow.

    Each node can read from and write to specific fields.
    The state is automatically checkpointed after each node.
    """

    # --- Input (set at start, immutable) ---
    topic: str
    target_word_count: int
    language: str
    job_id: str

    # --- SERP Analysis (set by analyze_serp node) ---
    serp_results: Optional[list[dict]]
    serp_analysis: Optional[dict]

    # --- Outline (set by generate_outline node) ---
    outline: Optional[dict]

    # --- Content (set by write_content node) ---
    content: Optional[str]

    # --- SEO Validation (set by validate_seo node) ---
    seo_score: Optional[float]
    seo_issues: Optional[list[dict]]
    revision_count: int

    # --- Final Output (set by build_final_output node) ---
    final_article: Optional[dict]

    # --- Metadata ---
    current_step: str
    error: Optional[str]


def create_initial_state(
    topic: str,
    target_word_count: int = 1500,
    language: str = "en",
    job_id: str = "",
) -> ArticleState:
    """Create the initial state for a new article generation job."""
    return ArticleState(
        topic=topic,
        target_word_count=target_word_count,
        language=language,
        job_id=job_id,
        serp_results=None,
        serp_analysis=None,
        outline=None,
        content=None,
        seo_score=None,
        seo_issues=None,
        revision_count=0,
        final_article=None,
        current_step="pending",
        error=None,
    )
