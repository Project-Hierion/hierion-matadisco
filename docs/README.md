# Documentation — Hierion-Matadisco

This directory contains all documentation for the Matadisco producer. Everything is plain Markdown; keep it that way.

## Directory Map

| Directory | Contents |
|-----------|----------|
| `audit/` | License audit results and methodology — what we publish and why |
| `experiments/` | Dated R&D session logs — the scientific record, append-only |
| `lexicon/` | Lexicon JSON definitions (`org.project-hierion.llmdatahub`, `org.project-hierion.cadmies`) |
| `operations/` | Setup, manual run, and the publishing + license-audit SOPs |
| `records/` | Shipped example/test records (see `examples/` for more) |
| `research/` | Analyses: reference-producer study, ATProto rate-limit strategy |
| `schema/` | Human-readable schema docs for both record types |

## Start Here

1. [Operations: Setup](operations/setup.md) — environment setup
2. [Operations: Manual Run](operations/manual-run.md) — validate, dry-run, publish
3. [Schema: LLMDataHub datasets](schema/llmdatahub-schema.md) / [Schema: CADMIES concepts](schema/cadmies-schema.md)
4. [SOP: Matadisco Publishing](operations/sop-matadisco-publishing.md) — the full workflow
5. [SOP: License Audit](operations/sop-license-audit.md) — pass/skip criteria for datasets

## Conventions

- Dated files use `YYYY-MM-DD` prefixes; experiment logs additionally carry a session description
- Every doc ends with a Version History table — add a row when you change a file
- Experiment logs and audit records are historical and append-only: never rewrite them, supersede them
- Zulu (UTC) timestamps with both date and time where precision matters

## Version History

*(Rows dated before the earliest recoverable commit on this clone (2026-12-15T03:52Z) predate the repo's recoverable commit history; exact times were not recorded and are not fabricated - Zulu datetime law, 2026-12-16T00:58Z.)*

| Date | Version | Changes |
|------|---------|---------|
| 2026-12-15T20:25Z | 1.0 | Initial docs index |
