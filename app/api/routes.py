"""API routes for the SEO Article Generator."""

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query

from app.db import get_job_repository
from app.graph.workflow import run_article_generation
from app.models.requests import ArticleRequest
from app.models.responses import (
    ArticleResponse,
    GeneratedArticle,
    HealthResponse,
    JobListItem,
    JobListResponse,
    JobResponse,
    JobStatus,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["articles"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Check service health."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.utcnow(),
    )


@router.post("/articles", response_model=JobResponse)
async def create_article(
    request: ArticleRequest,
    background_tasks: BackgroundTasks,
):
    """
    Create a new article generation job.

    The job runs asynchronously in the background. Use the returned
    job_id to poll for status and retrieve the result.
    """
    job_id = uuid4()
    thread_id = str(job_id)

    logger.info(f"Creating article job {job_id} for topic: {request.topic}")

    try:
        # Create job record in memory store
        repo = await get_job_repository()
        await repo.create(
            job_id=job_id,
            thread_id=thread_id,
            topic=request.topic,
            target_word_count=request.target_word_count,
            language=request.language,
        )

        # Schedule background task
        background_tasks.add_task(
            _run_generation_task,
            job_id=job_id,
            thread_id=thread_id,
            topic=request.topic,
            target_word_count=request.target_word_count,
            language=request.language,
        )

        return JobResponse(
            job_id=str(job_id),
            status=JobStatus.RUNNING,
            message="Article generation started",
            current_step="analyze_serp",
            created_at=datetime.utcnow(),
        )

    except Exception as e:
        logger.error(f"Failed to create job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/articles/{job_id}", response_model=ArticleResponse)
async def get_article(job_id: UUID):
    """
    Get the status and result of an article generation job.

    Returns the full article if the job is completed, otherwise
    returns the current status.
    """
    try:
        repo = await get_job_repository()
        job = await repo.get(job_id)

        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        # Get article from job result if completed
        article = None
        if job["status"] == "completed" and job.get("result"):
            try:
                final_article = job["result"].get("final_article")
                if final_article:
                    article = GeneratedArticle(**final_article)
            except Exception as e:
                logger.warning(f"Could not parse article: {e}")

        return ArticleResponse(
            job_id=str(job["id"]),
            status=JobStatus(job["status"]),
            topic=job["topic"],
            article=article,
            error=job.get("error_message"),
            created_at=job["created_at"],
            completed_at=job.get("completed_at"),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get job {job_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/articles/{job_id}/resume", response_model=JobResponse)
async def resume_article(
    job_id: UUID,
    background_tasks: BackgroundTasks,
):
    """
    Resume a failed article generation job.

    Note: In-memory mode does not support true resume - this will restart the job.
    """
    try:
        repo = await get_job_repository()
        job = await repo.get(job_id)

        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        if job["status"] not in ("failed", "pending"):
            raise HTTPException(
                status_code=400,
                detail=f"Cannot resume job with status: {job['status']}",
            )

        # Update status to running
        await repo.update_status(job_id, "running", current_step="restarting")

        # Schedule restart task (in-memory mode restarts from beginning)
        background_tasks.add_task(
            _run_generation_task,
            job_id=job_id,
            thread_id=job["thread_id"],
            topic=job["topic"],
            target_word_count=job["target_word_count"],
            language=job["language"],
        )

        return JobResponse(
            job_id=str(job_id),
            status=JobStatus.RUNNING,
            message="Job restarted",
            current_step="analyze_serp",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to resume job {job_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/articles", response_model=JobListResponse)
async def list_articles(
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(20, ge=1, le=100, description="Max results"),
    offset: int = Query(0, ge=0, description="Skip results"),
):
    """
    List article generation jobs with optional filtering.
    """
    try:
        repo = await get_job_repository()
        jobs, total = await repo.list(status=status, limit=limit, offset=offset)

        items = [
            JobListItem(
                job_id=str(job["id"]),
                topic=job["topic"],
                status=JobStatus(job["status"]),
                current_step=job.get("current_step"),
                created_at=job["created_at"],
                completed_at=job.get("completed_at"),
            )
            for job in jobs
        ]

        return JobListResponse(
            jobs=items,
            total=total,
            limit=limit,
            offset=offset,
        )

    except Exception as e:
        logger.error(f"Failed to list jobs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def _run_generation_task(
    job_id: UUID,
    thread_id: str,
    topic: str,
    target_word_count: int,
    language: str,
):
    """Background task to run article generation."""
    repo = await get_job_repository()

    try:
        # Update status to running
        await repo.update_status(job_id, "running", current_step="analyze_serp")

        # Run the workflow (no checkpointer needed)
        result = await run_article_generation(
            topic=topic,
            target_word_count=target_word_count,
            language=language,
            job_id=thread_id,
        )

        # Check for errors in result
        if result.get("error"):
            await repo.update_status(
                job_id,
                "failed",
                current_step=result.get("current_step", "unknown"),
                error_message=result["error"],
            )
        else:
            # Store the result in the job
            await repo.update_status(
                job_id,
                "completed",
                current_step="completed",
                result=result,
            )

        logger.info(f"Job {job_id} completed")

    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}")
        await repo.update_status(
            job_id,
            "failed",
            error_message=str(e),
        )
