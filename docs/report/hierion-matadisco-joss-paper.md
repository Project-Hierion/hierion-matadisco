# Hierion-Matadisco: an AT Protocol producer and discovery stack for the Matadisco decentralized data-discovery network

**Document ID:** HM-JP-001
**Version:** 1.2 (JOSS-oriented draft)
**Date:** 2026-12-16
**Authors:** Project Hierion (independent research collective)
**Repository:** https://github.com/Project-Hierion/hierion-matadisco
**Archive DOI:** to be minted (tagged GitHub release archived on Zenodo at review conclusion, per JOSS policy)
**License:** MIT (repository and this paper)

## Summary

Hierion-Matadisco is a Python-based producer pipeline and companion discovery stack for publishing structured metadata records to the Matadisco network, a decentralized data-discovery system built on AT Protocol by the IPFS Foundation. The software implements the complete record lifecycle for the network's `cx.vmx.matadisco` record type: offline validation, preview, batch publication with adaptive rate-limit handling, listing, and mutation (edit and delete) under a structurally enforced provenance model. It ships with two custom Lexicon schema extensions (`org.project-hierion.cadmies` for knowledge-graph concept records, `org.project-hierion.llmdatahub` for dataset records), a 22-test offline suite enforcing both positive and negative validation cases, and continuous integration validating every shipped record on each push and pull request. Alongside the producer, the repository documents a complete reference deployment — a self-hosted AT Protocol Personal Data Server and an independent discovery portal — enabling research groups to publish scholarly metadata to a federated network without dependence on a central custodian.

## Statement of need

Discoverability remains a rate-limiting step in the reuse of research data and knowledge artifacts. Metadata about datasets is typically fragmented across institutional catalogs and commercial repository platforms; in each case discovery depends on the continued operation and indexing policies of a single operator. Matadisco addresses this by moving dataset descriptions onto AT Protocol, so that discovery becomes a property of an open, federated network rather than of any one host. However, participating in that network as a producer currently requires assembling several non-trivial pieces: a federated-compatible data server, schema-conformant record generation, mutation handling with a defensible audit trail, and rate-limit-aware publishing against the protocol's documented limits.

Hierion-Matadisco fills this gap. Its target audience is research groups, digital-library maintainers, and independent infrastructure projects that (a) maintain structured metadata collections — knowledge graphs, dataset catalogs, institutional archives — and (b) wish to publish them to the Matadisco network under their own identity and hosting, rather than through a third-party account. The software lowers the participation barrier from a multi-component systems build to a documented pipeline with conventional command-line ergonomics (`--validate`, `--dry-run`, `--publish --spread`, `--list`, `--edit/--delete --reason`). To our knowledge, it is among the first documented non-geospatial producer stacks for the network with a self-hosted data server, complementing the upstream geospatial reference producers.

Three design decisions distinguish the software from a simple API wrapper:

1. **Schema-driven validation.** Validation rules are not hand-written per schema; the producer loads the Lexicon JSON definitions at runtime and derives required-field, type, nesting, and constraint checks from them. Because the documentation, the schema files, and the validator are the same artifacts, an entire class of schema/code/doc drift failures is eliminated. The test suite includes negative cases and a dispatch regression guard reflecting a real defect caught during development (custom record sections silently bypassing validation when dispatch keyed on a constant top-level type).
2. **Structural provenance.** Every mutation requires a stated reason and a live fetch of the record's current state before any change is issued; each mutation appends to an append-only, version-controlled JSON Lines ledger (before-state, after-state, reason, timestamp, resulting identifier). Deletion never erases history and correction never rewrites it. This implements, at the producer layer, the update and retraction semantics that decentralized metadata networks need and currently lack at the protocol level.
3. **Sovereign but reproducible deployment.** The repository documents a full deployment — self-hosted data server behind a hardened TLS proxy, plus an independent portal (paginated indexer into an idempotent SQLite store; REST search/retrieval/statistics API; dependency-free frontend) that consumes the data server exclusively through public read APIs. Every build phase of the reference deployment is closed against a pre-registered verification matrix retained in the repository, providing a scrutiny-ready operational record rather than unevidenced claims.

The software was developed for, and is in production use by, the Project Hierion research collective, which publishes concept records from the CADMIES knowledge graph (a 636-concept corpus in preparation for bulk publication). Following the initial evaluation, the project's publication scope was narrowed to concept records only; the dataset record type remains fully supported as a reusable schema pattern, having completed its own production lifecycle including a provenance-logged retraction.

## Research impact and significance

**Problem framing (human contribution).** Decentralized data-discovery networks leave record mutation semantics, schema-validation drift, and self-hosted deployment to each producer. This software addresses those three gaps with code-enforced provenance (reason-gated, fetch-gated, append-only ledger), runtime Lexicon-driven validation, and a fully documented sovereign deployment - design decisions analyzed and root-caused in the accompanying records, including a validation dispatch defect whose fix is locked in by regression tests.


**Realized impact to date.** In production use since 2026-12-15 as the primary publication stack for CADMIES concept records (knowledge-graph corpus, 636 concepts in preparation for bulk publication). Independent federation measurements of a self-hosted AT Protocol PDS (relay crawl confirmed ~7h after go-live; relay-side ingestion absence verified) - a negative result with direct bearing on equitable participation in federated discovery networks. The full technical record, operations documentation, and provenance ledger ship with the repository.


**Credible near-term significance.** (a) Bulk publication of the 636-concept corpus exercises the full pipeline at scale; (b) the mutation/provenance pattern is the reference case the upstream Matadisco maintainer has repeatedly solicited for the network's update-semantics design; (c) the design pattern is directly transferable to institutional public-data corpora with stable, versioned, HTTP-addressable resources - precisely the producer profile the network aims to enable.

## State of the field

Decentralized data publication is an active area spanning several protocols and ecosystems, including IPFS/IPLD content addressing and federated social protocols. Within AT Protocol specifically, Matadisco (upstream: github.com/ipfs-fdn/matadisco, lexicon cx.vmx.matadisco) defines the record model and publishes geospatial reference producers (gdi-de-csw-to-atproto, sentinel-to-atproto) alongside firehose-consuming viewers (matadisco-viewer, matadisco-geo-viewer). Existing guidance from the upstream maintainer covers record-shaping best practices (sparse top-level properties, tag-matched payload keys, reverse-domain custom schemas, record-key conventions for idempotent updates) and rate-limit behavior, but predates complete third-party deployments of the kind described here.

Hierion-Matadisco relates to this landscape as a consumer and implementer rather than a competitor: it publishes conformant records to the existing network schema, extends it through the protocol's sanctioned custom-section mechanism rather than by forking, and contributes an operational reference for pieces the upstream ecosystem leaves to producers — self-hosted deployment, mutation provenance, and independent portal indexing. Its portal is deliberately minimal and dependency-light by comparison with general-purpose ATProto indexing services, trading scale for auditability and single-operator deployability.

## Key features

- **Producer** (`scripts/matadisco_producer.py`, ~600 lines, Python ≥3.10; requests, python-dotenv, pydantic): validate / dry-run / publish (single or directory batch) / list / edit / delete; randomized inter-request delay spreading (`--spread`) that acts on server-reported rate-limit headers; credentials via environment configuration, never embedded in code or records.
- **Lexicon validator** (`scripts/lexicon_validator.py`): runtime loading of Lexicon JSON definitions with recursive type, required-field, array-item, constraint, and URI-shape checks; section-presence dispatch.
- **Schemas**: two versioned Lexicons extending the Matadisco base record; human-readable schema documentation and a secret-free configuration template ship in the repository.
- **Provenance ledger**: append-only JSON Lines mutation log (committed to the repository) capturing before-state, after-state, reason, UTC timestamp, and resulting AT-URI for every mutation; enforcement in code at both the command gate and the ledger writer.
- **Tests and CI**: 22-test pytest suite (positive validation, negative/adversarial validation, mutation gating, dispatch regression, rate-limit spreading); GitHub Actions workflow validating all shipped records and running the full suite on every push and pull request.
- **Documented deployment**: operations documentation covering server bring-up, TLS-edge configuration and hardening, publishing and mutation standard operating procedures, license-audit policy for published material, and dated verification records for each build phase.

## Experience and availability

The stack has operated in production since December 2026, publishing concept records publicly retrievable over HTTPS from the project's self-hosted data server (pds.project-hierion.org) and browsable via the project portal (pdsportal.project-hierion.org). The complete source, schemas, tests, ledger, and operations documentation are openly available under MIT. Installation follows the repository quick start (virtual environment, requirements install, configuration template copy); offline validation runs without credentials, enabling evaluation of the software without any network commitment.

## Conflict of interest

The authors declare no competing interests. The software is independent, unfunded research; it references, but is not affiliated with, the IPFS Foundation or the upstream Matadisco project. Upstream maintainer guidance was received through public issue threads and correspondence, cited in the repository documentation.

## AI Usage Disclosure

Generative AI assistance was used in the development of this software and the preparation of this paper, as follows:

- **Tool:** Proton Lumo (AI assistant), used as a development collaborator by the human author throughout 2026.
- **Where used:** (a) co-development of the producer and validator code, tests, and deployment scripts; (b) drafting and revision of documentation and operations records; (c) drafting assistance for this paper, from outline through prose. All generated material was subject to human review, correction, and validation before adoption.
- **Human authorship assertion:** The human author (The Gardener) made all core design decisions - the provenance model, the schema-driven validation approach, the deployment architecture, the scoping decisions - reviewed and validated all AI-assisted outputs, executed and verified all network operations, and authored all public communications and version-control commits personally. The scientific judgments, defect analyses, and federation observations reported here were verified against live systems by the human author.


## Eligibility note

This software has been publicly developed at the repository URL since 2026-07-31, with public commits, releases, and issue-tracker engagement on the upstream Matadisco repository throughout. The version-control history prior to 2026-12-15 includes the original public development era; the repository has therefore satisfied the Journal's six-month public-development requirement as of 2027-01-31.
## References

- IPFS Foundation. Matadisco — decentralized data discovery on AT Protocol. github.com/ipfs-fdn/matadisco. Base lexicon: cx.vmx.matadisco.
- Bluesky PBC. AT Protocol documentation: DIDs, Personal Data Servers, Lexicons, XRPC, relays, rate limits. docs.bsky.app.
- Zierhn, K. gdi-de-csw-to-atproto — reference producer for Matadisco. github.com/KnutZH/gdi-de-csw-to-atproto.
- vmx (V. Mische). Matadisco guidance and best practices, public issue threads #17, #19 (2026) and upstream best-practices write-up (PR #22).
- Wilkinson, M. D., et al. The FAIR Guiding Principles for scientific data management and stewardship. Scientific Data 3, 160018 (2016).
- Project Hierion. Hierion-Matadisco repository: operations documentation, verification records, provenance ledger. github.com/Project-Hierion/hierion-matadisco.

## Document control

| Date | Version | Changes |
|---|---|---|
| 2026-12-16 | 1.0 | Initial JOSS-oriented draft (statement of need; software-focused per JOSS review criteria) |
| 2026-12-16 | 1.1 | AI usage disclosure, eligibility note, and impact-and-significance section added per JOSS 2026 policy updates |
| 2026-12-16 | 1.2 | Eligibility note corrected: public development history runs from 2026-07-31 (prior note understated the public record) |
