# Contributing to Hierion-Matadisco

Thank you for your interest in contributing to Project Hierion's Matadisco producer! This document provides guidelines for contributing to the repository.

## What This Project Does

This repository contains the producer pipeline for publishing **CADMIES knowledge-graph concept records** to [Matadisco](https://github.com/vmx/matadisco), a decentralized data discovery network built by the IPFS Foundation on AT Protocol.

*Scope note (2026-12-16):* following the initial evaluation of the system, the project publishes concept records only; the dataset record type (`org.project-hierion.llmdatahub`) remains in the repository as historical record and a reusable schema pattern, having completed its full production lifecycle.

## Ways to Contribute

### Report Issues
- Open an issue for bugs, feature requests, or questions
- Provide clear steps to reproduce bugs
- Include relevant logs or error messages

### Suggest Improvements
- Propose changes by opening an issue describing your suggestion
- Keep suggestions scoped to one topic per issue

### Submit Pull Requests
1. Fork the repository and create a feature branch
2. Make your changes with clear, conventional commit messages
3. Ensure the full test suite passes: `pytest tests/ -v`
4. Ensure any new or changed records pass offline validation: `python scripts/matadisco_producer.py --validate --dir docs/records/`
5. CI runs the same checks on every push and pull request - your PR must pass CI
6. Add a Version History row to any documentation file you change
7. Do not rewrite historical (dated) records; supersede them with new records

## Development Setup

```bash
git clone https://github.com/Project-Hierion/hierion-matadisco.git
cd hierion-matadisco
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
pip install pytest
```

## Testing

Run the full offline test suite:

```bash
pytest tests/ -v
```

The suite covers record validation (positive and negative cases), lexicon loading, mutation gating, and rate-limit spreading. Continuous integration runs the suite plus full-record smoke validation on every push and PR.

## Documentation Conventions

- Dated files use `YYYY-MM-DD` prefixes
- Every documentation file ends with a Version History table - add a row when you change a file
- Experiment logs and audit records are historical and append-only: never rewrite them, supersede them
- Zulu (UTC) timestamps with both date and time where precision matters

## Code of Conduct

This project follows a [Contributor Covenant Code of Conduct](CODE_OF_CONDUCT.md). By participating, you agree to uphold this code.