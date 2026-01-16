"""SerpAPI client for fetching search engine results."""

import asyncio
import logging
from typing import Optional
from urllib.parse import urlparse

import httpx

from app.models.domain import SerpAnalysis, SerpResult

logger = logging.getLogger(__name__)


class SerpAPIError(Exception):
    """Error from SerpAPI."""

    pass


class SerpService:
    """Service for fetching and analyzing SERP data."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://serpapi.com/search",
        max_retries: int = 3,
        timeout: float = 30.0,
    ):
        self.api_key = api_key
        self.base_url = base_url
        self.max_retries = max_retries
        self.timeout = timeout

    async def search(
        self,
        query: str,
        num_results: int = 10,
        language: str = "en",
        location: str = "United States",
    ) -> list[SerpResult]:
        """
        Fetch top search results for a query.

        Args:
            query: Search query string
            num_results: Number of results to fetch (max 10)
            language: Language code
            location: Geographic location for search

        Returns:
            List of SerpResult objects

        Raises:
            SerpAPIError: If the API request fails
        """
        params = {
            "api_key": self.api_key,
            "q": query,
            "num": min(num_results, 10),
            "hl": language,
            "location": location,
            "engine": "google",
        }

        last_error: Optional[Exception] = None

        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(self.base_url, params=params)
                    response.raise_for_status()
                    data = response.json()

                    return self._parse_results(data)

            except httpx.TimeoutException as e:
                last_error = e
                logger.warning(
                    f"SerpAPI timeout (attempt {attempt + 1}/{self.max_retries})"
                )
                await asyncio.sleep(2**attempt)  # Exponential backoff

            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:  # Rate limited
                    last_error = e
                    logger.warning(
                        f"SerpAPI rate limited (attempt {attempt + 1}/{self.max_retries})"
                    )
                    await asyncio.sleep(2**attempt * 2)
                else:
                    raise SerpAPIError(f"SerpAPI error: {e.response.status_code}") from e

            except Exception as e:
                raise SerpAPIError(f"Unexpected error: {str(e)}") from e

        raise SerpAPIError(f"Max retries exceeded: {last_error}")

    def _parse_results(self, data: dict) -> list[SerpResult]:
        """Parse SerpAPI response into SerpResult objects."""
        results = []
        organic_results = data.get("organic_results", [])

        for idx, item in enumerate(organic_results[:10], start=1):
            url = item.get("link", "")
            domain = urlparse(url).netloc if url else None

            results.append(
                SerpResult(
                    rank=idx,
                    url=url,
                    title=item.get("title", ""),
                    snippet=item.get("snippet", ""),
                    domain=domain,
                )
            )

        return results

    async def analyze(
        self,
        topic: str,
        language: str = "en",
    ) -> SerpAnalysis:
        """
        Fetch SERP data and perform initial analysis.

        Args:
            topic: The topic to search for
            language: Language code

        Returns:
            SerpAnalysis with results and extracted insights
        """
        results = await self.search(topic, language=language)

        # Extract themes from titles and snippets
        themes = self._extract_themes(results)
        questions = self._extract_questions(results)
        subtopics = self._extract_subtopics(results)
        secondary_keywords = self._extract_keywords(results, topic)

        return SerpAnalysis(
            topic=topic,
            results=results,
            themes=themes,
            questions=questions,
            subtopics=subtopics,
            primary_keyword=topic,
            secondary_keywords=secondary_keywords,
        )

    def _extract_themes(self, results: list[SerpResult]) -> list[str]:
        """Extract common themes from search results."""
        themes = set()
        theme_patterns = [
            "best",
            "top",
            "guide",
            "how to",
            "tips",
            "strategies",
            "tools",
            "software",
            "solutions",
            "review",
            "comparison",
            "vs",
        ]

        for result in results:
            text = f"{result.title} {result.snippet}".lower()
            for pattern in theme_patterns:
                if pattern in text:
                    themes.add(pattern)

        return list(themes)[:10]

    def _extract_questions(self, results: list[SerpResult]) -> list[str]:
        """Extract questions from search results."""
        questions = []
        question_words = ["what", "how", "why", "when", "where", "which", "who"]

        for result in results:
            text = f"{result.title} {result.snippet}"
            sentences = text.replace("?", "?\n").split("\n")

            for sentence in sentences:
                sentence = sentence.strip()
                lower = sentence.lower()
                if any(lower.startswith(qw) for qw in question_words) and "?" in sentence:
                    questions.append(sentence)

        return list(set(questions))[:10]

    def _extract_subtopics(self, results: list[SerpResult]) -> list[str]:
        """Extract subtopics from search results."""
        subtopics = set()

        for result in results:
            # Look for numbered lists in titles (e.g., "10 Best...", "5 Tips...")
            title = result.title
            if any(char.isdigit() for char in title[:3]):
                # This is likely a list-style article
                subtopics.add(title.split("-")[0].strip() if "-" in title else title)

        return list(subtopics)[:10]

    def _extract_keywords(
        self, results: list[SerpResult], primary: str
    ) -> list[str]:
        """Extract secondary keywords from search results."""
        keywords = set()
        primary_lower = primary.lower()

        # Common word pairs that appear together
        for result in results:
            text = f"{result.title} {result.snippet}".lower()
            words = text.split()

            # Find 2-3 word phrases
            for i in range(len(words) - 1):
                phrase = f"{words[i]} {words[i + 1]}"
                if (
                    len(phrase) > 5
                    and primary_lower not in phrase
                    and not any(c.isdigit() for c in phrase)
                ):
                    keywords.add(phrase)

        return list(keywords)[:15]


class MockSerpService(SerpService):
    """Mock SerpAPI service for testing without API calls."""

    def __init__(self, **kwargs):
        super().__init__(api_key="mock", **kwargs)

    async def search(
        self,
        query: str,
        num_results: int = 10,
        language: str = "en",
        location: str = "United States",
    ) -> list[SerpResult]:
        """Return mock search results."""
        mock_results = [
            SerpResult(
                rank=1,
                url="https://www.techradar.com/best/productivity-tools",
                title="15 Best Productivity Tools for Remote Teams in 2025",
                snippet="Discover the top productivity tools that help remote teams collaborate effectively. From project management to communication, these tools boost efficiency.",
                domain="techradar.com",
            ),
            SerpResult(
                rank=2,
                url="https://www.forbes.com/advisor/business/software/productivity-apps",
                title="Best Productivity Apps for Teams: Complete Guide",
                snippet="Our comprehensive guide covers the best productivity apps for teams of all sizes. Learn how to choose the right tools for your workflow.",
                domain="forbes.com",
            ),
            SerpResult(
                rank=3,
                url="https://monday.com/blog/productivity/remote-team-tools",
                title="10 Essential Tools for Managing Remote Teams",
                snippet="Managing remote teams requires the right tools. Here are 10 essential productivity tools every remote team needs for success.",
                domain="monday.com",
            ),
            SerpResult(
                rank=4,
                url="https://www.hubspot.com/products/productivity-tools",
                title="Top Productivity Tools: How to Boost Team Efficiency",
                snippet="What are the best productivity tools for teams? Learn about top-rated software that improves collaboration and task management.",
                domain="hubspot.com",
            ),
            SerpResult(
                rank=5,
                url="https://www.pcmag.com/picks/the-best-productivity-software",
                title="The Best Productivity Software for 2025 | PCMag",
                snippet="PCMag reviews the best productivity software including project management, note-taking, and time tracking apps for individuals and teams.",
                domain="pcmag.com",
            ),
            SerpResult(
                rank=6,
                url="https://www.atlassian.com/blog/productivity/remote-work-tools",
                title="Remote Work Tools: A Complete Productivity Stack",
                snippet="Build your remote work productivity stack with these essential tools. Includes recommendations for communication, project management, and more.",
                domain="atlassian.com",
            ),
            SerpResult(
                rank=7,
                url="https://www.businessnewsdaily.com/productivity-tools",
                title="Productivity Tools That Actually Work: Expert Reviews",
                snippet="Which productivity tools are worth the investment? Business experts review and rate the top tools for improving team productivity.",
                domain="businessnewsdaily.com",
            ),
            SerpResult(
                rank=8,
                url="https://zapier.com/blog/best-productivity-apps",
                title="The Best Productivity Apps for 2025: Our Top Picks",
                snippet="We tested hundreds of productivity apps to find the best ones. Here are our top picks for task management, automation, and focus.",
                domain="zapier.com",
            ),
            SerpResult(
                rank=9,
                url="https://www.makeuseof.com/remote-team-productivity-tools",
                title="How to Choose Productivity Tools for Your Remote Team",
                snippet="Not sure which productivity tools to use for your remote team? This guide helps you evaluate and select the right software for your needs.",
                domain="makeuseof.com",
            ),
            SerpResult(
                rank=10,
                url="https://www.capterra.com/productivity-software",
                title="Compare Top Productivity Software: Reviews & Pricing",
                snippet="Compare features, pricing, and user reviews for top productivity software. Find the best solution for your team's workflow needs.",
                domain="capterra.com",
            ),
        ]

        return mock_results[:num_results]
