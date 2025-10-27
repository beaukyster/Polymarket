# Contributing to Polymarket Bet Aggregator

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/YOUR_USERNAME/polymarket-aggregator.git`
3. Create a branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Test your changes thoroughly
6. Commit with clear messages
7. Push to your fork
8. Open a Pull Request

## Development Setup

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Code Style

### Python (Backend)
- Follow PEP 8 style guidelines
- Use type hints where appropriate
- Add docstrings to functions and classes
- Keep functions focused and single-purpose

### JavaScript/React (Frontend)
- Use ES6+ features
- Follow React best practices
- Use functional components with hooks
- Keep components small and reusable

## Testing

Before submitting a PR:

1. **Backend**: Run the test script
   ```bash
   cd backend
   python test_api.py
   ```

2. **Frontend**: Test the UI
   - Check all three tabs (Largest Bets, High Volume, Whale Watch)
   - Test filtering functionality
   - Verify responsiveness on mobile

3. **Integration**: Test the full stack
   - Ensure frontend connects to backend
   - Verify data loads correctly
   - Check for console errors

## Pull Request Guidelines

### PR Title Format
- `feat: Add new feature`
- `fix: Fix bug description`
- `docs: Update documentation`
- `style: Code style changes`
- `refactor: Code refactoring`
- `test: Add tests`
- `chore: Maintenance tasks`

### PR Description
Include:
- What changes were made
- Why the changes are necessary
- Screenshots (for UI changes)
- Related issue numbers

### Checklist
- [ ] Code follows project style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex code
- [ ] Documentation updated
- [ ] No new warnings generated
- [ ] Tests pass
- [ ] Works on mobile and desktop

## Feature Requests

Have an idea? Open an issue with:
- Clear description of the feature
- Use case/benefit
- Proposed implementation (if any)
- Screenshots/mockups (if applicable)

## Bug Reports

Found a bug? Open an issue with:
- Clear, descriptive title
- Steps to reproduce
- Expected behavior
- Actual behavior
- Screenshots (if applicable)
- Environment details (OS, browser, versions)

## Code of Conduct

### Our Standards
- Be respectful and inclusive
- Accept constructive criticism
- Focus on what's best for the community
- Show empathy towards others

### Unacceptable Behavior
- Harassment or discriminatory language
- Trolling or insulting comments
- Publishing others' private information
- Other unprofessional conduct

## Questions?

Feel free to:
- Open an issue for discussion
- Reach out to maintainers
- Join our community discussions

## Recognition

Contributors will be:
- Listed in the project README
- Mentioned in release notes
- Credited in documentation

Thank you for contributing! 🎉
