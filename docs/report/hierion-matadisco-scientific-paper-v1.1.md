# A Self-Hosted AT Protocol Producer and Discovery Stack for Decentralized Scientific Data Discovery: Design, Deployment, and Federation Observations of the Hierion-Matadisco System

**Document ID:** HM-SP-001
**Version:** 1.1 (submission draft)
**Date:** 2026-12-16
**Authors:** Project Hierion (independent research collective)
**Artifact:** https://github.com/Project-Hierion/hierion-matadisco (MIT)
**Live services:** https://pds.project-hierion.org · https://pdsportal.project-hierion.org
**Data availability:** all records are publicly retrievable from the live PDS; the complete provenance ledger and verification documentation ship with the repository.

---

## Abstract

Matadisco is a decentralized data discovery network built on AT Protocol by the IPFS Foundation: lightweight, signed records describing data resources are published to Personal Data Servers (PDSes) and become discoverable without a central index or gatekeeper. We report the design, implementation, and operational evaluation of **Hierion-Matadisco**, a complete producer and hosting stack for this network: (1) a self-hosted PDS running the official reference implementation; (2) a publishing pipeline with schema-driven, Lexicon-based validation; (3) a structurally enforced provenance model for record mutation — mandatory stated reason, fetch-before-mutate, and an append-only, publicly committed mutation ledger; and (4) an independent discovery portal (indexer → SQLite → REST API → web frontend) consuming the PDS exclusively through public read APIs. Every build phase was closed against a pre-registered verification matrix; all matrices completed with every check passing. Six defects encountered during the work are reported with root causes, including a validator dispatch blind spot in which custom payload sections silently bypassed schema validation — a failure mode detectable only by negative testing, with implications for schema-validation practice generally. We further report federation observations: the official ATProto relay crawler autonomously discovered and read the deployment's event stream via the public PLC directory within approximately seven hours of go-live, yet — verified empirically and reported here as a negative result — the relay does not ingest self-hosted accounts into the network view, leaving records retrievable from their authoritative PDS but invisible to firehose-consuming applications. We argue this constitutes a measurable adoption barrier for self-hosted participation in federated discovery networks, and that producer-side provenance ledgers provide the mutation/update semantics such networks currently lack. The work is offered as a documented, reproducible reference deployment for decentralized scientific data publication.

**Keywords:** decentralized data discovery; AT Protocol; federated networks; data provenance; persistent identifiers; open science; reproducibility; IPFS

---

## 1. Introduction

The discoverability of scientific data remains a rate-limiting step in its reuse. Metadata about datasets is typically fragmented across institutional catalogs, general-purpose repository platforms operated by large commercial entities, and ad-hoc listings; in each case discovery depends on the continued operation, indexing policies, and goodwill of a central operator. Matadisco (IPFS Foundation) proposes an alternative aligned with the decentralized web movement: dataset descriptions are published as signed records on AT Protocol — the federated protocol underlying Bluesky — so that discovery becomes a property of an open network rather than of any single custodian.

Participation in such a young network raises practical research questions that can only be answered by building and operating a real deployment: What does a production-quality producer stack require? How can record mutation (correction, retraction) be handled with scientific integrity in a network whose base schema treats records as immutable? Does a self-hosted PDS actually participate in federation, or is self-hosting nominal?

This paper reports the complete Hierion-Matadisco system (Project Hierion, 2026) and its evaluation. **Scope note:** following the conclusion of the reported evaluation, the project narrowed its publication scope (2026-12-16) to concept records only; the dataset record type described herein was implemented, exercised in production through a full publication–retraction cycle, and retired from publication scope on completion of that demonstration. The system as described — including the dataset lane — is reported factually as built and tested. Contributions:

1. **A fully documented reference deployment** of a self-hosted ATProto producer stack for the Matadisco network, with all code, schemas, procedures, and verification records openly available (MIT).
2. **A provenance model for record mutation** — reason-gated edits and deletions, fetch-before-mutate enforcement, and an append-only mutation ledger committed to version control — providing the update semantics that decentralized discovery networks have identified as a design driver (upstream Matadisco issue tracker, 2026).
3. **Empirical federation measurements** of a self-hosted PDS: autonomous relay crawl confirmed; relay-side ingestion absence confirmed and quantified; ambient hostile scanning characterized.
4. **A reproducibility methodology** — pre-registered verification matrices, honest failure recording, and Zulu-timestamped atomic documentation — applied throughout, with all six encountered defects and their fixes reported.
5. **A taxonomy-pilot corpus**: initial concept records connecting a knowledge-graph research artifact (CADMIES) to the discovery network under custom, formally specified Lexicons.

The remainder of the paper covers background (§2), system design (§3), implementation (§4), methods of verification (§5), results including the federation observations (§6), discussion (§7), limitations and future work (§8), and conclusions (§9).

## 2. Background and related work

### 2.1 AT Protocol

AT Protocol (Bluesky PBC) is a federated social-network protocol centered on: **DIDs** (decentralized identifiers, principally did:plc registered in a public directory), **PDSes** (personal data servers holding signed record collections), **Lexicons** (JSON Schema-like type definitions namespaces under reverse-domain identifiers), **XRPC** (an HTTP query/procedure convention for Lexicon-defined interactions), and **relays** (aggregators consuming PDS event streams — com.atproto.sync.subscribeRepos — into network-wide firehoses consumed by indexers and applications such as Jetstream). A design premise is that identity and hosting are separable: a self-hosted PDS registers its service endpoint in the PLC directory and is, in principle, an equal federation peer.

### 2.2 Matadisco

Matadisco extends this substrate to data discovery. Its base Lexicon, cx.vmx.matadisco, defines a sparse record — a resource pointer (e.g., an ipfs:// content identifier), publication timestamp, tags, an optional preview, and tag-matched custom payload sections. Reference producers (geospatial metadata conversions) and an application ecosystem (firehose-fed viewers) exist upstream. The network explicitly invites third-party producers and third-party portals; the present work is, to our knowledge, among the first documented non-geospatial producer deployments with a self-hosted PDS.

### 2.3 Provenance in data publication

Standards bodies (e.g., W3C PROV; ISO 19115 lineage practice) treat provenance as first-class metadata. Decentralized records add a novel twist: the technical ability to delete or overwrite conflicts with the scientific norm that corrections should be traceable. Our design (§3.3) resolves this by making the mutation history itself a public, append-only, version-controlled artifact.

### 2.4 Motivating application context

The system was designed to publish two record types: concept records drawn from a research knowledge graph (636-concept corpus planned), and dataset records subject to an explicit open-license audit. Following the evaluation reported here, the project's publication scope was narrowed to concept records only (2026-12-16); the dataset type's full lifecycle — validation, publication, license-audit integration, and policy-motivated retraction under the provenance model — served as the in-production exercise of the mutation semantics (§6.3, F3) and is retained in the record as such. A motivating external observation: independent infrastructure projects pursuing national-scale public-data accessibility (e.g., Canada-oriented census-data efforts converting agency tables to versioned Parquet with hot/cold preservation tiers) exhibit precisely the stable, HTTP-addressable, versioned-resource profile that cx.vmx.matadisco records are designed to describe — suggesting broad applicability of the pattern beyond our corpus.

## 3. System design

### 3.1 Requirements

- **R1 Federation-native semantics:** genuine DID/TID/signature machinery (reference PDS implementation, not an emulation), so records are credibly consumable by third parties.
- **R2 Producer integrity:** no record reaches the network unvalidated; no mutation occurs without a stated reason and a captured before-state.
- **R3 Independent discoverability:** a portal that consumes only public read APIs — zero privileged coupling to the PDS.
- **R4 Minimal attack surface:** closed public account creation, rate and connection limits, no static file serving from the data plane, secrets strictly externalized.
- **R5 Repeatability:** every component and procedure reproducible from the public repository; every operational claim backed by a dated verification artifact.
- **R6 Cost discipline:** commodity single-host deployment; only SQLite-class storage; no managed services.

### 3.2 Architecture

The deployed topology comprises four planes:

1. **Edge plane** — a TLS-terminating reverse proxy with per-hostname certificates. Each public hostname is a distinct virtual host with exactly one server name and its own certificate; no virtual host serves static files (eliminating scanner-relevant attack surface); all upstreams are loopback.
2. **Data plane** — the PDS (official @atproto/pds, Node.js) on loopback, SQLite storage in WAL mode, event stream exposed to the internet through the proxy.
3. **Publication plane** — the producer: an offline-capable command-line tool implementing validate → dry-run → publish, plus mutation operations and ledger writing (§3.3).
4. **Discovery plane** — the portal: an indexer that paginates the PDS read API into an idempotent SQLite cache (upsert by AT-URI, tombstone on upstream deletion), a REST API (search, record retrieval, statistics, service metadata), and a dependency-free web frontend.

A pilot corpus of two concept records is live, publicly retrievable under the project DID (did:plc:hi2bqjcjennyfl2hlfrsbcqs), and indexed by the portal.

### 3.3 Provenance model (design contribution)

Mutations (edits and deletions) are governed by three rules enforced structurally in code rather than by operator discipline:

1. **Reason requirement.** The mutation interface refuses any edit or delete lacking a free-text reason; the reason is recorded in the ledger.
2. **Fetch-before-mutate.** Every mutation first retrieves the live record; non-existent or mismatched record keys abort the operation. This converts a class of silent, vacuous successes (mutating a superseded record key that technically satisfies the API) into loud failures.
3. **Append-only public ledger.** Each mutation appends a JSON Lines entry — UTC timestamp, action, collection, repository DID, record key, before-state, after-state, reason, resulting AT-URI — to a ledger committed to the public repository. Deletion does not erase history; correction does not rewrite it.

The ledger simultaneously serves as operational audit trail, scientific record, and a working reference implementation of the update semantics requested by the upstream network.

### 3.4 Schema-driven validation

Rather than hand-written validators duplicating schema knowledge (a known source of code/documentation/schema drift), the producer loads the Lexicon JSON definitions at runtime and derives required-field, type, recursion, and constraint checks from them. Two custom Lexicons (org.project-hierion.cadmies for concept records; org.project-hierion.llmdatahub for dataset records) extend the Matadisco base record; custom sections are dispatched to their section validators by section presence, while bare base records validate against the base Lexicon.

## 4. Implementation

| Component | Implementation notes |
|---|---|
| PDS | Official @atproto/pds reference server (v0.4.x line), configured through its documented programmatic configuration path with an externalized, access-restricted environment file; launch wrapper ensures single-source configuration and clean signal handling |
| Edge | nginx; per-hostname certificates (ACME issuer); deny-rule closing public account creation; request-rate zones (general XRPC and event stream) and per-IP concurrent-connection cap on the stream endpoint; long read timeouts and disabled buffering to accommodate legitimate crawler connections |
| Producer | Python ≥3.10; stdlib-plus-minimal dependencies; operations: --validate (offline), --dry-run, --publish (optional randomized-delay spreading across batches that acts on reported rate-limit headers), --list (read-only pagination), --edit/--delete (reason-gated, fetch-gated, ledger-writing) |
| Lexicon validator | Runtime loader over the Lexicon JSON files; required/type/array-item/constraint checks; URI-shape warnings; section-presence dispatch |
| Indexer | Python stdlib only; paginated com.atproto.repo.listRecords crawl; parameterized SQL only; versioned schema with metadata table; idempotent upsert; tombstoning; per-record error isolation with error-count exit code |
| Portal API | Flask; JSON-only error envelopes; strict input validation (query-length caps, record-key format checks); user-supplied LIKE wildcards escaped via an explicitly bound ESCAPE parameter; CORS restricted to the project origin; security headers |
| Frontend | Single-page vanilla HTML/CSS/JS, no frameworks, CDN, or build chain; all dynamic content escaped on render |
| CI | Repository-hosted workflow (Python 3.12): install, full validation of all shipped records, complete test suite — on every push and pull request |

Test suite at time of writing: 22/22 passing (producer behavior, Lexicon loading, positive and negative validation cases, mutation gates, dispatch regression guard, rate-limit spreading).

Deployment chronology (UTC, evidence-backed): PDS in production management 2026-12-15T01:35Z (environment survey); public reachability with dedicated TLS 2026-12-15T02:50Z; first corpus publications 2026-12-15T02:34–02:36Z; portal online and system-managed 2026-12-15T03:45Z; portal public 2026-12-15T04:05Z; security hardening gates live 2026-12-16T01:30Z; relay-crawl observation 2026-12-15T02:39:55Z (identified in logs during 2026-12-16 analysis); ingestion-absence verification 2026-12-16T02:16Z.

## 5. Methods: verification discipline

Scientific rigor was operationalized as follows, applied to every build phase and reported change:

1. **Pre-registration.** A written hypothesis and a verification matrix (check, expected result, then actual result) preceded every execution.
2. **Evidence-timed records.** All working records carry UTC (ISO 8601, Zulu) timestamps taken from evidence (live clocks, log entries, commit times); unrecorded historical times are stated as such and never fabricated.
3. **Honest negative results.** Failures, near-misses, and unfavorable findings are recorded with the same prominence as successes.
4. **Append-only history.** Dated records are never rewritten; corrections are new records.
5. **Whole-artifact change management.** Files are built and verified as complete units; no in-place splicing.
6. **Regression sampling.** Any edge-plane change is syntax-gated and followed by sampling unrelated production endpoints for collateral effects.

Phases and their matrices (all rows passed): (1) PDS bring-up; (2) public TLS termination; (3) maiden corpus publication with original-metadata preservation; (4) portal build with offline unit tests and live integration tests; (5) portal publication; (6) security hardening and federation reconnaissance.

Continuity note (recorded for completeness): an approximately one-month interruption of the project's cloud workspaces occurred mid-2026, after which the system was rebuilt to the specification documented here. The dates above pertain to the current, continuously operating deployment; superseded historical artifacts are preserved in the repository's append-only records with their original dates.

## 6. Results

### 6.1 Functional verification

All six phase matrices completed with every check passing. Highlights: corpus publication achieved a 3/3 validate→publish→public-retrieval roundtrip with source-metadata preservation (original publication timestamps retained verbatim; republication provenance embedded in attribution text); portal idempotency verified (re-run: zero duplicates); hostile-input robustness verified (injection probe escaped to a clean empty result; traversal rejected; malformed/oversized inputs rejected with correct status codes); service-restart persistence verified under production process management.

### 6.2 Security posture (operational measurements)

- Public account creation on the PDS is closed at the edge (denial rule returning 403), verified live, while existing-account authentication operates unaffected.
- Rate and connection controls verified live; ambient internet scanning of the public hostnames (version-control and content-management probes) was observed within one day of go-live and uniformly unsuccessful against the static-file-free data plane.
- A structural review rejected entryway (delegated-hosting) mode on third-party control-transfer grounds; it was not and will not be configured.

### 6.3 Federation observations (primary empirical result)

**Observation F1 — Autonomous discovery and crawl (positive).** The official ATProto relay crawler connected to the deployment's event stream (com.atproto.sync.subscribeRepos) at 2026-12-15T02:39:55Z, approximately seven hours after go-live, having located the PDS through the public PLC directory with no registration action on our part. A second independent stream consumer connected at 2026-12-15T02:28:47Z. Passive, directory-mediated discovery of self-hosted PDSes is therefore confirmed working in practice.

**Observation F2 — Absent relay-side ingestion (negative, verified).** Despite F1, as of 2026-12-16T02:16Z the production relay does not ingest the deployment's account into the network view: DID resolution and record retrieval against the relay return not-found, and a Jetstream subscription filtered to the record collection produced zero events over a sampled window. Corollary: firehose-consuming applications (including the network's principal third-party viewers) do not display self-hosted records; retrieval succeeds only from the authoritative PDS and derivative portals. This matches the caveat raised by the Matadisco lead (2026-07-31) regarding relay-side limits for self-hosted accounts, and elevates it from caveat to measured, reproducible status with timestamps.

**Observation F3 — Producer-side update semantics (demonstration).** The provenance model was exercised in production: a full corpus retraction (policy-motivated) and a corrective republication (schema-identification defect) were executed under reason-gating and fetch-gating, each producing complete ledger entries (captured before-states, stated reasons, resulting URIs), with the downstream indexer reflecting tombstones and replacements consistently. This constitutes a working, publicly auditable reference for the mutation use case the upstream network has repeatedly solicited (2026-09-07; 2026-12-11; issue tracker).

### 6.4 Defect record (all encountered defects, root-caused)

| # | Defect | Root cause | Resolution |
|---|---|---|---|
| D1 | Custom payload sections silently bypassed schema validation | Validator dispatch keyed on top-level  (constant for all records in the collection) rather than section presence | Presence-based dispatch; regression-guard test; principle recorded: validators are proven only by negative cases |
| D2 | SQL ESCAPE clause rejected | Literal escaping lost across construction layers | Fully positional parameter binding incl. explicitly bound escape character |
| D3 | New code appeared non-functional | Superseded manually started process held the service port | Exact-process cleanup; permanent: production process manager owns all long-running services |
| D4 | Operator session self-termination | Pattern-based process matching matched the operator's own invocation | Exact identifiers/paths; procedural note |
| D5 | One source record silently misclassified in the index | Pre-migration schema identifier carried in a source record | Corrected at source, on the network (delete + republish, prior URI tombstoned), and in the index; full ledger trail |
| D6 | Deletion nominally succeeded against a superseded record key | Mutation API satisfied by any syntactically valid key | Birthed the fetch-before-mutate rule (§3.3), making the class structurally impossible |

D1 and D6 generalize: both are instances where a system reported success while doing something other than what the operator believed — the failure mode negative testing and structural gating exist to eliminate.

## 7. Discussion

**Self-hosting is real but asymmetric.** F1/F2 together characterize current ATProto federation for small self-hosted participants: the protocol's directory-mediated discovery works exactly as designed, yet practical visibility — the property Matadisco exists to confer — is withheld at the relay layer. For a discovery network whose value proposition is decentralized participation, this asymmetry is a first-order adoption consideration. Candidate remedies involve network-side policy (relay accommodation for self-hosted accounts) or producer-side compromise (publication through main-network accounts, at the cost of hosting independence and provenance cleanliness). We report the measurement and defer the policy judgment to the network community.

**Provenance as network semantics.** The base discovery record treats published resources as pointers; real corpora require correction and retraction with intact history. Our ledger demonstrates that producer-side, version-controlled provenance provides this without any protocol change, and complements emerging upstream interest in companion record types for updates and release graphs.

**Schema-drift elimination.** Loading validation rules from the same Lexicon files that document the schema removes an entire drift class (we encountered its consequences twice: identifier typos and D1). We recommend runtime-schema-driven validation as default practice for ATProto producers.

**Frugality as rigor.** The complete stack operates on a single commodity host with SQLite storage and zero managed services, with all quality properties verified against production traffic. Lower operational complexity reduces both cost and the attack/dependency surface — relevant to labs seeking sovereign data publication.

**Threats to validity.** Corpus scale (two pilot records; a 636-record bulk publication is prepared) limits scale-related conclusions; the ingestion-absence observation is a point-in-time measurement of one relay's policy and may change; federation observations cover the early window since 2026-12-15.

## 8. Limitations and future work

1. **Bulk publication** of the full concept corpus (pipeline, spreading, idempotent record-key conventions ready).
2. ~~Dataset interface~~ in the portal — superseded by the 2026-12-16 scope decision (concept records only); the dataset type remains recognized by the indexer for historical records.
3. **Federation follow-up:** longitudinal monitoring of relay ingestion; engagement with the network community on self-hosted accommodation, with our measurement as evidence.
4. **Extended provenance semantics:** signed, cross-referencing update records, building on the ledger, as a candidate companion Lexicon.
5. **External replication:** a second, independent producer (institutional-scale public-data corpus) would test generality; early reconnaissance suggests suitable candidates exist.

## 9. Conclusions

We presented Hierion-Matadisco, a fully documented, reproducible, self-hosted producer and discovery stack for the Matadisco decentralized data-discovery network, with a code-enforced provenance model for record mutation and a schema-driven validation pipeline, evaluated phase-by-phase against pre-registered verification matrices with all defects reported. Empirically, we confirmed autonomous relay discovery of a self-hosted PDS while measuring the absence of relay-side ingestion — a negative result with direct bearing on equitable participation in federated discovery networks — and demonstrated producer-side provenance semantics as a working answer to the network's update-design question. All artifacts are open (MIT), and the system is live. We offer the deployment as a reference for research groups seeking sovereign, auditable publication of scientific data metadata into decentralized networks.

## Declarations

- **Competing interests:** none declared.
- **Funding:** none; independent research.
- **Ethics:** no human-subject data involved; all published records describe publicly available open-licensed material with full attribution, subject to an explicit open-license audit; the project does not publish material whose hosting depends on large commercial platforms (policy of 2026-12-15, applied retroactively by retraction with full ledger provenance).
- **Author contributions:** Project Hierion — design, implementation, verification, documentation.

## Scope decision record

Effective 2026-12-16, Hierion-Matadisco publishes CADMIES concept records exclusively. The dataset record type (org.project-hierion.llmdatahub) is retained in the repository as historical record and a reusable schema pattern, following its complete in-production lifecycle demonstration (publication, verification, and provenance-logged retraction). This is a forward-looking scoping decision and does not alter any historical result reported in this paper.

## Data and code availability

Repository (MIT): https://github.com/Project-Hierion/hierion-matadisco — producer, Lexicons, tests, CI, operations documentation, license-audit methodology, publication log, and the complete provenance ledger. Live corpus: retrievable from the PDS (https://pds.project-hierion.org) and portal (https://pdsportal.project-hierion.org). Deployment-relevant dates and verification matrices are preserved in the repository's dated records.

## References

1. IPFS Foundation. *Matadisco: decentralized data discovery on AT Protocol.* github.com/ipfs-fdn/matadisco (accessed 2026-12). Base Lexicon cx.vmx.matadisco.
2. Bluesky PBC. *AT Protocol documentation* (DIDs, PDSes, XRPC, Lexicons, relays). docs.bsky.app (accessed 2026-12).
3. vmx (V. Mische), Matadisco lead. Technical guidance and review, public issue threads #17, #19 (2026-07-31 – 2026-08-31); correspondence 2026-09-03 – 2026-12-11; best-practices contribution (upstream PR #22); technical writing on ATProto repository backfilling (2026-12-07). Referenced with permission implied by public posting.
4. Reference producers: gdi-de-csw-to-atproto (K. Zierhn); sentinel-to-atproto. github.com (accessed 2026-12).
5. W3C. *PROV-DM: The PROV Data Model.* W3C Recommendation (provenance interchange).
6. ISO. *ISO 8601-1:2019*, date and time representation; *ISO/IEC 25010:2011*, systems and software quality models; *ISO/IEC/IEEE 42010:2011*, architecture description. (Applied as vocabulary and self-assessment only.)
7. Wilkinson et al. *The FAIR Guiding Principles for scientific data management and stewardship.* Sci Data 3, 160018 (2016).
8. Matadisco community viewers: matadisco-viewer; matadisco-geo-viewer; geo-focused indexer precedents (e.g., Podium). github.com (accessed 2026-12).
9. Project Hierion. *Hierion-Matadisco repository history and operations documentation*, 2026 (verification matrices, publishing log, provenance ledger, experiment records).

## Document control

| Date | Version | Changes |
|---|---|---|
| 2026-12-16 | 1.0 | Initial submission draft |
| 2026-12-16 | 1.1 | Scope note added: publication scope narrowed to concept records only (2026-12-16); dataset lane reported as completed and retired |
