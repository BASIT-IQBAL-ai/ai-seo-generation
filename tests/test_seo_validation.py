"""Tests for SEO validation logic."""

import pytest

from app.graph.nodes.validate_seo import (
    _calculate_readability,
    _validate_keywords,
    _validate_meta,
    _validate_structure,
)


class TestKeywordValidation:
    """Tests for keyword validation."""

    def test_keyword_in_first_100_words(self):
        """Test that keyword in first 100 words passes."""
        content = "The best productivity tools for remote teams are essential. " * 20
        score, issues = _validate_keywords(content, "productivity tools")

        # Should not have the "not in first 100 words" issue
        first_100_issues = [i for i in issues if "first 100 words" in i.message]
        assert len(first_100_issues) == 0

    def test_keyword_missing_from_intro(self):
        """Test that missing keyword in intro is flagged."""
        content = "Lorem ipsum dolor sit amet. " * 50 + "productivity tools here"
        score, issues = _validate_keywords(content, "productivity tools")

        first_100_issues = [i for i in issues if "first 100 words" in i.message]
        assert len(first_100_issues) == 1
        assert score < 100

    def test_keyword_density_too_low(self):
        """Test that low keyword density is flagged."""
        content = "Lorem ipsum dolor sit amet. " * 100 + "productivity tools"
        score, issues = _validate_keywords(content, "productivity tools")

        density_issues = [i for i in issues if "density" in i.message.lower()]
        assert len(density_issues) >= 1

    def test_keyword_stuffing_detected(self):
        """Test that keyword stuffing is flagged."""
        content = "productivity tools " * 100
        score, issues = _validate_keywords(content, "productivity tools")

        stuffing_issues = [i for i in issues if "stuffing" in i.message.lower()]
        assert len(stuffing_issues) == 1
        assert score < 80  # Should be penalized heavily

    def test_keyword_in_h1(self):
        """Test keyword in H1 detection."""
        content = "<h1>Best Productivity Tools for Teams</h1><p>Content here...</p>"
        score, issues = _validate_keywords(content, "productivity tools")

        h1_issues = [i for i in issues if "H1" in i.message]
        assert len(h1_issues) == 0

    def test_keyword_missing_from_h1(self):
        """Test missing keyword in H1 is flagged."""
        content = "<h1>Best Software for Teams</h1><p>productivity tools content...</p>"
        score, issues = _validate_keywords(content, "productivity tools")

        h1_issues = [i for i in issues if "H1" in i.message]
        assert len(h1_issues) == 1


class TestStructureValidation:
    """Tests for heading structure validation."""

    def test_valid_heading_structure(self):
        """Test valid heading hierarchy passes."""
        content = """
        <h1>Main Title</h1>
        <p>Intro</p>
        <h2>Section 1</h2>
        <p>Content</p>
        <h3>Subsection 1.1</h3>
        <p>Content</p>
        <h2>Section 2</h2>
        <p>Content</p>
        <h2>Section 3</h2>
        <p>Content</p>
        """
        score, issues = _validate_structure(content)

        assert score >= 80
        error_issues = [i for i in issues if i.severity == "error"]
        assert len(error_issues) == 0

    def test_missing_h1(self):
        """Test missing H1 is flagged."""
        content = """
        <h2>Section 1</h2>
        <p>Content without H1</p>
        """
        score, issues = _validate_structure(content)

        h1_issues = [i for i in issues if "No H1" in i.message]
        assert len(h1_issues) == 1
        assert score < 80

    def test_multiple_h1(self):
        """Test multiple H1s are flagged."""
        content = """
        <h1>First Title</h1>
        <p>Content</p>
        <h1>Second Title</h1>
        <p>More content</p>
        """
        score, issues = _validate_structure(content)

        multiple_h1_issues = [i for i in issues if "Multiple H1" in i.message]
        assert len(multiple_h1_issues) == 1

    def test_too_few_h2_sections(self):
        """Test that too few H2 sections are flagged."""
        content = """
        <h1>Main Title</h1>
        <p>Content</p>
        <h2>Only Section</h2>
        <p>Content</p>
        """
        score, issues = _validate_structure(content)

        h2_issues = [i for i in issues if "Too few H2" in i.message]
        assert len(h2_issues) == 1

    def test_short_content_flagged(self):
        """Test that short content is flagged."""
        content = "<h1>Title</h1><p>Short content.</p>"
        score, issues = _validate_structure(content)

        short_issues = [i for i in issues if "too short" in i.message.lower()]
        assert len(short_issues) == 1


class TestMetaValidation:
    """Tests for meta description validation."""

    def test_valid_meta_description(self):
        """Test valid meta description passes."""
        meta = "Discover the best productivity tools for remote teams. Our comprehensive guide covers top-rated software that boosts efficiency."
        score, issues = _validate_meta(meta)

        assert score >= 80
        assert len(issues) == 0

    def test_missing_meta_description(self):
        """Test missing meta description is flagged."""
        score, issues = _validate_meta("")

        assert score == 0
        assert len(issues) == 1
        assert "No meta description" in issues[0].message

    def test_meta_too_short(self):
        """Test short meta description is flagged."""
        meta = "Short description here."
        score, issues = _validate_meta(meta)

        short_issues = [i for i in issues if "too short" in i.message.lower()]
        assert len(short_issues) == 1

    def test_meta_too_long(self):
        """Test long meta description is flagged."""
        meta = "x" * 200
        score, issues = _validate_meta(meta)

        long_issues = [i for i in issues if "too long" in i.message.lower()]
        assert len(long_issues) == 1


class TestReadabilityCalculation:
    """Tests for readability score calculation."""

    @pytest.mark.asyncio
    async def test_readable_content(self):
        """Test that readable content gets good score."""
        content = """
        This is a simple sentence. It is easy to read.
        The words are short. The ideas are clear.
        Anyone can understand this content.
        """
        score = await _calculate_readability(content)

        assert score >= 60

    @pytest.mark.asyncio
    async def test_complex_content(self):
        """Test that complex content gets lower score."""
        content = """
        The implementation of sophisticated methodologies necessitates 
        comprehensive understanding of multifaceted organizational paradigms 
        and their interconnected relationships within the broader ecosystem 
        of contemporary business infrastructures.
        """
        score = await _calculate_readability(content)

        # Complex content should score lower but not fail completely
        assert 20 <= score <= 70

    @pytest.mark.asyncio
    async def test_empty_content(self):
        """Test empty content handling."""
        score = await _calculate_readability("")
        assert score == 50.0  # Default for empty

    @pytest.mark.asyncio
    async def test_html_stripped(self):
        """Test that HTML tags don't affect readability."""
        content = "<p>Simple sentence here.</p><ul><li>List item</li></ul>"
        score = await _calculate_readability(content)

        assert score >= 50
