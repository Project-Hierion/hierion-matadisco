# SOP — Matadisco Publishing Workflow

## Purpose

Standard operating procedure for publishing records from Project Hierion to the Matadisco decentralized data discovery network (AT Protocol).

## Scope

- License auditing of datasets
- Schema validation
- Record preparation
- Publishing via the producer script
- Post-publishing verification

## Prerequisites

- [ ] Dataset or concept has been license-audited (see [License Audit SOP](sop-license-audit.md))
- [ ] Record schema matches the Lexicon definitions in docs/lexicon/
- [ ] All required fields are populated
- [ ] `$type` fields are correctly set (top level: `cx.vmx.matadisco`)
- [ ] Resource URIs use proper format (`https://` or `ipfs://`)
- [ ] Attribution is complete and accurate
- [ ] Environment variables are set (`.env`)

## Workflow

### Step 1: License Audit

1. Verify the dataset has an explicit open license
2. Accept: MIT, Apache 2.0, CC-BY, BSD, GPL
3. Document in `docs/audit/license-audit.md`
4. No license or restrictive license → **skip** (do not publish)

### Step 2: Prepare the Record

1. Create the JSON file in `docs/records/` (test/example) or `data/` (bulk corpora)
2. Core fields (base `cx.vmx.matadisco` Lexicon):
   - `$type`: `cx.vmx.matadisco`
   - `resource`
   - `publishedAt`
   - `tags` (optional)
   - `preview` (optional)
3. Custom top-level key identifying the origin schema:
   - `project-hierion` for LLMDataHub dataset records — nested `$type`: `org.project-hierion.llmdatahub`
   - `cadmies` for CADMIES concept records — nested `$type`: `org.project-hierion.cadmies`
4. Populate the required nested fields per `docs/lexicon/`

### Step 3: Schema Validation (offline)

```bash
python scripts/matadisco_producer.py --validate --file docs/records/test-concept-anatta.json
```

### Step 4: Dry Run

```bash
python scripts/matadisco_producer.py --dry-run --file docs/records/test-concept-anatta.json
```

### Step 5: Publish

```bash
python scripts/matadisco_producer.py --publish --file docs/records/test-concept-anatta.json
```

### Step 6: Verify

1. Confirm the record resolves on the network (PDS firehose / Matadisco indexer)
2. Log the publication in the publishing log below

## Rate Limit Compliance

- Monitor rate limit headers returned by ATProto
- Pause and resume after cooldown when approaching limits
- Use `--spread` for bulk publishing (delays scale linearly, default 1-5 s)

## Publishing Log

| Date (Zulu) | Record | Type | Status | Notes |
|--------------|--------|------|--------|-------|
| 2026-07-31 | dolphin | dataset | Published (RETRACTED 2026-12-15 — corporate-giant ban) | MIT license verified |

## Rollback / Mutation Procedure (Provenance Law)

All mutations go through the producer, which enforces three laws:

1. **Reason required** — every `--edit`/`--delete` needs `--reason`; the producer refuses anonymous mutations.
2. **Fetch-before-mutate** — the producer fetches the live record first; wrong or dead rkeys abort loudly. Always `--list` first to confirm the rkey.
3. **Append-only ledger** — every mutation is appended to `data/provenance/ledger.jsonl` (timestamp, before/after states, reason, result URI) and committed to git.

```bash
# 1. List records to confirm the rkey
python scripts/matadisco_producer.py --list

# 2. Dry-run the mutation first
python scripts/matadisco_producer.py --delete --rkey <rkey> --reason "why" --dry-run
python scripts/matadisco_producer.py --edit --rkey <rkey> --file docs/records/updated.json --reason "why" --dry-run

# 3. Execute (ledger entry written automatically)
python scripts/matadisco_producer.py --delete --rkey <rkey> --reason "why"
python scripts/matadisco_producer.py --edit --rkey <rkey> --file docs/records/updated.json --reason "why"

# 4. Commit the ledger entry
git add data/provenance/ledger.jsonl && git commit -m "provenance: <action> <rkey>"
```

The retracted record is marked in the publishing log with its reason.

## Example Record

```json
{
  "$type": "cx.vmx.matadisco",
  "resource": "https://example.org/datasets/wikitext",
  "publishedAt": "2023-07-01",
  "tags": ["project-hierion", "wikitext", "language-modeling", "text-generation"],
  "preview": {
    "mimeType": "text/html",
    "url": "https://example.org/datasets/wikitext"
  },
  "project-hierion": {
    "$type": "org.project-hierion.llmdatahub",
    "datasetName": "wikitext",
    "organization": "Wikimedia Foundation",
    "authors": ["Wikimedia Foundation"],
    "license": "CC BY-SA 4.0",
    "description": "Language modeling dataset derived from Wikipedia articles, curated for long-context training.",
    "source": "https://example.org/datasets/wikitext",
    "originalRepo": "https://github.com/Zjh-819/LLMDataHub",
    "size": "~100M tokens",
    "language": "en",
    "format": "jsonl",
    "attribution": "Derived from Wikipedia content licensed CC BY-SA 4.0 by the Wikimedia Foundation. Sourced from LLMDataHub.",
    "sourceDate": "2023-07-01 (dataset publication date — closest available published date for this dataset)"
  }
}
```

## Version History

| Date | Version | Changes |
|------|---------|---------|
| 2026-08-05 | 1.0 | Initial SOP definition |
| 2026-08-05 | 1.1 | Added $type field requirements and corrected example |
| 2026-12-15 | 1.2 | Lexicon IDs normalized to org.project-hierion.*; nested $type clarified; Zulu timestamps in log |
| 2026-12-15 | 1.3 | Dropped dolphin record and example (corporate-giant ban); example record replaced with a neutral open-hosted dataset; publishing log marks dolphin retracted |
| 2026-12-15 | 1.4 | Rollback procedure replaced with the provenance-law mutation flow (--list, --edit, --delete with mandatory --reason and ledger) |
