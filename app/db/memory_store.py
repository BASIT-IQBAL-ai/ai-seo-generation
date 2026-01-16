"""In-memory storage for jobs (no database required)."""

import logging
from datetime import datetime
from typing import Optional
from uuid import UUID

logger = logging.getLogger(__name__)

# Global in-memory stores
_jobs_store: dict[str, dict] = {}


async def setup_database() -> None:
    """Initialize in-memory storage (no-op for memory store)."""
    logger.info("Using in-memory storage (no database)")


def get_checkpointer():
    """No checkpointer needed for in-memory mode."""
    return None


class JobRepository:
    """In-memory repository for job CRUD operations."""

    async def create(
        self,
        job_id: UUID,
        thread_id: str,
        topic: str,
        target_word_count: int = 1500,
        language: str = "en",
    ) -> dict:
        """Create a new job record."""
        job = {
            "id": job_id,
            "thread_id": thread_id,
            "topic": topic,
            "target_word_count": target_word_count,
            "language": language,
            "status": "pending",
            "current_step": None,
            "error_message": None,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "completed_at": None,
            "result": None,  # Store the final article result here
        }
        _jobs_store[str(job_id)] = job
        logger.info(f"Created job {job_id} in memory")
        return job

    async def get(self, job_id: UUID) -> Optional[dict]:
        """Get a job by ID."""
        return _jobs_store.get(str(job_id))

    async def get_by_thread_id(self, thread_id: str) -> Optional[dict]:
        """Get a job by thread ID."""
        for job in _jobs_store.values():
            if job["thread_id"] == thread_id:
                return job
        return None

    async def update_status(
        self,
        job_id: UUID,
        status: str,
        current_step: Optional[str] = None,
        error_message: Optional[str] = None,
        result: Optional[dict] = None,
    ) -> Optional[dict]:
        """Update job status and optionally store result."""
        job_key = str(job_id)
        if job_key not in _jobs_store:
            return None

        job = _jobs_store[job_key]
        job["status"] = status
        job["updated_at"] = datetime.utcnow()

        if current_step is not None:
            job["current_step"] = current_step

        if error_message is not None:
            job["error_message"] = error_message

        if result is not None:
            job["result"] = result

        if status in ("completed", "failed"):
            job["completed_at"] = datetime.utcnow()

        logger.info(f"Updated job {job_id} status to {status}")
        return job

    async def list(
        self,
        status: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict], int]:
        """List jobs with optional status filter."""
        jobs = list(_jobs_store.values())

        # Filter by status
        if status:
            jobs = [j for j in jobs if j["status"] == status]

        # Sort by created_at descending
        jobs.sort(key=lambda x: x["created_at"], reverse=True)

        total = len(jobs)

        # Apply pagination
        jobs = jobs[offset : offset + limit]

        return jobs, total


async def get_job_repository() -> JobRepository:
    """Get a job repository instance."""
    return JobRepository()


# For backward compatibility
async def get_pool():
    """No-op for memory storage."""
    return None


async def close_pool():
    """No-op for memory storage."""
    pass
