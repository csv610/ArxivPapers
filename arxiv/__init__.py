"""
ArXiv Papers - Robust Python library for searching and downloading arXiv papers.

A production-ready interface for arXiv with comprehensive error handling,
input validation, and automatic retry logic.

Example:
    >>> from arxiv_papers import ArxivPapers
    >>> handler = ArxivPapers()
    >>> papers = handler.search("ti:transformer", max_results=10)
    >>> details = handler.get_paper_details(papers[0])
    >>> filepath = handler.download_paper(papers[0])
"""

from .arxiv_papers import ArxivPapers

__version__ = "1.0.0"
__author__ = "Chaman Singh Verma"
__author_email__ = "csv610@gmail.com"
__url__ = "https://github.com/csv610/arxiv-papers"
__license__ = "MIT"

__all__ = ["ArxivPapers"]
