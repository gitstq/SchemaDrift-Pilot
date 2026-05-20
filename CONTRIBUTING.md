# Contributing to SchemaPilot

First off, thank you for considering contributing to SchemaPilot! 🎉

## How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in [Issues](../../issues)
2. If not, create a new issue with:
   - Clear title and description
   - Steps to reproduce
   - Expected vs actual behavior
   - Your environment (Python version, OS, database type)

### Suggesting Features

1. Open an issue with the tag `enhancement`
2. Describe the feature and why it would be useful
3. Include examples of how it would be used

### Submitting Changes

1. Fork the repository
2. Create a feature branch (`git checkout -b feat/amazing-feature`)
3. Make your changes
4. Add tests if applicable
5. Commit with conventional commits:
   - `feat:` new feature
   - `fix:` bug fix
   - `docs:` documentation update
   - `refactor:` code refactoring
   - `test:` adding tests
6. Push to your branch
7. Open a Pull Request

### Development Setup

```bash
# Clone the repo
git clone https://github.com/gitstq/SchemaPilot.git
cd SchemaPilot

# Install in development mode
pip install -e .

# Run tests
python -m pytest tests/
```

### Code Style

- Follow PEP 8
- Use type hints where possible
- Add docstrings to all public functions and classes
- Keep functions focused and small

Thank you for your contributions! 🙏
