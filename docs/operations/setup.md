# Setup — Matadisco Producer Environment

## Purpose

Instructions for setting up a development environment for the Matadisco producer.

## Prerequisites

- [ ] Python 3.10+
- [ ] Git
- [ ] Access to the `hierion-matadisco` repository
- [ ] ATProto account or self-hosted PDS credentials (only needed for publishing — validation is offline)

## Step 1: Clone the Repository

```bash
git clone https://github.com/Project-Hierion/hierion-matadisco.git
cd hierion-matadisco
```

## Step 2: Create a Virtual Environment

```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows
```

## Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

Dependencies: `requests`, `python-dotenv`, `pydantic` (see `requirements.txt`).
The producer talks raw HTTP to the PDS XRPC endpoints — no ATProto SDK is required.

## Step 4: Configure Environment Variables

```bash
cp .env.example .env
```

Edit `.env`:

```bash
# AT Protocol Authentication
MATADISCO_PDS_URL=https://pds.example.org   # self-hosted PDS, or https://bsky.social
MATADISCO_HANDLE=your-handle.example.org
MATADISCO_APP_PASSWORD=your-app-password    # app password, never your main password

# Rate limit configuration
MATADISCO_MIN_DELAY=1.0
MATADISCO_MAX_DELAY=5.0

# Dry run mode
MATADISCO_DRY_RUN=false

# Logging
MATADISCO_LOG_LEVEL=INFO
```

## Step 5: Verify the Setup (offline — no credentials needed)

```bash
python scripts/matadisco_producer.py --validate --dir docs/records/
```

Expected output includes `✅ Record validates against cx.vmx.matadisco Lexicon` for each record.

## Step 6: Test a Dry Run

```bash
python scripts/matadisco_producer.py --dry-run --file docs/records/test-concept-anatta.json
```

Expected: a JSON preview of the record. Nothing is sent to the network.

## Troubleshooting

| Issue | Solution |
|-------|----------|
| ModuleNotFoundError | `pip install -r requirements.txt` |
| Authentication failed | Verify `MATADISCO_APP_PASSWORD`; use an *app* password, not the main one |
| Rate limit hit | Wait and retry; raise `MATADISCO_MIN_DELAY` or use `--spread` |
| Invalid Lexicon | Check record fields against the Lexicon definitions in `docs/lexicon/` |

## Next Steps

- [Manual Run](manual-run.md) — publishing instructions
- [SOP — Matadisco Publishing](sop-matadisco-publishing.md) — full workflow
- [License Audit SOP](sop-license-audit.md) — what we publish and why

## Version History

*(Rows dated before the earliest recoverable commit on this clone (2026-12-15T03:52Z) predate the repo's recoverable commit history; exact times were not recorded and are not fabricated - Zulu datetime law, 2026-12-16T00:58Z.)*

| Date | Version | Changes |
|------|---------|---------|
| 2026-08-05 | 1.0 | Initial setup documentation |
| 2026-12-15T03:52Z | 1.1 | Corrected lexicon references; dependency list aligned with requirements.txt; Zulu timestamps |
| 2026-12-15T20:34Z | 1.2 | Dropped dolphin record (corporate-giant ban); examples now use the anatta concept record |
