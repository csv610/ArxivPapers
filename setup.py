"""
Setup configuration for ArXiv Papers package.

Allows installation via: pip install -e .
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

setup(
    name="arxiv-papers",
    version="1.0.0",
    author="Chaman Singh Verma",
    author_email="csv610@gmail.com",
    description="Robust Python library for searching and downloading arXiv papers with comprehensive error handling",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/csv610/arxiv-papers",
    project_urls={
        "Bug Tracker": "https://github.com/csv610/arxiv-papers/issues",
        "Documentation": "https://github.com/csv610/arxiv-papers#readme",
        "Source Code": "https://github.com/csv610/arxiv-papers",
        "Changelog": "https://github.com/csv610/arxiv-papers/blob/main/CHANGELOG.md",
    },
    license="MIT",
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Natural Language :: English",
        "Operating System :: OS Independent",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Internet",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: Software Development :: Libraries",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering",
        "Typing :: Typed",
    ],
    keywords=[
        "arxiv",
        "research",
        "papers",
        "pdf",
        "download",
        "api",
        "search",
        "machine-learning",
    ],
    py_modules=["arxiv_papers"],
    python_requires=">=3.9",
    install_requires=[
        "arxiv>=2.0.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "coverage>=7.0.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
        ],
        "docs": [
            "sphinx>=5.0.0",
            "sphinx-rtd-theme>=1.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "arxiv-search=search_arxiv_articles:main",
        ],
    },
    include_package_data=True,
    zip_safe=False,
)
