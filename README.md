<p align="center">
  <h1 align="center">🍄 Hierion-Matadisco</h1>
  <p align="center"><strong>Decentralized data discovery records from Project Hierion — published to the <a href="https://github.com/vmx/matadisco">Matadisco</a> network over AT&nbsp;Protocol.</strong></p>
  <p align="center">
    <a href="https://github.com/Project-Hierion/hierion-matadisco/actions/workflows/ci.yml"><img src="https://github.com/Project-Hierion/hierion-matadisco/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
    <img src="https://img.shields.io/badge/python-3.10%2B-blue.svg" alt="Python 3.10+">
    <a href="https://pds.project-hierion.org"><img src="https://img.shields.io/badge/PDS-pds.project--hierion.org-6d4aff.svg" alt="PDS"></a>
    <a href="https://pdsportal.project-hierion.org"><img src="https://img.shields.io/badge/Portal-pdsportal.project--hierion.org-6d4aff.svg" alt="Portal"></a>
    <a href="https://github.com/vmx/matadisco"><img src="https://img.shields.io/badge/network-Matadisco-%23FF6600.svg" alt="Matadisco"></a>
  </p>
</p>

---

## Overview

This repository contains the producer pipeline for publishing two kinds of records to the [Matadisco](https://github.com/vmx/matadisco) network — a decentralized data discovery network built by the IPFS Foundation on AT Protocol (the same protocol Bluesky runs on). Think of Matadisco as a card catalog for datasets: anyone can publish lightweight records pointing to data resources, and anyone can discover them without a central gatekeeper.

We publish:

1. **LLMDataHub datasets** — license-audited, fully attributed dataset metadata from our reorganized fork of LLMDataHub
2. **CADMIES concepts** — knowledge-graph concepts (636 planned) from the CADMIES project, linked to public gateway concept cards

## Live Infrastructure

| Service | URL | What it does |
|---------|-----|--------------|
| PDS | [pds.project-hierion.org](https://pds.project-hierion.org) | Self-hosted ATProto data server holding all published records |
| Portal | [pdsportal.project-hierion.org](https://pdsportal.project-hierion.org) | Indexer + API + frontend for browsing our published records |

## Quick Start

```bash
git clone https://github.com/Project-Hierion/hierion-matadisco.git
cd hierion-matadisco
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env    # fill in credentials when ready to publish

# Validate all shipped records — offline, no credentials needed
python scripts/matadisco_producer.py --validate --dir docs/records/
```

## Records

Two custom Lexicons (namespace `org.project-hierion.*`), both extending the base [`cx.vmx.matadisco`](https://github.com/vmx/matadisco/blob/main/lexicons/cx.vmx.matadisco.json) record:

| Lexicon | Content | Example |
|---------|---------|---------|
| `org.project-hierion.llmdatahub` | Dataset records (name, organization, authors, license, attribution, source) | see [schema doc](docs/schema/llmdatahub-schema.md) |
| `org.project-hierion.cadmies` | Concept records (name, ID, definition, domains, source) | [anattā](docs/records/test-concept-anatta.json) |

Every record carries the base Matadisco fields (`$type`, `resource`, `publishedAt`, `tags`) plus its custom payload block.

## License Audit Policy

We only publish datasets with explicit open licenses: MIT, Apache 2.0, CC-BY, BSD, GPL. Anything ambiguous or restrictive is skipped — full attribution (authors, sources, license citations) is always included. See [docs/audit/license-audit.md](docs/audit/license-audit.md) for the full audit and [methodology](docs/audit/methodology.md).

## Testing

```bash
pip install pytest
pytest tests/ -v
```

Offline validator tests: all shipped records must pass Lexicon validation, malformed records must be rejected, loaders and rate-limit spread are covered. CI runs the same suite plus a full-record smoke validation on every push and PR.

## Development Workflow

```
License audit → prepare record → --validate → --dry-run → --publish → verify on network
```

Full procedure: [SOP — Matadisco Publishing](docs/operations/sop-matadisco-publishing.md). Contributions follow the same rigor: documented, validated, reproducible. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Repository Structure

```text
hierion-matadisco/
├── docs/
│   ├── audit/        # License audit + methodology
│   ├── experiments/  # Dated R&D session logs (the scientific record)
│   ├── lexicon/      # Lexicon definitions
│   ├── operations/    # Setup, manual run, publishing SOP
│   ├── records/      # Shipped example/test records
│   ├── research/     # Analyses (gdi-de, rate limits)
│   └── schema/       # Schema docs
├── scripts/          # matadisco_producer.py
├── data/             # Bulk record corpora (LLMDataHub, CADMIES)
├── tests/            # Offline pytest suite
└── .github/          # CI workflow
```

## Related Repositories

- [Matadisco](https://github.com/vmx/matadisco) — the network (IPFS Foundation, lexicon `cx.vmx.matadisco`)
- [LLMDataHub](https://github.com/Zjh-819/LLMDataHub) — upstream dataset catalog (our reorganized fork in-progress)
- [CADMIES](https://github.com/Project-Hierion/Hierion-CADMIES) — the knowledge graph behind our concepts
- [gdi-de-csw-to-atproto](https://github.com/KnutZH/gdi-de-csw-to-atproto) — reference producer

## Community & Collaboration

We are early adopters contributing non-geospatial content to perform trial runs of the network. Our process: design schema → share with vmx (Matadisco lead) for review → incorporate feedback → build test records → share for final review → publish officially.

**For science! =)**

## License

MIT — see [LICENSE](LICENSE).

## Acknowledgments

- vmx and the IPFS Foundation for building Matadisco
- The AT Protocol team for the underlying infrastructure
- All dataset authors and contributors — we credit you fully

🍄 *The mycelium publishes.*
