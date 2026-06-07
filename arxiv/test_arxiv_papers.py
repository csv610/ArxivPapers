"""
Unit tests for ArxivPapers class.
"""

import unittest
from unittest.mock import Mock, MagicMock, patch, call
import tempfile
import os
import logging
from datetime import datetime
import sys

import arxiv
from arxiv_papers import ArxivPapers


class TestArxivPapersInit(unittest.TestCase):
    """Test ArxivPapers initialization."""

    def test_init_default_values(self):
        """Test initialization with default values."""
        with patch('arxiv_papers.arxiv.Client'):
            papers = ArxivPapers()
            self.assertEqual(papers.delay_seconds, 3.0)
            self.assertEqual(papers.max_results, 15)
            self.assertIn('arxiv_downloads', papers.download_dir)

    def test_init_custom_values(self):
        """Test initialization with custom values."""
        with patch('arxiv_papers.arxiv.Client'):
            with tempfile.TemporaryDirectory() as tmpdir:
                papers = ArxivPapers(
                    delay_seconds=5.0,
                    download_dir=tmpdir,
                    max_results=30
                )
                self.assertEqual(papers.delay_seconds, 5.0)
                self.assertEqual(papers.max_results, 30)
                self.assertEqual(papers.download_dir, tmpdir)

    def test_download_dir_expansion(self):
        """Test that download directory expands ~ paths."""
        with patch('arxiv_papers.arxiv.Client'):
            papers = ArxivPapers(download_dir="~/test_arxiv")
            self.assertNotIn('~', papers.download_dir)

    def test_download_dir_creation(self):
        """Test that download directory is created if it doesn't exist."""
        with patch('arxiv_papers.arxiv.Client'):
            with tempfile.TemporaryDirectory() as tmpdir:
                new_dir = os.path.join(tmpdir, 'new_dir')
                papers = ArxivPapers(download_dir=new_dir)
                self.assertTrue(os.path.exists(new_dir))

    def test_client_initialization(self):
        """Test that arxiv client is initialized with correct delay."""
        with patch('arxiv_papers.arxiv.Client') as mock_client:
            papers = ArxivPapers(delay_seconds=4.5)
            mock_client.assert_called_once_with(delay_seconds=4.5)

    def test_logger_setup(self):
        """Test that logger is properly configured."""
        with patch('arxiv_papers.arxiv.Client'):
            papers = ArxivPapers(log_level=logging.DEBUG)
            self.assertEqual(papers.logger.level, logging.DEBUG)
            self.assertTrue(len(papers.logger.handlers) > 0)


class TestArxivPapersSearch(unittest.TestCase):
    """Test paper search functionality."""

    def setUp(self):
        """Set up test fixtures."""
        with patch('arxiv_papers.arxiv.Client'):
            self.papers_handler = ArxivPapers()

    def test_search_valid_query(self):
        """Test search with valid query."""
        mock_result = Mock()
        mock_result.title = "Test Paper"
        mock_result.authors = [Mock(name="Author One")]

        with patch.object(self.papers_handler.client, 'results') as mock_results:
            mock_results.return_value = [mock_result]
            results = self.papers_handler.search("test query")
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0], mock_result)

    def test_search_empty_query_raises_error(self):
        """Test that empty query raises ValueError."""
        with self.assertRaises(ValueError):
            self.papers_handler.search("")

    def test_search_none_query_raises_error(self):
        """Test that None query raises ValueError."""
        with self.assertRaises(ValueError):
            self.papers_handler.search(None)

    def test_search_non_string_query_raises_error(self):
        """Test that non-string query raises ValueError."""
        with self.assertRaises(ValueError):
            self.papers_handler.search(123)

    def test_search_invalid_max_results(self):
        """Test that non-positive max_results raises ValueError."""
        with self.assertRaises(ValueError):
            self.papers_handler.search("valid query", max_results=0)

        with self.assertRaises(ValueError):
            self.papers_handler.search("valid query", max_results=-5)

    def test_search_uses_custom_max_results(self):
        """Test that custom max_results is passed to search."""
        mock_result = Mock()
        mock_result.title = "Test Paper Title"

        with patch('arxiv_papers.arxiv.Search') as mock_search_class:
            with patch.object(self.papers_handler.client, 'results') as mock_results:
                mock_results.return_value = [mock_result]
                self.papers_handler.search("test", max_results=50)

                # Check that Search was called with max_results=50
                mock_search_class.assert_called_once()
                call_kwargs = mock_search_class.call_args[1]
                self.assertEqual(call_kwargs['max_results'], 50)

    def test_search_uses_default_max_results(self):
        """Test that default max_results is used when not specified."""
        mock_result = Mock()
        mock_result.title = "Test Paper Title"

        with patch('arxiv_papers.arxiv.Search') as mock_search_class:
            with patch.object(self.papers_handler.client, 'results') as mock_results:
                mock_results.return_value = [mock_result]
                self.papers_handler.search("test")

                # Check that Search was called with default max_results
                call_kwargs = mock_search_class.call_args[1]
                self.assertEqual(call_kwargs['max_results'], 15)

    def test_search_api_error_handling(self):
        """Test handling of arxiv API errors (non-rate-limit)."""
        with patch.object(self.papers_handler.client, 'results') as mock_results:
            mock_results.side_effect = arxiv.HTTPError("http://test.com", 3, 503)

            with self.assertRaises(arxiv.HTTPError):
                self.papers_handler.search("test query")

    def test_search_rate_limit_retry_success(self):
        """Test that rate limit (429) triggers retry and eventually succeeds."""
        mock_result = Mock()
        mock_result.title = "Retried Paper"

        with patch.object(self.papers_handler.client, 'results') as mock_results:
            mock_results.side_effect = [
                arxiv.HTTPError("http://test.com", 3, 429),
                arxiv.HTTPError("http://test.com", 3, 429),
                [mock_result],
            ]
            results = self.papers_handler.search("test query", max_retries=3)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0], mock_result)

    def test_search_rate_limit_exhausted(self):
        """Test that rate limit raises after exhausting all retries."""
        with patch.object(self.papers_handler.client, 'results') as mock_results:
            mock_results.side_effect = arxiv.HTTPError("http://test.com", 3, 429)

            with self.assertRaises(arxiv.HTTPError):
                self.papers_handler.search("test query", max_retries=3)

    def test_search_unexpected_error_handling(self):
        """Test handling of unexpected errors during search."""
        with patch.object(self.papers_handler.client, 'results') as mock_results:
            mock_results.side_effect = Exception("Unexpected error")

            with self.assertRaises(Exception):
                self.papers_handler.search("test query")


class TestArxivPapersDetails(unittest.TestCase):
    """Test paper details extraction."""

    def setUp(self):
        """Set up test fixtures."""
        with patch('arxiv_papers.arxiv.Client'):
            self.papers_handler = ArxivPapers()

    def create_mock_paper(self, title="Test Paper", arxiv_id="1234.5678v2",
                         authors=None, category="cs.AI", summary="Test summary"):
        """Helper to create a mock paper result."""
        mock_paper = Mock()
        mock_paper.title = title
        mock_paper.entry_id = f"http://arxiv.org/abs/{arxiv_id}"
        mock_paper.authors = authors or [Mock(name="Test Author")]
        mock_paper.published = datetime(2023, 1, 15)
        mock_paper.primary_category = category
        mock_paper.pdf_url = f"http://arxiv.org/pdf/{arxiv_id}.pdf"
        mock_paper.summary = summary
        return mock_paper

    def test_get_paper_details_basic(self):
        """Test basic paper details extraction."""
        mock_paper = self.create_mock_paper()
        details = self.papers_handler.get_paper_details(mock_paper)

        self.assertEqual(details['title'], "Test Paper")
        self.assertEqual(details['arxiv_id'], "1234.5678")
        self.assertEqual(details['published'], "2023-01-15")
        self.assertEqual(details['primary_category'], "cs.AI")

    def test_get_paper_details_multiple_authors(self):
        """Test paper details with multiple authors."""
        author1 = Mock()
        author1.name = "Author One"
        author2 = Mock()
        author2.name = "Author Two"
        authors = [author1, author2]
        mock_paper = self.create_mock_paper(authors=authors)
        details = self.papers_handler.get_paper_details(mock_paper)

        self.assertEqual(len(details['authors']), 2)
        self.assertIn("Author One", details['authors'])

    def test_get_paper_details_long_summary(self):
        """Test that long summaries are truncated to 300 chars."""
        long_summary = "x" * 500
        mock_paper = self.create_mock_paper(summary=long_summary)
        details = self.papers_handler.get_paper_details(mock_paper)

        self.assertEqual(len(details['summary']), 300 + 3)  # 300 chars + "..."
        self.assertTrue(details['summary'].endswith("..."))

    def test_get_paper_details_short_summary(self):
        """Test that short summaries are not truncated."""
        short_summary = "Short summary"
        mock_paper = self.create_mock_paper(summary=short_summary)
        details = self.papers_handler.get_paper_details(mock_paper)

        self.assertEqual(details['summary'], short_summary)

    def test_get_paper_details_removes_newlines(self):
        """Test that newlines in summary are replaced with spaces."""
        summary = "Line 1\nLine 2\nLine 3"
        mock_paper = self.create_mock_paper(summary=summary)
        details = self.papers_handler.get_paper_details(mock_paper)

        self.assertNotIn('\n', details['summary'])
        self.assertIn('Line 1 Line 2', details['summary'])

    def test_get_paper_details_invalid_arxiv_id_fallback(self):
        """Test fallback when arxiv_id extraction fails."""
        mock_paper = Mock()
        mock_paper.entry_id = "http://arxiv.org/abs/invalid"
        mock_paper.title = "Test"
        mock_paper.authors = []
        mock_paper.published = datetime(2023, 1, 15)
        mock_paper.primary_category = "cs.AI"
        mock_paper.pdf_url = "http://test.com"
        mock_paper.summary = "Test"

        details = self.papers_handler.get_paper_details(mock_paper)
        # 'invalid' doesn't match YYMM.NNNNN format, so fallback to 'unknown'
        self.assertEqual(details['arxiv_id'], "unknown")


class TestArxivPapersSafeFilename(unittest.TestCase):
    """Test safe filename generation."""

    def setUp(self):
        """Set up test fixtures."""
        with patch('arxiv_papers.arxiv.Client'):
            self.papers_handler = ArxivPapers()

    def create_mock_paper(self, title="Test Paper", year=2023, category="cs.AI"):
        """Helper to create a mock paper."""
        mock_paper = Mock()
        mock_paper.title = title
        mock_paper.published = datetime(year, 1, 15)
        mock_paper.primary_category = category
        return mock_paper

    def test_safe_filename_basic(self):
        """Test basic safe filename generation."""
        mock_paper = self.create_mock_paper()
        filename = self.papers_handler._make_safe_filename(mock_paper)

        self.assertIn("2023", filename)
        self.assertIn("cs.AI", filename)
        self.assertTrue(filename.endswith(".pdf"))

    def test_safe_filename_removes_special_chars(self):
        """Test that special characters are removed."""
        mock_paper = self.create_mock_paper(title="Test@#$%^&*()Paper")
        filename = self.papers_handler._make_safe_filename(mock_paper)

        self.assertNotIn("@", filename)
        self.assertNotIn("#", filename)
        self.assertNotIn("$", filename)

    def test_safe_filename_keeps_allowed_chars(self):
        """Test that allowed characters are preserved."""
        mock_paper = self.create_mock_paper(title="Test_Paper-Name")
        filename = self.papers_handler._make_safe_filename(mock_paper)

        self.assertIn("Test_Paper-Name", filename)

    def test_safe_filename_truncates_long_title(self):
        """Test that long titles are truncated."""
        long_title = "A" * 100
        mock_paper = self.create_mock_paper(title=long_title)
        filename = self.papers_handler._make_safe_filename(mock_paper)

        # Should be truncated to 40 chars, plus year, category, and .pdf
        self.assertLess(len(filename), len(long_title) + 20)

    def test_safe_filename_fallback_for_empty_title(self):
        """Test fallback when title becomes empty after sanitization."""
        mock_paper = self.create_mock_paper(title="@#$%^&*()")
        filename = self.papers_handler._make_safe_filename(mock_paper)

        self.assertIn("paper", filename)

    def test_safe_filename_category_slash_replaced(self):
        """Test that category slashes are replaced with underscores."""
        mock_paper = self.create_mock_paper(category="cs/AI")
        filename = self.papers_handler._make_safe_filename(mock_paper)

        self.assertNotIn("cs/AI", filename)
        self.assertIn("cs_AI", filename)


class TestArxivPapersDownload(unittest.TestCase):
    """Test paper download functionality."""

    def setUp(self):
        """Set up test fixtures."""
        with patch('arxiv_papers.arxiv.Client'):
            self.temp_dir = tempfile.TemporaryDirectory()
            self.papers_handler = ArxivPapers(download_dir=self.temp_dir.name)

    def tearDown(self):
        """Clean up temporary directory."""
        self.temp_dir.cleanup()

    def create_mock_paper(self, title="Test Paper"):
        """Helper to create a mock paper."""
        mock_paper = Mock()
        mock_paper.title = title
        mock_paper.published = datetime(2023, 1, 15)
        mock_paper.primary_category = "cs.AI"
        mock_paper.download_pdf = Mock()
        return mock_paper

    def test_download_paper_success(self):
        """Test successful paper download."""
        mock_paper = self.create_mock_paper()

        # Create a test file to simulate download
        test_file = os.path.join(self.temp_dir.name, "test.pdf")
        with open(test_file, 'w') as f:
            f.write("test content")

        mock_paper.download_pdf.return_value = test_file

        result = self.papers_handler.download_paper(mock_paper)
        self.assertEqual(result, test_file)

    def test_download_paper_auto_filename(self):
        """Test download with auto-generated filename."""
        mock_paper = self.create_mock_paper(title="Test Paper")

        test_file = os.path.join(self.temp_dir.name, "2023_cs_AI_Test_Paper.pdf")
        os.makedirs(os.path.dirname(test_file), exist_ok=True)
        with open(test_file, 'w') as f:
            f.write("test")

        mock_paper.download_pdf.return_value = test_file

        result = self.papers_handler.download_paper(mock_paper)
        self.assertIsNotNone(result)

    def test_download_paper_custom_filename(self):
        """Test download with custom filename."""
        mock_paper = self.create_mock_paper()

        test_file = os.path.join(self.temp_dir.name, "custom_name.pdf")
        with open(test_file, 'w') as f:
            f.write("test")

        mock_paper.download_pdf.return_value = test_file

        result = self.papers_handler.download_paper(mock_paper, filename="custom_name.pdf")
        mock_paper.download_pdf.assert_called_with(
            dirpath=self.temp_dir.name,
            filename="custom_name.pdf"
        )

    def test_download_paper_file_not_found(self):
        """Test download when file is not actually created."""
        mock_paper = self.create_mock_paper()
        mock_paper.download_pdf.return_value = "/nonexistent/file.pdf"

        result = self.papers_handler.download_paper(mock_paper)
        self.assertIsNone(result)

    def test_download_paper_error_handling(self):
        """Test error handling during download."""
        mock_paper = self.create_mock_paper()
        mock_paper.download_pdf.side_effect = Exception("Download failed")

        result = self.papers_handler.download_paper(mock_paper)
        self.assertIsNone(result)

    def test_download_top_paper_with_papers(self):
        """Test downloading top paper from list."""
        mock_papers = [self.create_mock_paper(f"Paper {i}") for i in range(3)]

        test_file = os.path.join(self.temp_dir.name, "test.pdf")
        with open(test_file, 'w') as f:
            f.write("test")

        mock_papers[0].download_pdf.return_value = test_file

        result = self.papers_handler.download_top_paper(mock_papers)
        self.assertEqual(result, test_file)
        mock_papers[0].download_pdf.assert_called_once()
        mock_papers[1].download_pdf.assert_not_called()

    def test_download_top_paper_empty_list(self):
        """Test downloading top paper from empty list."""
        result = self.papers_handler.download_top_paper([])
        self.assertIsNone(result)


class TestArxivPapersSearchAndDownload(unittest.TestCase):
    """Test combined search and download functionality."""

    def setUp(self):
        """Set up test fixtures."""
        with patch('arxiv_papers.arxiv.Client'):
            self.temp_dir = tempfile.TemporaryDirectory()
            self.papers_handler = ArxivPapers(download_dir=self.temp_dir.name)

    def tearDown(self):
        """Clean up temporary directory."""
        self.temp_dir.cleanup()

    def test_search_and_download_top_with_download(self):
        """Test search and download with download enabled."""
        mock_paper = Mock()
        mock_paper.title = "Test Paper"
        mock_paper.published = datetime(2023, 1, 15)
        mock_paper.primary_category = "cs.AI"

        test_file = os.path.join(self.temp_dir.name, "test.pdf")
        with open(test_file, 'w') as f:
            f.write("test")

        mock_paper.download_pdf.return_value = test_file

        with patch.object(self.papers_handler, 'search') as mock_search:
            mock_search.return_value = [mock_paper]
            result = self.papers_handler.search_and_download_top("test query", download=True)

        self.assertEqual(len(result['papers']), 1)
        self.assertIsNotNone(result['downloaded_file'])

    def test_search_and_download_top_without_download(self):
        """Test search and download without download."""
        mock_paper = Mock()

        with patch.object(self.papers_handler, 'search') as mock_search:
            mock_search.return_value = [mock_paper]
            result = self.papers_handler.search_and_download_top(
                "test query",
                download=False
            )

        self.assertEqual(len(result['papers']), 1)
        self.assertIsNone(result['downloaded_file'])

    def test_search_and_download_top_no_results(self):
        """Test search and download with no results."""
        with patch.object(self.papers_handler, 'search') as mock_search:
            mock_search.return_value = []
            result = self.papers_handler.search_and_download_top("nonexistent")

        self.assertEqual(len(result['papers']), 0)
        self.assertIsNone(result['downloaded_file'])

    def test_search_and_download_top_error_handling(self):
        """Test error handling in search and download."""
        with patch.object(self.papers_handler, 'search') as mock_search:
            mock_search.side_effect = Exception("Search failed")
            result = self.papers_handler.search_and_download_top("test query")

        self.assertEqual(len(result['papers']), 0)
        self.assertIsNone(result['downloaded_file'])


if __name__ == '__main__':
    unittest.main()
