"""
ArxivPapers - A class-based interface for searching and downloading arXiv papers.

This module provides a robust interface for searching arXiv papers and downloading PDFs
with proper error handling, input validation, and logging.

Query Format Examples:
    - 'ti:transformer' - search by title
    - 'au:Lecun' - search by author
    - 'cat:cs.AI' - search by category
    - 'all:machine learning' - search all fields
"""

import arxiv
import os
import logging
import random
from time import sleep
from typing import List, Optional, Dict, Any
from datetime import datetime

# Module-level logger configured once to avoid handler duplication.
# propagation is False so library log messages don't duplicate when
# the application also configures root logger handlers (e.g. via basicConfig).
logger = logging.getLogger(__name__)
logger.propagate = False
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


class ArxivPapers:
    """
    A class to handle arXiv paper searches and downloads.

    Attributes:
        delay_seconds (float): Delay between API requests to avoid rate limiting.
        download_dir (str): Directory to save downloaded PDFs.
        max_results (int): Maximum number of papers to fetch per search.
        client (arxiv.Client): The arxiv API client instance.
        logger (logging.Logger): Logger for the class.
    """

    def __init__(
        self,
        delay_seconds: float = 3.0,
        download_dir: str = "./arxiv_downloads",
        max_results: int = 15,
        log_level: int = logging.INFO
    ):
        """
        Initialize the ArxivPapers handler.

        Args:
            delay_seconds: Delay between API requests in seconds (prevents HTTP 503 errors).
                          Must be non-negative. Defaults to 3.0 seconds.
            download_dir: Directory to save downloaded PDFs. Supports ~ expansion.
                         Defaults to "./arxiv_downloads".
            max_results: Default maximum number of papers to fetch per search.
                        Must be between 1 and 100,000. Defaults to 15.
            log_level: Logging level (e.g., logging.INFO, logging.DEBUG).

        Raises:
            ValueError: If delay_seconds < 0 or max_results is out of valid range.
            PermissionError: If download directory cannot be created or written to.
            Exception: If arXiv client initialization fails.
        """
        # Input validation
        if delay_seconds < 0:
            raise ValueError(f"delay_seconds must be non-negative, got {delay_seconds}")
        if not isinstance(max_results, int) or max_results <= 0 or max_results > 100000:
            raise ValueError(f"max_results must be integer between 1 and 100,000, got {max_results}")

        self.delay_seconds = delay_seconds
        self.download_dir = os.path.expanduser(download_dir)
        self.max_results = max_results

        # Use module-level logger
        self.logger = logger
        self.logger.setLevel(log_level)

        self.client = None
        self._initialize_client()
        self._ensure_download_dir()

    def _initialize_client(self) -> None:
        """Initialize the arxiv client with configured delay.

        Raises:
            Exception: If client initialization fails.
        """
        try:
            self.logger.info(f"Initializing arXiv client with {self.delay_seconds}s delay...")
            self.client = arxiv.Client(delay_seconds=self.delay_seconds)
            self.logger.info("arXiv client initialized successfully")
        except (OSError, TypeError, ValueError) as e:
            self.logger.error(f"Failed to initialize arXiv client: {e}")
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error initializing arXiv client: {e}")
            raise

    def _ensure_download_dir(self) -> None:
        """Create download directory and verify write permissions.

        Raises:
            PermissionError: If directory cannot be created or written to.
            OSError: If directory creation fails for other reasons.
        """
        try:
            os.makedirs(self.download_dir, exist_ok=True)
            self.logger.debug(f"Download directory: {self.download_dir}")

            # Verify write permissions
            test_file = os.path.join(self.download_dir, '.arxiv_write_test')
            try:
                with open(test_file, 'w') as f:
                    f.write('')
                os.remove(test_file)
                self.logger.debug("Download directory write permission verified")
            except PermissionError as e:
                self.logger.error(f"No write permission for {self.download_dir}: {e}")
                raise
            except OSError as e:
                self.logger.error(f"Failed to verify write permissions: {e}")
                raise

        except PermissionError as e:
            self.logger.error(f"Permission denied for download directory: {e}")
            raise
        except OSError as e:
            self.logger.error(f"Failed to create download directory: {e}")
            raise

    def search(self, query: str, max_results: Optional[int] = None, max_retries: int = 3) -> List[arxiv.Result]:
        """
        Search for papers on arXiv with automatic retry logic.

        Args:
            query: arXiv search query string. Supports field-specific queries:
                   - 'ti:transformer' - search by title
                   - 'au:Lecun' - search by author
                   - 'cat:cs.AI' - search by category
            max_results: Number of papers to fetch (uses instance default if None).
                        Must be between 1 and 100,000.
            max_retries: Maximum number of retries for rate limiting (HTTP 429).
                        Uses exponential backoff. Defaults to 3.

        Returns:
            List of arxiv.Result objects.

        Raises:
            ValueError: If query is empty, non-string, or max_results is invalid.
            arxiv.HTTPError: If the API request fails after retries.
        """
        # Input validation
        if not query or not isinstance(query, str):
            raise ValueError("Query must be a non-empty string")

        if max_results is None:
            max_results = self.max_results

        if not isinstance(max_results, int) or max_results <= 0:
            raise ValueError("max_results must be a positive integer")

        self.logger.info(f"Searching arXiv for: '{query}'")

        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.SubmittedDate,
            sort_order=arxiv.SortOrder.Descending
        )

        papers = []
        last_error = None

        # Retry logic with exponential backoff
        for attempt in range(max_retries):
            try:
                for i, result in enumerate(self.client.results(search), 1):
                    papers.append(result)
                    self.logger.debug(f"Fetched paper {i}: {result.title[:50]}...")

                self.logger.info(f"Successfully retrieved {len(papers)} papers")
                return papers

            except arxiv.HTTPError as e:
                last_error = e
                # Check if it's a rate limiting error
                if hasattr(e, 'status') and e.status == 429 and attempt < max_retries - 1:
                    wait_time = (2 ** attempt) + random.uniform(0, 1)
                    self.logger.warning(
                        f"Rate limited (HTTP 429). Retrying in {wait_time:.1f}s "
                        f"(attempt {attempt + 1}/{max_retries})"
                    )
                    sleep(wait_time)
                else:
                    self.logger.error(f"arXiv API error: {e}")
                    raise

            except (OSError, IOError) as e:
                self.logger.error(f"Network error during search: {e}")
                raise
            except Exception as e:
                self.logger.error(f"Unexpected error during search: {e}")
                raise

        # If we exhausted retries
        if last_error:
            self.logger.error(f"Search failed after {max_retries} retries: {last_error}")
            raise last_error

    def get_paper_details(self, paper: arxiv.Result) -> Dict[str, Any]:
        """
        Extract detailed information from a paper result.

        Args:
            paper: An arxiv.Result object from arXiv API.

        Returns:
            Dictionary with paper metadata containing:
                - title (str): Paper title
                - authors (List[str]): List of author names
                - published (str): Publication date in YYYY-MM-DD format
                - primary_category (str): Primary arXiv category
                - arxiv_id (str): Normalized arXiv ID (e.g., '1234.5678')
                - pdf_url (str): Direct URL to the PDF
                - summary (str): Paper abstract (max 300 chars, truncated with "...")
                - entry_id (str): Full arXiv entry ID URL

        Raises:
            ValueError: If paper metadata cannot be extracted.
            AttributeError: If required paper attributes are missing.
        """
        try:
            # Extract arXiv ID safely with proper fallback
            arxiv_id = self._extract_arxiv_id(paper.entry_id)

            # Get clean summary
            summary = paper.summary.replace('\n', ' ').strip()
            summary_display = summary if len(summary) <= 300 else summary[:300] + "..."

            return {
                'title': paper.title.strip(),
                'authors': [a.name for a in paper.authors],
                'published': paper.published.strftime('%Y-%m-%d'),
                'primary_category': paper.primary_category,
                'arxiv_id': arxiv_id,
                'pdf_url': paper.pdf_url,
                'summary': summary_display,
                'entry_id': paper.entry_id
            }
        except (AttributeError, TypeError) as e:
            self.logger.error(f"Invalid paper object structure: {e}")
            raise ValueError(f"Cannot extract details from paper object: {e}") from e
        except Exception as e:
            self.logger.error(f"Failed to extract paper details: {e}")
            raise

    def _extract_arxiv_id(self, entry_id: str) -> str:
        """
        Extract and normalize arXiv ID from entry_id URL.

        arXiv IDs are in format: YYMM.NNNNN or YYMM.NNNNNVN

        Args:
            entry_id: Full entry ID URL (e.g., 'http://arxiv.org/abs/1234.5678v2')

        Returns:
            Normalized arXiv ID (e.g., '1234.5678') or 'unknown' if extraction fails.
        """
        try:
            # Extract the ID portion after /abs/
            if '/abs/' in entry_id:
                arxiv_id = entry_id.split('/abs/')[-1]
            else:
                arxiv_id = entry_id.split('/')[-1]

            # Remove version number (e.g., 'v2' from '1234.5678v2')
            if 'v' in arxiv_id:
                arxiv_id = arxiv_id.split('v')[0]

            # Validate format: should be YYMM.NNNNN
            if arxiv_id and '.' in arxiv_id:
                parts = arxiv_id.split('.')
                if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                    return arxiv_id

            # Fallback for unexpected formats
            self.logger.warning(f"Could not parse arXiv ID from entry_id: {entry_id}")
            return "unknown"

        except (AttributeError, IndexError, TypeError) as e:
            self.logger.warning(f"Error extracting arXiv ID: {e}")
            return "unknown"

    def _make_safe_filename(self, paper: arxiv.Result) -> str:
        """
        Generate a safe filename for a paper with validation against path traversal.

        Removes dangerous characters and prevents path traversal attacks.

        Args:
            paper: An arxiv.Result object.

        Returns:
            A safe filename string (no path separators).

        Raises:
            ValueError: If safe filename cannot be generated.
        """
        try:
            # Remove unsafe characters - only allow alphanumeric, space, underscore, hyphen
            safe_title = "".join(
                c for c in paper.title
                if c.isalnum() or c in (' ', '_', '-')
            ).strip()

            # Fallback if title becomes empty
            safe_title = safe_title or "paper"

            # Truncate to reasonable length
            safe_title = safe_title[:40]

            year = paper.published.year
            category = paper.primary_category.replace('/', '_')

            filename = f"{year}_{category}_{safe_title}.pdf"

            # Validate filename doesn't contain path traversal attempts
            if '/' in filename or '\\' in filename or '..' in filename:
                self.logger.warning(f"Generated filename contains invalid characters: {filename}")
                # Create safe fallback
                filename = f"{year}_{category}_paper.pdf"

            return filename

        except (AttributeError, TypeError) as e:
            self.logger.error(f"Error generating safe filename: {e}")
            raise ValueError(f"Cannot generate filename from paper object: {e}") from e

    def download_paper(self, paper: arxiv.Result, filename: Optional[str] = None) -> Optional[str]:
        """
        Download a paper's PDF to the configured download directory.

        Args:
            paper: An arxiv.Result object to download.
            filename: Custom filename for the PDF (auto-generated if None).
                     Should not contain path separators or '..' to prevent path traversal.

        Returns:
            Full path to downloaded file (str), or None if download failed.
            Returns None without raising exception to allow graceful handling of download failures.

        Note:
            - File existence is verified before returning success
            - File size is logged in MB
            - Custom filenames are not validated (caller responsibility)
        """
        if filename is None:
            try:
                filename = self._make_safe_filename(paper)
            except ValueError as e:
                self.logger.error(f"Cannot generate safe filename: {e}")
                return None

        # Validate custom filename against path traversal
        if filename and ('/' in filename or '\\' in filename or '..' in filename):
            self.logger.error(f"Filename contains invalid path characters: {filename}")
            return None

        try:
            self.logger.info(f"Downloading: {paper.title[:50]}...")

            filepath = paper.download_pdf(
                dirpath=self.download_dir,
                filename=filename
            )

            # Verify the file was actually created
            if filepath and os.path.exists(filepath):
                try:
                    file_size = os.path.getsize(filepath) / (1024 * 1024)  # Size in MB
                    self.logger.info(f"Successfully downloaded to: {filepath} ({file_size:.2f} MB)")
                    return filepath
                except OSError as e:
                    self.logger.warning(f"File created but cannot verify size: {e}")
                    return filepath
            else:
                self.logger.warning("Download returned unexpected result - file not found")
                return None

        except (OSError, IOError) as e:
            self.logger.error(f"Network or file I/O error during download: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Failed to download PDF: {e}")
            return None

    def download_top_paper(self, papers: List[arxiv.Result], filename: Optional[str] = None) -> Optional[str]:
        """
        Download the first (top) paper in a list.

        Convenience method to download only the most relevant paper from a search result.

        Args:
            papers: List of arxiv.Result objects (typically from search()).
            filename: Custom filename (auto-generated if None).

        Returns:
            Full path to downloaded file (str), or None if list is empty or download failed.
        """
        if not papers:
            self.logger.warning("No papers to download")
            return None

        return self.download_paper(papers[0], filename)

    def search_and_download_top(
        self,
        query: str,
        max_results: Optional[int] = None,
        download: bool = True,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Convenience method to search and download the top paper in one call.

        Combines search() and download_top_paper() operations with unified error handling.

        Args:
            query: arXiv search query (see search() for format examples).
            max_results: Number of papers to fetch. Defaults to instance max_results.
            download: Whether to download the top paper. Defaults to True.
            max_retries: Maximum retries for rate limiting. Defaults to 3.

        Returns:
            Dictionary containing:
                - papers (List[arxiv.Result]): List of found papers (empty list if search failed)
                - downloaded_file (Optional[str]): Path to downloaded file or None if not downloaded/failed

        Note:
            Exceptions from search() are caught and logged; download failures don't prevent
            returning the papers list. This provides graceful degradation.
        """
        try:
            papers = self.search(query, max_results, max_retries)

            if not papers:
                self.logger.warning("No papers found")
                return {'papers': [], 'downloaded_file': None}

            downloaded_file = None
            if download:
                downloaded_file = self.download_top_paper(papers)

            return {
                'papers': papers,
                'downloaded_file': downloaded_file
            }
        except ValueError as e:
            self.logger.error(f"Invalid search parameters: {e}")
            return {'papers': [], 'downloaded_file': None}
        except arxiv.HTTPError as e:
            self.logger.error(f"arXiv API error in search and download: {e}")
            return {'papers': [], 'downloaded_file': None}
        except Exception as e:
            self.logger.error(f"Search and download failed: {e}")
            return {'papers': [], 'downloaded_file': None}

    def __enter__(self):
        """Context manager entry - returns self for use with 'with' statement."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - performs cleanup if needed.

        Args:
            exc_type: Exception type if an exception occurred.
            exc_val: Exception value if an exception occurred.
            exc_tb: Exception traceback if an exception occurred.

        Returns:
            False to propagate any exception that occurred.
        """
        # Cleanup if needed (e.g., logging session end)
        if exc_type is None:
            self.logger.debug("ArxivPapers session completed successfully")
        else:
            self.logger.warning(
                f"ArxivPapers session ended with exception: {exc_type.__name__}: {exc_val}"
            )
        return False
