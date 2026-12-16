# Manual Run — Matadisco Producer

## Purpose

How to manually run the producer to validate, preview, and publish records.

## Prerequisites

- [ ] Environment set up (see [Setup](setup.md))
- [ ] Virtual environment activated
- [ ] `.env` configured with valid credentials (publishing only — validation and dry-run of previews need no network)
- [ ] Records prepared and license-audited

## Commands

### Validate Records (offline)

```bash
python scripts/matadisco_producer.py --validate --file docs/records/test-concept-anatta.json
python scripts/matadisco_producer.py --validate --dir docs/records/
```

Example output:

```text
✅ Record validates against cx.vmx.matadisco Lexicon
```

### Dry Run (preview only)

```bash
python scripts/matadisco_producer.py --dry-run --file docs/records/test-concept-anatta.json
```

Example output:

```text
🔍 DRY RUN — Record preview:

{
  "$type": "cx.vmx.matadisco",
  "resource": "ipfs://bafyreicunstgpwqzev3aqplnsgiyftsgr3jqwpgg2wgqrmthytt4fhsb2m",
  ...
}
```

### Publish a Single Record

```bash
python scripts/matadisco_producer.py --publish --file docs/records/test-concept-anatta.json
```

Example output:

```text
📤 Publishing record...
✅ Record published successfully: at://did:plc:.../cx.vmx.matadisco/abc123
```

### Publish Multiple Records

```bash
python scripts/matadisco_producer.py --publish --dir docs/records/
```

### List Records (read-only)

```bash
python scripts/matadisco_producer.py --list
```

Shows every live record in the repo for the Matadisco collection, with rkeys and tags. Always run this before any mutation.

### Edit a Record

```bash
python scripts/matadisco_producer.py --edit --rkey <rkey> --file docs/records/updated.json --reason "explanation"
```

Updates the record via putRecord. Fetches the live record first (dead rkeys abort); validates the new record; appends a provenance-ledger entry. Add `--dry-run` to preview.

### Delete a Record

```bash
python scripts/matadisco_producer.py --delete --rkey <rkey> --reason "explanation"
```

Retracts the record via deleteRecord. Same provenance laws apply: reason required, fetch-before-mutate, ledger entry appended. Add `--dry-run` to preview.

### Publish with Rate Limit Spreading

```bash
python scripts/matadisco_producer.py --publish --dir docs/records/ --spread
```

Delays scale linearly between `MATADISCO_MIN_DELAY` and `MATADISCO_MAX_DELAY`.

## Complete Workflow Example

```bash
# 1. Activate environment
source venv/bin/activate

# 2. Validate
python scripts/matadisco_producer.py --validate --file docs/records/test-concept-anatta.json

# 3. Dry run
python scripts/matadisco_producer.py --dry-run --file docs/records/test-concept-anatta.json

# 4. Publish for real
python scripts/matadisco_producer.py --publish --file docs/records/test-concept-anatta.json
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Authentication failed | Check `MATADISCO_APP_PASSWORD` in `.env` |
| Rate limit exceeded | Use `--spread` or increase delays |
| Invalid Lexicon | Verify record matches the Lexicon schema in `docs/lexicon/` |
| Network error | Check connectivity to `MATADISCO_PDS_URL` |
| Validation failed | Review the error message; fix the record; never publish unvalidated records |

## Environment Variables Reference

| Variable | Description | Default |
|----------|-------------|---------|
| MATADISCO_PDS_URL | PDS endpoint URL | https://bsky.social |
| MATADISCO_HANDLE | ATProto handle | (required for publish) |
| MATADISCO_APP_PASSWORD | App password | (required for publish) |
| MATADISCO_MIN_DELAY | Minimum delay between publishes (s) | 1.0 |
| MATADISCO_MAX_DELAY | Maximum delay between publishes (s) | 5.0 |
| MATADISCO_DRY_RUN | Preview mode without publishing | false |
| MATADISCO_LOG_LEVEL | Logging verbosity | INFO |

## Version History

*(Rows dated before the earliest recoverable commit on this clone (2026-12-15T03:52Z) predate the repo's recoverable commit history; exact times were not recorded and are not fabricated - Zulu datetime law, 2026-12-16T00:58Z.)*

| Date | Version | Changes |
|------|---------|---------|
| 2026-08-05 | 1.0 | Initial manual run documentation |
| 2026-12-15T20:25Z | 1.1 | Corrected lexicon references; restored code fences; multi-record validation example |
| 2026-12-15T20:34Z | 1.2 | Dropped dolphin record (corporate-giant ban); examples now use the anatta concept record |
| 2026-12-15T22:19Z | 1.3 | Documented --list, --edit, --delete with the provenance law (mandatory --reason, fetch-before-mutate, append-only ledger) |
