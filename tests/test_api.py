"""Tests for API endpoints."""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient


class TestHealthEndpoint:
    """Tests for the health check endpoint."""

    def test_health_check(self, test_client: TestClient):
        """Test health check returns healthy status."""
        response = test_client.get("/api/v1/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data


class TestCreateArticleEndpoint:
    """Tests for the POST /articles endpoint."""

    def test_create_article_success(self, test_client: TestClient):
        """Test creating a new article job."""
        # Mock the database and background task
        with patch("app.api.routes.get_job_repository") as mock_repo, \
             patch("app.api.routes.get_checkpointer") as mock_checkpointer:
            
            mock_repo.return_value = AsyncMock(
                create=AsyncMock(return_value={
                    "id": uuid4(),
                    "thread_id": "test-thread",
                    "topic": "test topic",
                    "status": "pending",
                    "created_at": "2025-01-01T00:00:00",
                })
            )

            response = test_client.post(
                "/api/v1/articles",
                json={
                    "topic": "best productivity tools for remote teams",
                    "target_word_count": 1500,
                    "language": "en",
                },
            )

        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "running"
        assert "message" in data

    def test_create_article_validation_error(self, test_client: TestClient):
        """Test validation error for invalid input."""
        response = test_client.post(
            "/api/v1/articles",
            json={
                "topic": "ab",  # Too short
                "target_word_count": 100,  # Below minimum
            },
        )

        assert response.status_code == 422  # Validation error

    def test_create_article_missing_topic(self, test_client: TestClient):
        """Test error when topic is missing."""
        response = test_client.post(
            "/api/v1/articles",
            json={
                "target_word_count": 1500,
            },
        )

        assert response.status_code == 422


class TestGetArticleEndpoint:
    """Tests for the GET /articles/{job_id} endpoint."""

    def test_get_article_not_found(self, test_client: TestClient):
        """Test 404 for non-existent job."""
        with patch("app.api.routes.get_job_repository") as mock_repo:
            mock_repo.return_value = AsyncMock(
                get=AsyncMock(return_value=None)
            )

            job_id = uuid4()
            response = test_client.get(f"/api/v1/articles/{job_id}")

        assert response.status_code == 404

    def test_get_article_pending(self, test_client: TestClient):
        """Test getting a pending job."""
        job_id = uuid4()

        with patch("app.api.routes.get_job_repository") as mock_repo:
            mock_repo.return_value = AsyncMock(
                get=AsyncMock(return_value={
                    "id": job_id,
                    "thread_id": "test-thread",
                    "topic": "test topic",
                    "status": "running",
                    "current_step": "analyze_serp",
                    "created_at": "2025-01-01T00:00:00",
                    "completed_at": None,
                    "error_message": None,
                })
            )

            response = test_client.get(f"/api/v1/articles/{job_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
        assert data["article"] is None

    def test_get_article_completed(self, test_client: TestClient):
        """Test getting a completed job with article."""
        job_id = uuid4()

        with patch("app.api.routes.get_job_repository") as mock_repo, \
             patch("app.api.routes.get_checkpointer") as mock_checkpointer, \
             patch("app.api.routes.get_job_state") as mock_state:

            mock_repo.return_value = AsyncMock(
                get=AsyncMock(return_value={
                    "id": job_id,
                    "thread_id": "test-thread",
                    "topic": "test topic",
                    "status": "completed",
                    "current_step": "completed",
                    "created_at": "2025-01-01T00:00:00",
                    "completed_at": "2025-01-01T00:05:00",
                    "error_message": None,
                })
            )

            mock_state.return_value = {
                "final_article": {
                    "title": "Test Article",
                    "meta_description": "Test description for the article",
                    "content": "<h1>Test</h1><p>Content</p>",
                    "keyword_analysis": {
                        "primary_keyword": "test",
                        "secondary_keywords": [],
                        "keyword_density": 1.5,
                        "keyword_occurrences": 5,
                    },
                    "internal_links": [],
                    "external_references": [],
                    "faq_section": [],
                    "seo_score": {
                        "overall": 80,
                        "keyword_score": 80,
                        "structure_score": 80,
                        "readability_score": 80,
                        "meta_score": 80,
                    },
                    "word_count": 500,
                }
            }

            response = test_client.get(f"/api/v1/articles/{job_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert data["article"] is not None
        assert data["article"]["title"] == "Test Article"


class TestResumeArticleEndpoint:
    """Tests for the POST /articles/{job_id}/resume endpoint."""

    def test_resume_failed_job(self, test_client: TestClient):
        """Test resuming a failed job."""
        job_id = uuid4()

        with patch("app.api.routes.get_job_repository") as mock_repo:
            mock_repo.return_value = AsyncMock(
                get=AsyncMock(return_value={
                    "id": job_id,
                    "thread_id": "test-thread",
                    "topic": "test topic",
                    "status": "failed",
                    "current_step": "content_writing",
                    "created_at": "2025-01-01T00:00:00",
                    "error_message": "API timeout",
                }),
                update_status=AsyncMock(return_value={
                    "id": job_id,
                    "status": "running",
                }),
            )

            response = test_client.post(f"/api/v1/articles/{job_id}/resume")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
        assert data["message"] == "Job resumed"

    def test_resume_completed_job_fails(self, test_client: TestClient):
        """Test that resuming a completed job fails."""
        job_id = uuid4()

        with patch("app.api.routes.get_job_repository") as mock_repo:
            mock_repo.return_value = AsyncMock(
                get=AsyncMock(return_value={
                    "id": job_id,
                    "thread_id": "test-thread",
                    "topic": "test topic",
                    "status": "completed",
                    "created_at": "2025-01-01T00:00:00",
                })
            )

            response = test_client.post(f"/api/v1/articles/{job_id}/resume")

        assert response.status_code == 400


class TestListArticlesEndpoint:
    """Tests for the GET /articles endpoint."""

    def test_list_articles(self, test_client: TestClient):
        """Test listing articles."""
        with patch("app.api.routes.get_job_repository") as mock_repo:
            mock_repo.return_value = AsyncMock(
                list=AsyncMock(return_value=([
                    {
                        "id": uuid4(),
                        "thread_id": "thread-1",
                        "topic": "Topic 1",
                        "status": "completed",
                        "current_step": "completed",
                        "created_at": "2025-01-01T00:00:00",
                        "completed_at": "2025-01-01T00:05:00",
                    },
                    {
                        "id": uuid4(),
                        "thread_id": "thread-2",
                        "topic": "Topic 2",
                        "status": "running",
                        "current_step": "write_content",
                        "created_at": "2025-01-01T00:10:00",
                        "completed_at": None,
                    },
                ], 2))
            )

            response = test_client.get("/api/v1/articles")

        assert response.status_code == 200
        data = response.json()
        assert len(data["jobs"]) == 2
        assert data["total"] == 2

    def test_list_articles_with_filter(self, test_client: TestClient):
        """Test listing articles with status filter."""
        with patch("app.api.routes.get_job_repository") as mock_repo:
            mock_repo.return_value = AsyncMock(
                list=AsyncMock(return_value=([
                    {
                        "id": uuid4(),
                        "thread_id": "thread-1",
                        "topic": "Topic 1",
                        "status": "completed",
                        "current_step": "completed",
                        "created_at": "2025-01-01T00:00:00",
                        "completed_at": "2025-01-01T00:05:00",
                    },
                ], 1))
            )

            response = test_client.get("/api/v1/articles?status=completed")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1

    def test_list_articles_pagination(self, test_client: TestClient):
        """Test pagination parameters."""
        with patch("app.api.routes.get_job_repository") as mock_repo:
            mock_repo.return_value = AsyncMock(
                list=AsyncMock(return_value=([], 0))
            )

            response = test_client.get("/api/v1/articles?limit=10&offset=20")

        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 10
        assert data["offset"] == 20
