"""LangGraph workflow definition for SEO article generation."""

import logging
from typing import Optional

from langgraph.graph import END, StateGraph

from app.graph.edges import should_revise
from app.graph.nodes import (
    analyze_serp,
    build_final_output,
    generate_outline,
    validate_seo,
    write_content,
)
from app.models.state import ArticleState

logger = logging.getLogger(__name__)


def create_article_graph() -> StateGraph:
    """
    Create the LangGraph workflow for article generation.

    The workflow follows this flow:
    1. analyze_serp: Fetch and analyze search results
    2. generate_outline: Create article structure
    3. write_content: Generate full article
    4. validate_seo: Check SEO quality
       - If score < threshold: loop back to write_content
       - If score >= threshold or max revisions: continue
    5. build_final_output: Assemble complete response

    Returns:
        Compiled StateGraph ready for execution
    """
    # Create the workflow graph
    workflow = StateGraph(ArticleState)

    # Add nodes
    workflow.add_node("analyze_serp", analyze_serp)
    workflow.add_node("generate_outline", generate_outline)
    workflow.add_node("write_content", write_content)
    workflow.add_node("validate_seo", validate_seo)
    workflow.add_node("build_final_output", build_final_output)

    # Set entry point
    workflow.set_entry_point("analyze_serp")

    # Add linear edges
    workflow.add_edge("analyze_serp", "generate_outline")
    workflow.add_edge("generate_outline", "write_content")
    workflow.add_edge("write_content", "validate_seo")

    # Add conditional edge for revision loop
    workflow.add_conditional_edges(
        "validate_seo",
        should_revise,
        {
            "revise": "write_content",  # Loop back for revision
            "complete": "build_final_output",  # Continue to output
        },
    )

    # Final edge to END
    workflow.add_edge("build_final_output", END)

    return workflow


def compile_graph():
    """
    Create and compile the workflow graph.

    Returns:
        Compiled graph ready for invocation
    """
    workflow = create_article_graph()
    return workflow.compile()


async def run_article_generation(
    topic: str,
    target_word_count: int = 1500,
    language: str = "en",
    job_id: str = "",
) -> dict:
    """
    Run the complete article generation workflow.

    Args:
        topic: The article topic/primary keyword
        target_word_count: Target word count for the article
        language: Language code for the article
        job_id: Unique job identifier

    Returns:
        Final state with generated article
    """
    # Create initial state
    initial_state = ArticleState(
        topic=topic,
        target_word_count=target_word_count,
        language=language,
        job_id=job_id,
        revision_count=0,
        current_step="started",
    )

    # Compile graph (no checkpointer needed for in-memory mode)
    graph = compile_graph()

    logger.info(f"Starting article generation for topic: {topic}")

    # Run the workflow
    result = await graph.ainvoke(initial_state)

    logger.info(f"Article generation complete for: {topic}")

    return result
