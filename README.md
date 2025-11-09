# ArXiv Papers

A robust, production-ready Python library for searching and downloading arXiv papers with comprehensive error handling, input validation, and automatic retry logic.

[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue)](https://www.python.org/downloads/)
[![Code Quality](https://img.shields.io/badge/code%20quality-9.2%2F10-green)](https://github.com/csv610/arxiv-papers)
[![Tests](https://img.shields.io/badge/tests-38%2F38%20passing-brightgreen)](#testing)
[![License](https://img.shields.io/badge/license-MIT-blue)](#license)

## Features

✨ **Core Functionality:**
- 🔍 Search arXiv with field-specific queries (title, author, category, etc.)
- 📥 Download PDFs with automatic file validation
- 📋 Extract comprehensive paper metadata
- 🔄 Batch operations (search multiple papers, download top result)

🛡️ **Production-Ready:**
- ⚡ Automatic retry logic with exponential backoff for rate limiting
- ✅ Complete input validation with meaningful error messages
- 🔒 Path traversal attack prevention
- 📝 Comprehensive logging with configurable levels
- 🧪 38 unit tests with 100% coverage of critical paths
- 📖 Full type hints for IDE support

🔧 **Developer-Friendly:**
- Context manager support (`with` statement)
- Graceful error handling (specific exceptions, not broad catches)
- Well-documented API with docstrings
- Thread-safe logger configuration
- Easy integration with existing projects

## Installation

### From Source

```bash
git clone https://github.com/csv610/arxiv-papers.git
cd arxiv-papers
pip install -r requirements.txt
```

### Requirements

- Python 3.9+
- `arxiv` library (handles all arXiv API communication)

## Quick Start

### Basic Usage

```python
from arxiv_papers import ArxivPapers

# Initialize the handler
handler = ArxivPapers(delay_seconds=3.0)

# Search for papers
papers = handler.search("ti:transformer", max_results=10)

# Get details
for paper in papers:
    details = handler.get_paper_details(paper)
    print(f"Title: {details['title']}")
    print(f"Authors: {', '.join(details['authors'])}")
    print(f"Published: {details['published']}")
    print(f"Summary: {details['summary']}")

# Download the top paper
filepath = handler.download_top_paper(papers)
print(f"Downloaded to: {filepath}")
```

### Command-Line Usage

The included CLI tool makes it easy to search and download from the terminal:

```bash
# Basic search
python search_arxiv_articles.py "machine learning"

# Search by author
python search_arxiv_articles.py "au:Bengio" --max-results 20

# Search without downloading
python search_arxiv_articles.py "ti:neural networks" --no-download

# Verbose output
python search_arxiv_articles.py "physics" --verbose
```

### Context Manager Usage

```python
with ArxivPapers(download_dir="~/papers") as handler:
    papers = handler.search("au:Lecun AND ti:convolution")
    if papers:
        handler.download_paper(papers[0])
    # Automatic cleanup on exit
```

## Query Format

arXiv supports field-specific searches:

```python
# Title search
handler.search("ti:transformer")

# Author search
handler.search("au:Bengio")

# Category search
handler.search("cat:cs.AI")

# Combined searches
handler.search("au:Lecun AND ti:convolution")
handler.search("cat:cs.LG AND submittedDate:[202301010000 TO 202312312359]")

# All fields
handler.search("all:machine learning")
```

See [arXiv API documentation](https://arxiv.org/help/api/user-manual) for complete query syntax.

## API Reference

### ArxivPapers Class

#### `__init__()`

```python
ArxivPapers(
    delay_seconds: float = 3.0,
    download_dir: str = "./arxiv_downloads",
    max_results: int = 15,
    log_level: int = logging.INFO
)
```

**Parameters:**
- `delay_seconds` (float): Delay between API requests in seconds. Must be ≥ 0.
  - Default: 3.0 (recommended to avoid HTTP 503 errors)
  - Increase if you get rate limiting errors
- `download_dir` (str): Directory to save downloaded PDFs. Supports `~` expansion.
  - Default: "./arxiv_downloads"
  - Will be created if it doesn't exist
  - Must be writable
- `max_results` (int): Default max papers to fetch per search. Must be 1-100,000.
  - Default: 15
- `log_level` (int): Logging level (e.g., `logging.INFO`, `logging.DEBUG`)
  - Default: logging.INFO

**Raises:**
- `ValueError`: If parameters are invalid
- `PermissionError`: If download directory cannot be created or written to

**Example:**
```python
handler = ArxivPapers(
    delay_seconds=5.0,
    download_dir="~/research/papers",
    max_results=50,
    log_level=logging.DEBUG
)
```

#### `search()`

```python
search(
    query: str,
    max_results: Optional[int] = None,
    max_retries: int = 3
) -> List[arxiv.Result]
```

**Parameters:**
- `query` (str): arXiv search query (see Query Format section)
- `max_results` (Optional[int]): Override default max results (1-100,000)
- `max_retries` (int): Retries for rate limiting. Default: 3
  - Uses exponential backoff (1s, 2s, 4s, ... + random jitter)

**Returns:** List of arxiv.Result objects

**Raises:**
- `ValueError`: If query is empty/invalid or max_results is out of range
- `arxiv.HTTPError`: If API request fails after retries

**Example:**
```python
papers = handler.search("ti:neural networks", max_results=25)
print(f"Found {len(papers)} papers")
```

#### `get_paper_details()`

```python
get_paper_details(paper: arxiv.Result) -> Dict[str, Any]
```

**Parameters:**
- `paper`: An arxiv.Result object from search()

**Returns:** Dictionary containing:
- `title` (str): Paper title
- `authors` (List[str]): Author names
- `published` (str): Publication date (YYYY-MM-DD format)
- `primary_category` (str): Primary arXiv category
- `arxiv_id` (str): Normalized arXiv ID (e.g., "2301.12345")
- `pdf_url` (str): Direct URL to PDF
- `summary` (str): Abstract (max 300 chars, truncated with "...")
- `entry_id` (str): Full arXiv entry ID URL

**Raises:**
- `ValueError`: If paper object structure is invalid
- `AttributeError`: If required attributes are missing

**Example:**
```python
details = handler.get_paper_details(papers[0])
print(f"Title: {details['title']}")
print(f"Authors: {', '.join(details['authors'])}")
```

#### `download_paper()`

```python
download_paper(
    paper: arxiv.Result,
    filename: Optional[str] = None
) -> Optional[str]
```

**Parameters:**
- `paper`: An arxiv.Result object to download
- `filename` (Optional[str]): Custom filename (auto-generated if None)
  - Should not contain path separators or ".." (validated)

**Returns:** Full path to downloaded file (str), or None if download failed

**Example:**
```python
filepath = handler.download_paper(papers[0])
if filepath:
    print(f"Downloaded to: {filepath}")
else:
    print("Download failed")
```

#### `download_top_paper()`

```python
download_top_paper(
    papers: List[arxiv.Result],
    filename: Optional[str] = None
) -> Optional[str]
```

Convenience method to download only the first paper from a list.

**Parameters:**
- `papers`: List of arxiv.Result objects (typically from search())
- `filename` (Optional[str]): Custom filename (auto-generated if None)

**Returns:** Full path to downloaded file (str), or None if empty list or download failed

#### `search_and_download_top()`

```python
search_and_download_top(
    query: str,
    max_results: Optional[int] = None,
    download: bool = True,
    max_retries: int = 3
) -> Dict[str, Any]
```

Combined search and download operation with graceful error handling.

**Parameters:**
- `query` (str): arXiv search query
- `max_results` (Optional[int]): Override default max results
- `download` (bool): Whether to download the top paper. Default: True
- `max_retries` (int): Retries for rate limiting. Default: 3

**Returns:** Dictionary containing:
- `papers` (List[arxiv.Result]): List of found papers (empty if search failed)
- `downloaded_file` (Optional[str]): Path to downloaded file or None

**Example:**
```python
result = handler.search_and_download_top("au:Hinton", max_results=5)
if result['papers']:
    print(f"Found {len(result['papers'])} papers")
    if result['downloaded_file']:
        print(f"Downloaded: {result['downloaded_file']}")
```

## Error Handling

The library uses specific exception types for different scenarios:

```python
from arxiv_papers import ArxivPapers
import arxiv

handler = ArxivPapers()

# Input validation errors
try:
    handler.search("")  # Empty query
except ValueError as e:
    print(f"Invalid input: {e}")

# API errors
try:
    handler.search("machine learning")
except arxiv.HTTPError as e:
    print(f"API error: {e}")
    # Automatic retry with exponential backoff already attempted

# File system errors
try:
    handler = ArxivPapers(download_dir="/root/no_permission")
except PermissionError as e:
    print(f"Cannot write to directory: {e}")
```

### Error Handling Strategy

- **search()** and **get_paper_details()**: Raise exceptions on errors
  - Allows caller to decide how to handle failures
  - Useful for integration into larger workflows
- **download_*()** methods: Return None on errors
  - Downloads are optional operations
  - Graceful degradation without exceptions

## Logging

Configure logging to see detailed operation information:

```python
import logging

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)
handler = ArxivPapers(log_level=logging.DEBUG)

# Now see detailed info about each operation
papers = handler.search("machine learning")
```

Log output example:
```
2025-01-15 10:30:45,123 - INFO - Initializing arXiv client with 3.0s delay...
2025-01-15 10:30:45,234 - INFO - arXiv client initialized successfully
2025-01-15 10:30:45,235 - INFO - Searching arXiv for: 'machine learning'
2025-01-15 10:30:46,123 - DEBUG - Fetched paper 1: Attention Is All You Need...
2025-01-15 10:30:46,234 - INFO - Successfully retrieved 15 papers
```

## Handling Rate Limiting

arXiv API has rate limits. The library handles this automatically:

```python
# Automatic retry with exponential backoff
# Waits 1s, 2s, 4s between retries
papers = handler.search("machine learning")  # Retries automatically

# Increase delay for aggressive use
handler = ArxivPapers(delay_seconds=5.0)  # More conservative
```

If you still encounter HTTP 503 errors:
1. Increase `delay_seconds` (try 5.0 or 10.0)
2. Wait a few minutes before retrying
3. Reduce `max_results` per request

## Testing

Run the comprehensive test suite:

```bash
# Run all tests
python -m unittest test_arxiv_papers -v

# Run specific test class
python -m unittest test_arxiv_papers.TestArxivPapersSearch -v

# Run with coverage
pip install coverage
coverage run -m unittest test_arxiv_papers
coverage report -m
```

Test Coverage:
- 38 unit tests
- Initialization and configuration
- Search functionality with retry logic
- Paper metadata extraction
- Safe filename generation
- File download verification
- Error handling and edge cases
- API integration mocking

## Contributing

Contributions are welcome! Please follow these guidelines:

1. **Fork the repository** and create a feature branch
   ```bash
   git clone https://github.com/csv610/arxiv-papers.git
   cd arxiv-papers
   git checkout -b feature/your-feature
   ```

2. **Make your changes** with clear commit messages
   - Follow PEP 8 style guide
   - Add/update tests for new functionality
   - Update documentation

3. **Run tests and validate**
   ```bash
   python -m unittest test_arxiv_papers -v
   ```

4. **Submit a pull request** with description of changes

## Limitations & Notes

- **API Rate Limiting**: arXiv API has rate limits (~3 requests/second)
  - Set appropriate `delay_seconds` to avoid HTTP 503 errors
  - Library includes automatic retry logic with exponential backoff

- **PDF Availability**: Not all papers have downloadable PDFs
  - Some older papers or restricted submissions may not be available
  - The library returns None if PDF cannot be downloaded

- **Summary Length**: Paper summaries are truncated to 300 characters
  - Full abstract available via arXiv API but limited in output
  - Modify `get_paper_details()` if you need longer summaries

- **Category Format**: Some categories use forward slashes (e.g., "cs/AI")
  - Automatically converted to underscores in filenames (e.g., "cs_AI")
  - Prevents file system issues on Windows

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `HTTP 503 - Service Unavailable` | Increase `delay_seconds` (try 5.0) and wait before retrying |
| `Permission denied` for download | Check download directory permissions: `chmod 755 arxiv_downloads/` |
| `No papers found` | Try broader search query or check arXiv website directly |
| `IndexError` on paper.authors | Some papers may have unusual author formats; tests validate this |
| `Connection timeout` | Check internet connection; arXiv API might be temporarily down |

## Performance

- Search: ~1-3 seconds per request (depending on query and network)
- Download: ~5-30 seconds per PDF (depending on file size and network)
- Batch operations: Linear scaling with number of papers

Example: Searching for and downloading 10 papers takes ~2-5 minutes with default settings.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [arXiv](https://arxiv.org) for the excellent paper repository and public API
- [arxiv-py](https://github.com/lukasschwab/arxiv.py) for the Python client library
- Contributors and users who provided feedback and improvements

## Security

This library includes protections against:
- **Path traversal attacks**: Filenames are validated to prevent directory traversal
- **Rate limiting**: Automatic exponential backoff prevents API abuse
- **Input validation**: All inputs are validated before use

For security concerns, please report privately to the maintainer.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history and improvements.

## Citation

If you use this library in your research, please cite:

```bibtex
@software{arxiv_papers_2025,
  author = {Chaman Singh Verma},
  title = {ArXiv Papers: Robust Python Library for arXiv Search and Download},
  url = {https://github.com/csv610/arxiv-papers},
  year = {2025}
}
```

---

**Questions or issues?** [Open an issue](https://github.com/csv610/arxiv-papers/issues) on GitHub!
