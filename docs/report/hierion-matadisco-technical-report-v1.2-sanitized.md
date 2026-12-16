# Hierion-Matadisco System — Technical Report

**Document ID:** HM-TR-001
**Version:** 1.2 (security-sanitized; scope-restated)
**Date of issue:** 2026-12-16
**Status:** Issued
**Audience:** VMX / Matadisco engineering (IPFS Foundation) and technical collaborators
**Prepared by:** Project Hierion
**Repository:** https://github.com/Project-Hierion/hierion-matadisco
**License of this document:** MIT

## Standards alignment
This report is prepared as self-assessment against internationally recognized documentation and engineering practice — ISO/IEC 42010-style architecture description (viewpoints, stakeholders, decisions), ISO 8601 temporal representation (all timestamps Zulu/UTC), ISO/IEC 25010 quality characteristics, and FAIR data principles (findable, accessible, interoperable, reusable) for the published corpus. Self-assessment only: no certification or membership is claimed.

---

## 1. Executive summary

Hierion-Matadisco is a complete, production-operating Matadisco **producer and hosting stack**: a self-hosted AT Protocol Personal Data Server (PDS), a publishing pipeline (the *producer*) with schema-driven validation and an append-only provenance ledger, and an independent discovery portal (indexer → SQLite → REST API → web frontend). All services run on a single Linux host, are managed by the system process supervisor, fronted by TLS-terminating reverse proxies, and hardened against account abuse and resource exhaustion.

Current live state (verified 2026-12-16):

| Item | State |
|---|---|
| PDS | Active — official @atproto/pds reference implementation, https://pds.project-hierion.org, DID did:plc:hi2bqjcjennyfl2hlfrsbcqs |
| Portal | Active — https://pdsportal.project-hierion.org, version 2.0.0-cleanroom |
| Published records | 2 (CADMIES concept records), publicly retrievable |
| Network discovery | PLC-directory registered; official ATProto relay crawler confirmed reading the sync stream |
| Test suite | 22/22 pass, enforced by GitHub Actions CI on every push and PR |

The report documents the architecture, security posture, data model, operating procedures, quality record, and known limitations of the system, so that the Matadisco team can evaluate the design, reuse components, and integrate with the approach.

---

## 2. Purpose and scope

**In scope:** the Hierion-Matadisco system as deployed — PDS, producer pipeline, custom Lexicons, provenance ledger, portal, reverse-proxy/security layer, and the published corpus.

**Scope decision (2026-12-16):** going forward, Hierion-Matadisco publishes **CADMIES concept records only**. The LLMDataHub dataset lane was implemented, exercised in production (publication, retraction, and index lifecycle all verified end-to-end), and worked as designed; having served its purpose as a proof of the full record lifecycle, it is retired from publication scope. The `org.project-hierion.llmdatahub` Lexicon and its documentation remain in the repository as historical record and as a reusable pattern; no dataset records will be published henceforth. Earlier sections of this report describe the dataset lane as built and tested because that is the factual record; this decision is forward-looking scoping, not a retraction of that history.

**Out of scope:** the broader Project Hierion knowledge-graph internals (CADMIES corpus generation), and non-Matadisco Project Hierion infrastructure.

---

## 3. System overview

Matadisco is a decentralized data discovery network built on AT Protocol by the IPFS Foundation: lightweight records, published to a PDS in the `cx.vmx.matadisco` collection, each pointing at a data resource and enriched by producer-defined custom payloads. Hierion-Matadisco contributes two content types:

1. **CADMIES concept records** — knowledge-graph concepts (`org.project-hierion.cadmies`), pointing at public concept cards and IPFS-resolvable content.
2. **LLMDataHub dataset records** — license-audited dataset metadata (`org.project-hierion.llmdatahub`).

### 3.1 Architecture

```
                         Internet
                            │
              ┌─────────────┴──────────────┐
              │  Reverse proxy (TLS)       │
              │  pds.project-hierion.org    │── createAccount: 403 (closed)
              │  pdsportal.project-hierion.org │── rate limits + conn caps
              └──────┬──────────────┬───────┘
                     │ loopback     │ loopback
              ┌──────┴──────┐ ┌─────┴────────────┐
              │ PDS         │ │ Portal API      │
              │ @atproto/pds│ │ Flask           │
              │ SQLite (WAL)│ │ static frontend │
              └──────┬──────┘ └─────┬────────────┘
                     │              │ indexes via listRecords
                     │        ┌─────┴───────────┐
                     │        │ SQLite portal DB│
                     │        └─────────────────┘
              ┌──────┴───────────────────────┐
              │ Producer (matadisco_producer) │
              │ validate → dry-run → publish  │
              │ --edit/--delete + ledger      │
              └──────────────────────────────┘
```

### 3.2 Components

| Component | Technology | Function |
|---|---|---|
| PDS | Node.js (LTS), official @atproto/pds reference implementation | AT Protocol data server; record storage, XRPC endpoints, sync stream |
| PDS launcher | Small launch wrapper | Injects deployment configuration into the official PDS.create()/envToCfg() configuration path |
| Reverse proxy | nginx + Let's Encrypt (certonly) | TLS termination, routing, abuse prevention |
| Producer | Python ≥3.10; requests, python-dotenv, pydantic | Record validation, publication, mutation, provenance ledger |
| Lexicon validator | scripts/lexicon_validator.py (public repo) | Schema-driven validation loaded from Lexicon JSON definitions at runtime |
| Portal indexer | Python stdlib (urllib, sqlite3) | Paginated listRecords crawl → SQLite upsert cache with tombstoning |
| Portal API | Flask | /search, /record/<rkey>, /stats, /meta; CORS-restricted |
| Portal frontend | Dependency-free HTML/CSS/JS | Search UI over the API; XSS-safe rendering |
| CI | GitHub Actions (Python 3.12) | Full validation of shipped records + 22-test suite on every push/PR |
| Data stores | SQLite (WAL mode), file-backed, loopback connections only | PDS store and portal store |

---

## 4. AT Protocol PDS layer

### 4.1 Implementation choice

The official `@atproto/pds` reference implementation was selected over a minimal custom server for three engineering reasons:

1. **Genuine federation semantics** — DID documents, TID record keys, signatures, and lexicon validation must be credible to relays and to scrutinizing third-party consumers;
2. **Reference parity** — identical semantics to the implementation the Matadisco network tooling expects upstream;
3. **Security maintenance** — the maintained reference server inherits upstream hardening.

### 4.2 Configuration

All PDS configuration is externalized in an access-restricted environment file consumed by the official configuration path (`PDS.create(envToCfg(readEnv()), envToSecrets(readEnv()))`). Configuration covers hostname/service DID, loopback-only port binding, data directory, blob limits, admin and token-signing secrets, PLC rotation key, invite-required mode, rate-limit enablement, and blobstore location. Secrets are never printed, logged, or committed. Producer and portal credentials (handle, app password, DID, portal PDS URL, indexed DID) live in the same environment file. A public, secret-free template (`.env.example`) ships with the repository.

### 4.3 Exposed XRPC surface (through the reverse proxy)

| Endpoint | Availability | Notes |
|---|---|---|
| com.atproto.server.describeServer | Public (200) | Reports the service DID |
| com.atproto.server.createSession | Public | Existing-account login; unchanged by hardening |
| com.atproto.server.createAccount | **403 at proxy** | Closed permanently: no public account creation, ever |
| com.atproto.repo.getRecord / listRecords | Public | Read path for the corpus and for the portal indexer |
| com.atproto.repo.createRecord / putRecord / deleteRecord | Authenticated | Used by the producer |
| com.atproto.sync.subscribeRepos | Public, rate-limited | Event stream consumed by relay crawlers; connection-capped |
| /xrpc/_health | Public (200) | Health probe |

### 4.4 Accounts and identity

The PDS hosts the project identity **did:plc:hi2bqjcjennyfl2hlfrsbcqs** under the project's PDS hostname. The DID is registered in the PLC directory with the correct service endpoint, which is the passive discovery path for relay crawlers. Account creation from the internet is permanently closed at the proxy layer (Section 6).

---

## 5. Network discovery and federation status

**Discovery (confirmed):** the official ATProto relay crawler (indigo-relay) began reading `subscribeRepos` from the PDS approximately seven hours after go-live (observed 2026-12-15T02:39:55Z in access logs), having found the PDS via the PLC directory, unprompted. A second stream consumer followed shortly after.

**Firehose ingestion (verified negative, recorded honestly):** as of 2026-12-16T02:16Z, the main relay does **not** ingest the account's records into the network view: resolveDid and getRecord on bsky.network return not-found, and a Jetstream subscription filtered to `cx.vmx.matadisco` produced no events. This is consistent with the relay-side ingestion limits for self-hosted PDSes noted by the Matadisco lead (vmx, 2026-07-31). Practical consequence: records are fully retrievable from the PDS and from the portal (primary intended paths), but do not currently surface in firehose-consuming viewers (e.g. matadisco-viewer). This is an adoption consideration for the network: operators of self-hosted PDSes may need relay-side accommodation, or must publish through main-network accounts. A second real-world signal: routine internet scanning of the public hostnames (probes for .svn/.hg/WordPress paths) began within a day of go-live — mitigated by the hardened proxy posture.

---

## 6. Security posture

Security controls were designed in at each layer and verified against live traffic before being relied upon:

1. **Account creation closed (proxy-layer 403)** — a dedicated deny rule blocks `POST /xrpc/com.atproto.server.createAccount`. Strangers cannot obtain handles under the project domain or publish from the project infrastructure. Verified live; reversible only deliberately.
2. **Rate limiting** — separate request-rate zones for general XRPC and for the sync-stream endpoint, sized for legitimate use; extended read timeouts and disabled buffering accommodate legitimate long-lived crawler streams.
3. **Connection caps** — per-IP concurrent-connection cap on the sync-stream endpoint (zone defined at proxy-global context).
4. **No entryway delegation** — PDS_ENTRYWAY_URL is never configured: entryway mode delegates account operations and auth verification to a third party, which is rejected as an unacceptable control transfer. This is standing law for the deployment.
5. **Secrets hygiene** — all credentials access-restricted, deployment-local, never printed, never committed; machine auth to GitHub is repo-scoped SSH deploy keys only (no personal access tokens), host-key pinned to the published GitHub ED25519 fingerprint.
6. **Service hardening** — both services run with no-new-privileges, private temp filesystems, restricted write paths (each component writes only to its own directories), and automatic restart on failure.
7. **Isolation** — each proxy vhost has exactly one server name, its own certificate, no docroot, reverse-proxy only; the PDS vhost serves no static files whatsoever (nothing for a scanner to find). Database connections are loopback-only.
8. **Proxy validation discipline** — configuration syntax-tested before every enable/reload; post-change verification always samples the other live vhosts for regressions.
9. **Public data only** — the PDS holds intentionally public records; no private data exists in the store.

---

## 7. Producer pipeline

### 7.1 Command interface

`scripts/matadisco_producer.py` (public repo, 587 lines) implements the full record lifecycle:

| Operation | Flags | Behavior |
|---|---|---|
| Validate | `--validate --file/--dir` | Lexicon-driven validation, offline, no credentials needed |
| Preview | `--dry-run` | Full prepare + validation without network send |
| Publish | `--publish [--spread]` | createRecord per record; `--spread` distributes requests over randomized delays (configurable bounds) to respect ATProto rate limits, acting on reported limit headers |
| List | `--list` | Read-only paginated listRecords of the Matadisco collection |
| Edit | `--edit --rkey --file --reason` | putRecord update; validates before send |
| Delete | `--delete --rkey --reason` | deleteRecord; irreversible; reason mandatory |

### 7.2 Lexicon-driven validation

Validation is **schema-driven**: the producer loads the Lexicon JSON definitions (`docs/lexicon/*.json`, public repo) at runtime via `lexicon_validator.py` (113 lines) and derives required-field checks, type checks (string/int/bool/array, recursive item checks), min/max constraints, and URI-shape warnings from them. Custom sections (`cadmies`, `project-hierion`) are routed to their section validator by presence; bare Matadisco records validate against the base lexicon. This eliminates doc/schema/code drift — the schemas cannot fall out of sync with the validator because they are the same files.

A material defect was caught during that build by negative testing: the first dispatch implementation keyed on the top-level  (always `cx.vmx.matadisco`), so custom sections were silently never validated. Presence-based dispatch (current design) fixed it, and a regression guard test locks the fix in. Recorded principle: *positive tests prove nothing about validators; a validator is only as good as its negative cases.*

### 7.3 Mutation laws and the provenance ledger

Mutation capability is governed by three structural laws — enforced in code, not in discipline:

1. **Provenance law** — `--reason` is mandatory for every edit and delete, enforced at both the CLI gate and the ledger writer. No reason, no mutation.
2. **Fetch-before-mutate law** — every edit/delete must first fetch the live record via getRecord, so the ledger records the true before-state and dead or wrong record keys abort loudly instead of succeeding vacuously.
3. **Append-only ledger** — every mutation appends a JSON Lines entry to `data/provenance/ledger.jsonl`, committed to the public repository: Zulu timestamp, action, collection, repo DID, rkey, before-state, after-state, reason, and resulting AT-URI. History is never rewritten; corrections are new entries.

The ledger is therefore both an operational audit trail and a public scientific record — and a demonstration of the record-update/mutation use case that the Matadisco network has identified as a design driver (upstream issue #11).

### 7.4 Publication workflow (normative)

```
License audit → prepare record → --validate → --dry-run → --publish → verify via public getRecord → commit ledger (if mutated)
```

Documented in `docs/operations/sop-matadisco-publishing.md` with the mutation procedure (list → dry-run → execute with reason → commit ledger). The SOP, manual, and schema docs are maintained under version-history discipline: every document carries a Version History table; experiment and audit records are append-only historical record and are never rewritten.

### 7.5 Quality gates

- Offline pytest suite: **22/22 pass** (producer behavior, lexicon loading, validation positive+negative cases, mutation gates, dispatch regression guard, rate-limit spread).
- CI (GitHub Actions, Python 3.12): install → full-record smoke validation of all shipped records → complete test suite, on every push and PR to main.

---

## 8. Data model

### 8.1 Base record (`cx.vmx.matadisco`, upstream)

Top-level properties are kept sparse per upstream best practices: only ``, `resource`, `publishedAt`, `tags`, and a tag-matched custom payload key. Resources use `ipfs://<CID>` URI form. No top-level properties exist besides the tag-matched keys.

### 8.2 `org.project-hierion.cadmies` (concept records)

| Field | Type | Required | Description |
|---|---|---|---|
| conceptName | string | yes | Display name of the concept |
| conceptId | string | yes | Permanent CID or custom ID |
| definition | string | yes | Concise definition |
| coreInsight | string | no | Fundamental insight / key takeaway |
| domains | string[] | yes | Canonical domains (max 15) |
| source | uri | yes | Concept location (gateway page or raw card) |
| attribution | string | yes | Credit statement |
| sourceDate | string | yes | Preparation date, disclaimed if approximate |

### 8.3 `org.project-hierion.llmdatahub` (dataset records)

| Field | Type | Required | Description |
|---|---|---|---|
| datasetName | string | yes | Short dataset name |
| organization | string | yes | Publishing organization |
| authors | string[] | yes | Individual authors/creators |
| license | string | yes | Open license identifier (MIT, Apache-2.0, CC-BY, BSD, GPL) |
| description | string | yes | Purpose and description |
| source | uri | yes | Direct dataset link (same as resource) |
| originalRepo | uri | yes | Link to original LLMDataHub repository entry |
| size / language / format | string | no | Size estimate, primary language, data format |
| attribution | string | yes | Full attribution with credit to original creators |
| sourceDate | string | yes | Sourcing date, disclaimed if approximate |

### 8.4 Published corpus (live, verified 2026-12-16)

| Record | AT-URI | Status |
|---|---|---|
| Anatta Not Self (CADMIES concept) | at://did:plc:hi2bqjcjennyfl2hlfrsbcqs/cx.vmx.matadisco/3n4ofyumsc22w | Live |
| Interconnectedness (CADMIES concept) | at://did:plc:hi2bqjcjennyfl2hlfrsbcqs/cx.vmx.matadisco/3n4ogs573tc2w | Live |

Historical items are preserved in the publishing log and provenance ledger with full provenance (see §10.3). A synthetic lifecycle-test record was used for build verification and is retained in the repo's test-records as a methodology artifact only.

### 8.5 License-audit policy

Only datasets with explicit open licenses are published (MIT, Apache 2.0, CC-BY, BSD, GPL); anything ambiguous or restrictive is skipped, and full attribution is mandatory. As a matter of standing policy, the project does not publish records whose resource hosting or lineage depends on large commercial platforms (decision recorded 2026-12-15); an early example record failing that test was retracted from the network with a ledger entry and marked RETRACTED in the audit tables — the audit result preserved, publication status corrected. The verification-source list excludes those platforms accordingly.

---

## 9. Portal subsystem

The CADMIES-Matadisco Portal (the historical name is retained for the portal component) is an independent discovery layer: it consumes the PDS via public read APIs only and requires no special trust.

### 9.1 Indexer

- Paginated `com.atproto.repo.listRecords` crawl (100 records/page) filtered to the indexed DID and collection;
- Upserts by AT-URI into a versioned SQLite schema (schema-metadata table, WAL mode); no SQL string interpolation — parameterized statements only;
- Idempotent: re-runs produce zero duplicates; vanished records are tombstoned (soft delete, preserved for provenance) rather than dropped;
- Per-record error isolation: a malformed record logs and increments an error counter without aborting the run; exit code reflects errors.

### 9.2 Store schema (SQLite, v1)

Table `records`: at_uri (PK), rkey, record_type ('cadmies' | 'llmdatahub' | 'other'), name, definition, domains (JSON), authors (JSON), license, resource_uri, published_at, attribution, raw_json (complete original record), source_pds, indexed_at, tombstone. Indices on (record_type, tombstone) and rkey. The raw_json column guarantees the portal never loses fidelity to the network record.

### 9.3 API (Flask, loopback behind the proxy)

| Route | Method | Behavior |
|---|---|---|
| / | GET | Static portal page (dependency-free frontend) |
| /meta | GET | Service metadata (service, version 2.0.0-cleanroom, endpoint list) |
| /search?q= | GET | Full-text across concept name + definition, concept records only, ORDER BY name LIMIT 50; query length cap 200; LIKE-wildcards user-escaped via explicit positional ESCAPE parameter |
| /record/&lt;rkey&gt; | GET | Complete record by key; strict rkey validation (length ≤64, alphanumeric); 404 unknown; 410 tombstoned |
| /stats | GET | Live-count health probe: total + by-type breakdown of non-tombstoned records |

Error handling: JSON-only error envelopes, correct status codes (400/404/410/503), database faults logged and mapped to 503. CORS is restricted to the project origin; X-Content-Type-Options: nosniff on all responses. Concept search intentionally excludes dataset records from concept results (matching the portal's original specification: `?q=dolphin` returns count 0 while the record remains retrievable via /record). Datasets are a recognized type (`llmdatahub`) reserved for a dedicated interface.

### 9.4 Frontend

Single-page vanilla HTML/CSS/JS — no frameworks, no CDN, no build chain — served as static files by the portal API. All dynamic content is escaped on render (XSS-safe); search box, concept cards (name, domains, definition, publication date, attribution), and a stats footer link the PDS and project site.

### 9.5 Verification record (portal)

Unit tests via Flask test_client (offline, deterministic) plus live integration against the PDS: indexer correctness (3 records, correct type tagging, pagination), /stats integrity, search behavior parity with the historical specification, idempotency (0 new rows on re-run), and hostile-input robustness (SQL-injection probe escaped to a clean empty result, path traversal 404, missing-q 400, oversized query rejected). Defects found and fixed during the build are recorded in §10.3.

---

## 10. Quality record

### 10.1 Verification methodology

Every build phase followed the same discipline: a written hypothesis before execution, a reproducible method with exact environment and commands, a verification matrix with expected results filled in from live evidence (not assumptions), honest recording of failures and near-misses, and dated, atomic documentation. Verification matrices are retained in the project's experiment records; all phases closed with every matrix row passing.

### 10.2 Phase summary (all verification matrices complete)

| Phase | Deliverable | Key verified results |
|---|---|---|
| 1 | PDS under the system process manager, loopback | XRPC surface live; account provisioned; credentials access-restricted |
| 2 | PDS public: proxy vhost + own LE cert | Public health 200; config syntax-tested at both stages; other vhosts regression-checked |
| 3 | Maiden (re)publication of the concept corpus | 3/3 validate, publish, public getRecord roundtrip; original publishedAt preserved |
| 4 | Portal: indexer → SQLite → API → frontend; system-managed | Unit + live tests; idempotency; injection robustness; CORS; restart persistence |
| 5 | Portal public: own vhost + cert | Public /, /search, /stats 200; regression sample green |
| 6 | Relay/security hardening + federation recon | createAccount 403; rate/conn limits live; relay crawler confirmed reading the stream; firehose non-ingestion verified and recorded |

### 10.3 Defect record (found, root-caused, fixed — retained honestly)

1. **Validator dispatch blind spot** — custom sections bypassed lexicon validation when dispatch keyed on top-level ; fixed with presence-based dispatch + regression test. Caught only by negative testing.
2. **Escape-clause quoting** — a LIKE ESCAPE literal was mangled through construction layers; fixed with an explicit positional ?-bound escape parameter (all queries now fully positional).
3. **Process race** — a superseded manually-started process held the portal's service port and masked new code; fixed with exact-PID kill; permanent fix: the process manager owns all long-running processes.
4. **Tooling self-match hazard** — pattern-based process matching (pgrep -f) matched the operator's own session; mitigated by exact PIDs/full paths. Recorded as an operational lesson.
5. **Record classification defect (corrected at every layer)** — one source record carried a pre-migration , causing silent misclassification in the index; corrected at source, deleted and republished on the PDS (old AT-URI tombstoned, tracked), and indexed clean.
6. **Cross-signing near-miss** — an early deletion used a record key from a superseded identity and succeeded vacuously; led directly to the fetch-before-mutate law, making that class of error structurally impossible.

### 10.4 Documentation integrity passes

- **Timestamp integrity:** version-history and audit rows reconstructed from git commit times (Zulu); eras with unrecoverable precise times are honestly marked as date-only rather than fabricated.
- **Doc truth pass:** documentation reconciled against live network state (retired record correctly marked RETRACTED in audit tables while preserving the historical audit result; verification-source list corrected).
- **Publishing log integrity:** the publication log of record reconciled against live listRecords so every published, corrected, or retracted record in project history has a complete, evidence-backed row.
- **Uniformity pass:** consistent lexicon identifiers, restored code fences/tables, per-document Version History tables, a docs index; content preserved verbatim in historical (append-only) records.

---

## 11. Operations

### 11.1 Service management

Both services run as enabled, hardened units under the system process manager (restart on failure; hardening directives per §6). The portal unit is ordered after the PDS unit. Deployment convention: services listen on loopback only; the reverse proxy is the only public door.

### 11.2 Routine procedures

- **Health check:** `GET /xrpc/_health` (PDS) and `GET /stats` (portal serves as liveness + data sanity in one probe).
- **Re-index:** run the indexer (it is idempotent); compare /stats against listRecords on the PDS.
- **Publish:** §7.4 workflow.
- **Mutation:** list → fetch-verified edit/delete with mandatory reason → ledger commit.
- **Backup:** SQLite stores are file-backed; PDS data directory and portal DB are captured by the host's scheduled SQLite-safe backups.
- **Change management:** any proxy change is syntax-gated with cross-vhost regression sampling; all component files are built whole and verified (checksum) before installation — no mid-flight edits.

### 11.3 Environment configuration

Configuration is externalized in a single access-restricted environment file; a secret-free template ships with the repository () enumerating the configuration keys for PDS, producer, and portal. Values are secrets and are never published.

---

## 12. Known limitations and roadmap

| # | Item | Status / implication |
|---|---|---|
| 1 | Relay-side firehose ingestion of self-hosted PDS records not occurring (verified 2026-12-16T02:16Z) | Records fully retrievable from PDS and portal; invisible to firehose-consuming viewers. Candidate remedies (network-level): relay accommodation for self-hosted PDSes, or publication through main-network accounts. Raised upstream as a real-world adoption consideration. |
| 2 | Bulk corpus publication (636 CADMIES concepts) | Pipeline, validation, rate-limit spreading, and ledger are ready; record-key-as-ID convention documented for idempotent bulk operation. Future work. |
| 3 | ~~Dataset records: dedicated portal interface~~ | Superseded by the 2026-12-16 scope decision: no dataset records will be published; the `llmdatahub` type remains recognized by the indexer for historical records only. |
| 4 | Portal deployment source not yet published to GitHub | Portal runs from its deployment directory; publishing its source (with repo-scoped deploy key) is a planned housekeeping item. |
| 5 | Test-suite execution requires PYTHONPATH pointing at the deployment's local Python packages (the deployment environment ships no pytest) | Documented quirk; harmless; noted so operators do not re-diagnose. |

---

## 13. Traceability and references

Upstream and design references informing this system: the Matadisco network and base lexicon (github.com/ipfs-fdn/matadisco, lexicon cx.vmx.matadisco); reference producers (gdi-de-csw-to-atproto, sentinel-to-atproto); matadisco-viewer / geo-viewer; AT Protocol documentation (docs.bsky.app) for rate-limit semantics; upstream guidance received 2026-07-31–2026-08-31 (issues #17/#19) on reverse-domain  naming, tag-matched top-level keys, sparse top-level properties, record-key-as-ID, and portal patterns; upstream best-practices write-up (PR #22) and the backfilling guidance on the Matadisco lead's blog. Project records: repo docs/ (operations SOPs, schemas, audits, experiment logs, publishing log, provenance ledger data/provenance/ledger.jsonl). Correspondence originals reside in the project inbox and GitHub issue threads.

---

## Version History

| Date | Version | Changes |
|------|---------|---------|
| 2026-12-16 | 1.0 | Initial issue — full-system technical report for VMX/Matadisco handover |
| 2026-12-16 | 1.1 | Security sanitization: removed deployment paths, hostnames of internal services, version pins, ports, rate-limit thresholds, and credential-surface details; content and structure otherwise unchanged |
| 2026-12-16 | 1.2 | Scope restatement per project decision: Hierion-Matadisco publishes CADMIES concept records only; dataset lane retired from publication scope (historical record unchanged) |
