# Contributing to ArXiv Papers

First off, thank you for considering contributing to ArXiv Papers! It's people like you that make ArXiv Papers such a great tool.

## Code of Conduct

This project and everyone participating in it is governed by our Code of Conduct. By participating, you are expected to uphold this code.

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check the issue list as you might find out that you don't need to create one. When you are creating a bug report, please include as many details as possible:

* **Use a clear and descriptive title**
* **Describe the exact steps which reproduce the problem**
* **Provide specific examples to demonstrate the steps**
* **Describe the behavior you observed after following the steps**
* **Explain which behavior you expected to see instead and why**
* **Include screenshots and animated GIFs if possible**
* **Include your Python version and OS**

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, please include:

* **Use a clear and descriptive title**
* **Provide a step-by-step description of the suggested enhancement**
* **Provide specific examples to demonstrate the steps**
* **Describe the current behavior and expected behavior**
* **Explain why this enhancement would be useful**

### Pull Requests

* Fill in the required template
* Follow the Python PEP 8 style guide
* Include appropriate test cases
* Update documentation as needed
* End all files with a newline

## Development Setup

### Prerequisites
- Python 3.9 or higher
- pip or conda
- git

### Getting Started

1. **Fork the repository**
   ```bash
   git clone https://github.com/csv610/arxiv-papers.git
   cd arxiv-papers
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   pip install -e ".[dev]"  # Install in development mode with dev dependencies
   ```

4. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

### Making Changes

1. **Write your code** following these guidelines:
   - Follow PEP 8 style guide (use `black` for formatting)
   - Add type hints to all functions
   - Write comprehensive docstrings
   - Keep functions focused and readable

2. **Write tests** for any new functionality:
   - Add tests to `test_arxiv_papers.py`
   - Ensure tests cover both happy path and error cases
   - Run tests to verify they pass

3. **Update documentation**:
   - Update README.md if adding user-facing features
   - Update docstrings for code changes
   - Update CHANGELOG.md under "Unreleased" section

### Testing Your Changes

```bash
# Run all tests
python -m unittest test_arxiv_papers -v

# Run specific test class
python -m unittest test_arxiv_papers.TestArxivPapersSearch -v

# Run with coverage
pip install coverage
coverage run -m unittest test_arxiv_papers
coverage report -m

# Check code style
black --check .
flake8 .

# Type checking
mypy arxiv_papers.py
```

### Code Style

We follow PEP 8 style guide with some additions:

```python
# Good - clear, type-hinted, documented
def search(self, query: str, max_results: Optional[int] = None) -> List[arxiv.Result]:
    """
    Search for papers on arXiv.

    Args:
        query: Search query string
        max_results: Maximum results to return

    Returns:
        List of arxiv.Result objects

    Raises:
        ValueError: If query is invalid
    """
    if not query:
        raise ValueError("Query must be non-empty")
    return self.client.search(query, max_results)

# Bad - unclear, missing types, no documentation
def search(query, max_results=None):
    if query:
        return self.client.search(query, max_results)
```

### Docstring Format

We use Google-style docstrings:

```python
def method_name(param1: str, param2: int) -> bool:
    """
    Brief description of what the method does.

    Longer description explaining behavior, edge cases, and usage.
    Can span multiple lines.

    Args:
        param1: Description of param1
        param2: Description of param2

    Returns:
        Description of return value

    Raises:
        ValueError: When param1 is empty
        TypeError: When param2 is not an integer

    Example:
        >>> result = method_name("test", 42)
        >>> print(result)
        True
    """
```

## Commit Messages

Write clear and descriptive commit messages:

```
Add feature X to improve performance

- Explain what the change does
- Explain why the change was needed
- Reference any related issues: Fixes #123, Related to #456
```

**Good:**
- "Fix path traversal vulnerability in filename generation"
- "Add exponential backoff retry logic for API rate limiting"
- "Improve error messages for better debugging"

**Bad:**
- "Fix bug"
- "Update code"
- "Changes"

## Pull Request Process

1. **Update your fork**
   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

2. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```

3. **Create pull request** on GitHub
   - Provide clear description of changes
   - Reference related issues
   - Include screenshots for UI changes
   - Ensure all tests pass

4. **Address feedback**
   - Respond to review comments
   - Make requested changes
   - Push updates (don't force push)

5. **Merge**
   - Maintainers will merge once approved
   - Ensure CI/CD checks pass

## Development Checklist

Before submitting your PR, make sure:

- [ ] Code follows PEP 8 style guide
- [ ] All functions have type hints
- [ ] All public functions have docstrings
- [ ] New functions have unit tests
- [ ] All tests pass (`python -m unittest test_arxiv_papers -v`)
- [ ] Code coverage is maintained or improved
- [ ] Documentation is updated if needed
- [ ] CHANGELOG.md is updated with your changes
- [ ] Commit messages are clear and descriptive
- [ ] No debugging code or print statements left
- [ ] No hardcoded values or magic numbers

## Common Patterns

### Logging

```python
# Do this
self.logger.info(f"Successfully retrieved {len(papers)} papers")
self.logger.warning(f"API returned status {status}")
self.logger.error(f"Failed to download: {e}")

# Not this
print("Success")  # Don't use print
print(f"Debug: {papers}")  # Don't leave debug prints
```

### Error Handling

```python
# Do this - specific exceptions
try:
    os.makedirs(directory)
except (OSError, PermissionError) as e:
    self.logger.error(f"Cannot create directory: {e}")
    raise

# Not this - too broad
try:
    os.makedirs(directory)
except Exception as e:  # Catches too much!
    raise
```

### Type Hints

```python
# Do this
def search(self, query: str, max_results: Optional[int] = None) -> List[arxiv.Result]:
    pass

def process_paper(paper: arxiv.Result) -> Dict[str, Any]:
    pass

# Not this
def search(self, query, max_results=None):  # Missing types
    pass
```

## Resources

- [PEP 8 Style Guide](https://www.python.org/dev/peps/pep-0008/)
- [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html)
- [Type Hints Documentation](https://docs.python.org/3/library/typing.html)
- [arXiv API Documentation](https://arxiv.org/help/api/user-manual)

## Questions?

Feel free to:
- Open an issue with your question
- Email the maintainers
- Check existing issues and documentation

Thank you for contributing! 🎉
