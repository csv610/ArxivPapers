"""
arXiv Article Search and Download Tool

A command-line interface for searching arXiv papers and downloading PDFs.
Uses the ArxivPapers class for all functionality.
"""

import argparse
import logging
from arxiv_papers import ArxivPapers

# --- Configuration ---

# To avoid HTTP 503 errors (Service Unavailable) due to aggressive API querying,
# it is highly recommended to set a client delay. If you still get 503 errors,
# try increasing this delay to 5.0 or more.
CLIENT_DELAY_SECONDS = 3.0

# Define defaults for argparse
DEFAULT_SEARCH_QUERY = "machine learning AND computer vision"
DEFAULT_MAX_RESULTS = 15
DOWNLOAD_DIR = "./arxiv_downloads"


def display_paper_info(arxiv_handler: ArxivPapers, paper, index: int, total: int) -> None:
    """
    Display formatted information about a paper.

    Args:
        arxiv_handler: ArxivPapers instance for extracting details.
        paper: An arxiv.Result object.
        index: Paper number in results (1-indexed).
        total: Total number of results.
    """
    details = arxiv_handler.get_paper_details(paper)

    print(f"\n--- Result {index}/{total} ---")
    print(f"Title: {details['title']}")
    print(f"Authors: {', '.join(details['authors'])}")
    print(f"Published: {details['published']}")
    print(f"Primary Category: {details['primary_category']}")
    print(f"arXiv ID: {details['arxiv_id']}")
    print(f"PDF URL: {details['pdf_url']}")
    print(f"Summary: {details['summary']}")


def parse_arguments():
    """Configures and parses command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Search arXiv and optionally download the top result.",
        epilog="Example: python search_arxiv_articles.py 'au:Lecun AND ti:convolution' --max-results 5"
    )

    parser.add_argument(
        'query',
        type=str,
        nargs='?',  # Makes the argument optional
        default=DEFAULT_SEARCH_QUERY,
        help=f"The arXiv search query string (e.g., 'physics.optics' or 'ti:transformer'). Default: '{DEFAULT_SEARCH_QUERY}'"
    )

    parser.add_argument(
        '--max-results',
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help=f"Maximum number of papers to fetch. Default: {DEFAULT_MAX_RESULTS}"
    )

    parser.add_argument(
        '--no-download',
        action='store_true',
        help="If set, skips downloading the top paper."
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help="Enable verbose logging output."
    )

    args = parser.parse_args()

    # Validate max_results
    if args.max_results <= 0:
        parser.error("--max-results must be a positive integer")

    return args


def main():
    """Main entry point for the script."""
    args = parse_arguments()

    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(message)s'
    )

    # Initialize ArxivPapers handler
    try:
        arxiv_handler = ArxivPapers(
            delay_seconds=CLIENT_DELAY_SECONDS,
            download_dir=DOWNLOAD_DIR,
            max_results=args.max_results,
            log_level=log_level
        )
    except Exception as e:
        print(f"[FATAL] Failed to initialize arXiv handler: {e}")
        return

    # Check if using default query
    if args.query == DEFAULT_SEARCH_QUERY:
        print(f"[INFO] No query provided. Using default search: '{args.query}'")

    # Perform search
    try:
        papers = arxiv_handler.search(args.query, args.max_results)
    except Exception as e:
        print(f"[ERROR] Search failed: {e}")
        print("This often means the arXiv server is temporarily overloaded (HTTP 503).")
        print("Please wait a few minutes and try again.")
        return

    # Display results
    if papers:
        print(f"\n[SUCCESS] Found {len(papers)} papers\n")

        for i, paper in enumerate(papers, 1):
            try:
                display_paper_info(arxiv_handler, paper, i, len(papers))
            except Exception as e:
                print(f"[WARNING] Failed to display paper {i}: {e}")
                continue

        # Download top paper if requested
        if not args.no_download:
            print("\n" + "="*50)
            print("--- Attempting to Download Top Paper ---")

            try:
                downloaded_path = arxiv_handler.download_top_paper(papers)
                if downloaded_path:
                    print(f"\n[SUCCESS] PDF successfully saved to: {downloaded_path}")
                else:
                    print("\n[WARNING] Failed to download paper. Check your network connection.")
            except Exception as e:
                print(f"\n[ERROR] Download failed: {e}")
        else:
            print("\n[INFO] Skipping download as --no-download flag was used.")
    else:
        print("[INFO] No papers found matching the search query.")


if __name__ == "__main__":
    main()
