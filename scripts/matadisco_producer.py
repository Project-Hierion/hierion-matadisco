#!/usr/bin/env python3
"""
Matadisco Producer — Publish records to the Matadisco decentralized data discovery network.

Usage:
    python scripts/matadisco_producer.py --validate --file docs/records/record.json
    python scripts/matadisco_producer.py --dry-run --file docs/records/record.json
    python scripts/matadisco_producer.py --publish --file docs/records/record.json
    python scripts/matadisco_producer.py --publish --dir docs/records/
    python scripts/matadisco_producer.py --publish --dir docs/records/ --spread
"""

import os
import sys
import json
import time
import argparse
from lexicon_validator import load_lexicons, validate_against_lexicon
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any

import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Provenance ledger (append-only, committed to git)
LEDGER_PATH = os.getenv("MATADISCO_LEDGER_PATH", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "provenance", "ledger.jsonl"))


def get_existing_record(producer, rkey):
    """Fetch the live record for a repo+rkey. Returns the record dict or None.

    FETCH-BEFORE-MUTATE LAW: every edit/delete MUST call this first so the
    ledger records the true before-state and dead rkeys fail loudly instead
    of silently no-opping (lesson of 2026-12-15)."""
    response = requests.get(
        f"{producer.pds_url}/xrpc/com.atproto.repo.getRecord",
        params={"collection": COLLECTION, "repo": producer.did, "rkey": rkey},
        headers={"Authorization": f"Bearer {producer.access_token}"} if producer.access_token else {}
    )
    if response.status_code == 200:
        return response.json()
    logger.info(f"No existing record at cx.vmx.matadisco/{rkey} (HTTP {response.status_code})")
    return None


def append_ledger(action, rkey, reason, before=None, after=None, result_uri=None):
    """Append one mutation entry to the provenance ledger. Fails hard on missing reason."""
    if not reason or not str(reason).strip():
        logger.error("Provenance law: --reason is REQUIRED for every mutation. Refusing.")
        return False
    entry = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "actor": "hierion-matadisco producer",
        "action": action,
        "collection": COLLECTION,
        "repo_did": os.getenv("MATADISCO_HANDLE", ""),
        "rkey": rkey,
        "reason": str(reason).strip(),
        "before": before,
        "after": after,
        "result_uri": result_uri,
    }
    os.makedirs(os.path.dirname(LEDGER_PATH), exist_ok=True)
    with open(LEDGER_PATH, "a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    logger.info(f"Ledger entry appended: {action} cx.vmx.matadisco/{rkey}")
    return True

# Configuration
PDS_URL = os.getenv("MATADISCO_PDS_URL", "https://bsky.social")
HANDLE = os.getenv("MATADISCO_HANDLE")
APP_PASSWORD = os.getenv("MATADISCO_APP_PASSWORD")
DRY_RUN = os.getenv("MATADISCO_DRY_RUN", "false").lower() == "true"
MIN_DELAY = float(os.getenv("MATADISCO_MIN_DELAY", "1.0"))
MAX_DELAY = float(os.getenv("MATADISCO_MAX_DELAY", "5.0"))
LOG_LEVEL = os.getenv("MATADISCO_LOG_LEVEL", "INFO")

# Setup logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper()),
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Constants
COLLECTION = "cx.vmx.matadisco"
LEXICON_LLMDATAHUB = "org.project-hierion.llmdatahub"
LEXICON_CADMIES = "org.project-hierion.cadmies"
LEXICON_MATADISCO = "cx.vmx.matadisco"
# Lexicon definitions directory (machine validation, vmx #19 feedback)
LEXICON_DIR = Path(__file__).resolve().parents[1] / "docs" / "lexicon"


class MatadiscoProducer:
    """Producer for publishing records to Matadisco."""

    def __init__(self, pds_url: str, handle: str, app_password: str, dry_run: bool = False):
        self.pds_url = pds_url.rstrip("/")
        self.handle = handle
        self.app_password = app_password
        self.dry_run = dry_run
        self.did = None
        self.access_token = None
        self.refresh_token = None

    def authenticate(self) -> bool:
        """Authenticate with the PDS and obtain access tokens."""
        if self.dry_run:
            logger.info("🔍 DRY RUN: Skipping authentication")
            return True

        logger.info(f"🔐 Authenticating with {self.pds_url} as {self.handle}")

        try:
            response = requests.post(
                f"{self.pds_url}/xrpc/com.atproto.server.createSession",
                json={"identifier": self.handle, "password": self.app_password},
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()

            data = response.json()
            self.did = data.get("did")
            self.access_token = data.get("accessJwt")
            self.refresh_token = data.get("refreshJwt")

            logger.info(f"✅ Authenticated successfully (DID: {self.did})")
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Authentication failed: {e}")
            if hasattr(e, "response") and e.response:
                logger.error(f"Response: {e.response.text}")
            return False

    def validate_record(self, record: Dict[str, Any]) -> bool:
        """Validate a record against its Lexicon."""
        record_type = record.get("$type")

        if not record_type:
            logger.error("❌ Record missing '$type' field")
            return False

        # Dispatch: top-level type is always the base Matadisco lexicon; custom
        # sections (cadmies / project-hierion) detected by presence and validated
        # lexicon-driven against their own Lexicon definitions.
        if record_type == LEXICON_MATADISCO:
            if "cadmies" in record and isinstance(record["cadmies"], dict):
                return self._validate_cadmies(record)
            if "project-hierion" in record and isinstance(record["project-hierion"], dict):
                return self._validate_llmdatahub(record)
            return self._validate_matadisco(record)
        elif record_type == LEXICON_LLMDATAHUB:
            return self._validate_llmdatahub(record)
        elif record_type == LEXICON_CADMIES:
            return self._validate_cadmies(record)
        else:
            logger.error(f"❌ Unknown Lexicon: {record_type}")
            return False

    def _validate_matadisco(self, record: Dict[str, Any]) -> bool:
        """Validate basic Matadisco record."""
        required = ["resource", "publishedAt"]
        for field in required:
            if field not in record:
                logger.error(f"❌ Missing required field: {field}")
                return False
        logger.info("✅ Record validates against cx.vmx.matadisco Lexicon")
        return True

    def _get_lexicons(self):
        """Load lexicon definitions once, lazily."""
        if not hasattr(self, "_lexicons") or not self._lexicons:
            self._lexicons = load_lexicons(LEXICON_DIR)
        return self._lexicons

    def _validate_section(self, section, lexicon_id, record_label):
        """Validate a custom record section against its Lexicon definition."""
        lexicons = self._get_lexicons()
        if lexicon_id not in lexicons:
            logger.error("Unknown or unloaded Lexicon: %s", lexicon_id)
            return False
        section_type = section.get("$type", lexicon_id)
        lex = lexicons.get(section_type, lexicons[lexicon_id])
        if not section.get("$type"):
            logger.warning("Section %s missing explicit $type; validating against %s",
                           record_label, lex.id)
        valid = validate_against_lexicon(section, lex, record_label)
        if valid:
            logger.info("✅ %s section validates against %s Lexicon", record_label, lex.id)
        return valid


    def _validate_llmdatahub(self, record: Dict[str, Any]) -> bool:
        """Validate LLMDataHub record (lexicon-driven)."""
        required = ["resource", "publishedAt", "project-hierion"]
        for field in required:
            if field not in record:
                logger.error(f"❌ Missing required field: {field}")
                return False
        ph = record["project-hierion"]
        if not isinstance(ph, dict):
            logger.error("❌ 'project-hierion' must be an object")
            return False
        tags = record.get("tags", [])
        for tag in tags:
            if tag.endswith("-license"):
                logger.warning(f"⚠️ Redundant license tag found: {tag} (license is in project-hierion.license)")
        ok = self._validate_section(ph, LEXICON_LLMDATAHUB, "project-hierion")
        if ok:
            logger.info("✅ Record validates against org.project-hierion.llmdatahub Lexicon")
        return ok

    def _validate_cadmies(self, record: Dict[str, Any]) -> bool:
        """Validate CADMIES record (lexicon-driven)."""
        required = ["resource", "publishedAt", "cadmies"]
        for field in required:
            if field not in record:
                logger.error(f"❌ Missing required field: {field}")
                return False
        c = record["cadmies"]
        if not isinstance(c, dict):
            logger.error("❌ 'cadmies' must be an object")
            return False
        resource = record.get("resource", "")
        if not resource.startswith("ipfs://"):
            logger.warning(f"⚠️ Resource does not use ipfs:// URI: {resource}")
        ok = self._validate_section(c, LEXICON_CADMIES, "cadmies")
        if ok:
            logger.info("✅ Record validates against org.project-hierion.cadmies Lexicon")
        return ok

    def publish_record(self, record: Dict[str, Any]) -> bool:
        """Publish a single record to Matadisco."""
        if self.dry_run:
            logger.info("🔍 DRY RUN — Record preview:")
            print(json.dumps(record, indent=2))
            return True

        if not self.access_token:
            logger.error("❌ Not authenticated. Call authenticate() first.")
            return False

        # Validate before publishing
        if not self.validate_record(record):
            return False

        try:
            logger.info(f"📤 Publishing record...")

            response = requests.post(
                f"{self.pds_url}/xrpc/com.atproto.repo.createRecord",
                json={
                    "collection": COLLECTION,
                    "repo": self.did,
                    "record": record
                },
                headers={
                    "Authorization": f"Bearer {self.access_token}",
                    "Content-Type": "application/json"
                }
            )

            # Check rate limit headers
            remaining = response.headers.get("ratelimit-remaining")
            reset = response.headers.get("ratelimit-reset")
            if remaining:
                logger.info(f"📊 Rate limit remaining: {remaining} (reset: {reset})")

            if response.status_code == 429:
                # Rate limit hit
                reset_time = int(reset) if reset else time.time() + 60
                wait_seconds = max(reset_time - time.time(), 1)
                logger.warning(f"⏳ Rate limit hit. Waiting {wait_seconds:.1f}s...")
                time.sleep(wait_seconds)
                # Retry once
                return self.publish_record(record)

            if response.status_code != 200:
                logger.error(f"❌ Server response: {response.text}")
                response.raise_for_status()

            data = response.json()
            uri = data.get("uri")
            logger.info(f"✅ Record published successfully: {uri}")
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Failed to publish: {e}")
            if hasattr(e, "response") and e.response:
                logger.error(f"Response: {e.response.text}")
            return False

    def edit_record(self, rkey: str, record: Dict[str, Any]) -> bool:
        """Update an existing record in place via putRecord."""
        if self.dry_run:
            logger.info(f"DRY RUN: Would update cx.vmx.matadisco/{rkey}")
            print(json.dumps(record, indent=2))
            return True

        if not self.access_token:
            logger.error("Not authenticated. Call authenticate() first.")
            return False

        if not self.validate_record(record):
            return False

        try:
            logger.info(f"Updating record cx.vmx.matadisco/{rkey}...")
            response = requests.post(
                f"{self.pds_url}/xrpc/com.atproto.repo.putRecord",
                json={
                    "collection": COLLECTION,
                    "repo": self.did,
                    "rkey": rkey,
                    "record": record
                },
                headers={
                    "Authorization": f"Bearer {self.access_token}",
                    "Content-Type": "application/json"
                }
            )

            if response.status_code == 429:
                reset = response.headers.get("ratelimit-reset")
                reset_time = int(reset) if reset else time.time() + 60
                wait_seconds = max(reset_time - time.time(), 1)
                logger.warning(f"Rate limit hit. Waiting {wait_seconds:.1f}s...")
                time.sleep(wait_seconds)
                return self.edit_record(rkey, record)

            if response.status_code != 200:
                logger.error(f"Server response: {response.status_code} {response.text}")
                return False

            data = response.json()
            logger.info(f"Record updated successfully: {data.get(chr(117)+chr(114)+chr(105), chr(63))} (cid: {data.get(chr(99)+chr(105)+chr(100), chr(63))})")
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to update: {e}")
            return False

    def fetch_record(self, rkey: str) -> Optional[Dict[str, Any]]:
        """Fetch a live record from this repo by rkey (uses instance credentials)."""
        return get_existing_record(self, rkey)

    def list_records(self) -> Optional[List[Dict[str, Any]]]:
        """List all records in this repo for the Matadisco collection."""
        records = []
        cursor = None
        while True:
            params = {"collection": COLLECTION, "repo": self.did, "limit": 100}
            if cursor:
                params["cursor"] = cursor
            response = requests.get(
                f"{self.pds_url}/xrpc/com.atproto.repo.listRecords",
                params=params
            )
            response.raise_for_status()
            data = response.json()
            records.extend(data.get("records", []))
            cursor = data.get("cursor")
            if not cursor:
                break
        return records

    def delete_record(self, rkey: str) -> bool:
        """Delete a single record from the PDS by record key."""
        if self.dry_run:
            logger.info(f"DRY RUN: Would delete cx.vmx.matadisco/{rkey}")
            return True

        if not self.access_token:
            logger.error("Not authenticated. Call authenticate() first.")
            return False

        try:
            logger.info(f"Deleting record cx.vmx.matadisco/{rkey}...")
            response = requests.post(
                f"{self.pds_url}/xrpc/com.atproto.repo.deleteRecord",
                json={
                    "collection": COLLECTION,
                    "repo": self.did,
                    "rkey": rkey
                },
                headers={
                    "Authorization": f"Bearer {self.access_token}",
                    "Content-Type": "application/json"
                }
            )

            if response.status_code == 429:
                reset = response.headers.get("ratelimit-reset")
                reset_time = int(reset) if reset else time.time() + 60
                wait_seconds = max(reset_time - time.time(), 1)
                logger.warning(f"Rate limit hit. Waiting {wait_seconds:.1f}s...")
                time.sleep(wait_seconds)
                return self.delete_record(rkey)

            if response.status_code not in (200, 204):
                logger.error(f"Server response: {response.status_code} {response.text}")
                return False

            logger.info(f"Record deleted successfully: cx.vmx.matadisco/{rkey}")
            return True

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to delete: {e}")
            return False

    def calculate_delay(self, index: int, total: int) -> float:
        """Calculate delay based on position in batch."""
        if total <= 1:
            return 0.0

        # Linear spread from MIN_DELAY to MAX_DELAY
        progress = index / (total - 1)
        delay = MIN_DELAY + (MAX_DELAY - MIN_DELAY) * progress
        return delay


def load_record(filepath: str) -> Optional[Dict[str, Any]]:
    """Load a JSON record from a file."""
    try:
        with open(filepath, "r") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"❌ Failed to load {filepath}: {e}")
        return None


def load_records_from_dir(directory: str) -> List[Dict[str, Any]]:
    """Load all JSON records from a directory."""
    records = []
    path = Path(directory)
    for json_file in sorted(path.glob("*.json")):
        record = load_record(str(json_file))
        if record:
            records.append((str(json_file), record))
    return records


def main():
    parser = argparse.ArgumentParser(description="Matadisco Producer")
    parser.add_argument("--validate", action="store_true", help="Validate a record")
    parser.add_argument("--dry-run", action="store_true", help="Preview publishing without sending")
    parser.add_argument("--publish", action="store_true", help="Publish records")
    parser.add_argument("--file", help="Path to a single JSON record file")
    parser.add_argument("--dir", help="Directory containing JSON records")
    parser.add_argument("--spread", action="store_true", help="Spread publishing over time to respect rate limits")
    parser.add_argument("--delete", action="store_true", help="Delete a record by rkey from the PDS (irreversible)")
    parser.add_argument("--rkey", help="Record key of the record to delete")
    parser.add_argument("--edit", action="store_true", help="Update an existing record by rkey via putRecord (requires --rkey, --file, --reason)")
    parser.add_argument("--reason", help="Human-readable reason for the mutation (REQUIRED for --edit and --delete; recorded in the provenance ledger)")
    parser.add_argument("--list", action="store_true", help="List all records in the repo for the Matadisco collection (read-only)")

    args = parser.parse_args()

    if not args.validate and not args.publish and not args.dry_run and not args.delete and not args.edit and not args.list:
        parser.print_help()
        sys.exit(1)

    # List mode (read-only)
    if args.list:
        if not HANDLE or not APP_PASSWORD:
            logger.error("Missing credentials. Set MATADISCO_HANDLE and MATADISCO_APP_PASSWORD in .env")
            sys.exit(1)
        producer = MatadiscoProducer(PDS_URL, HANDLE, APP_PASSWORD, dry_run=False)
        if not producer.authenticate():
            sys.exit(1)
        records = producer.list_records()
        logger.info(f"{len(records)} record(s) in cx.vmx.matadisco:")
        for r in records:
            tags = r.get("value", {}).get("tags", [])
            uri = r.get("uri")
            print(uri, "->", tags)
        sys.exit(0)

    # Mutation modes (edit/delete): credentials + mandatory provenance reason
    if args.edit or args.delete:
        if not args.rkey:
            logger.error("Please specify --rkey")
            sys.exit(1)
        if not (args.edit and args.file):
            if args.edit:
                logger.error("Edit mode requires --file with the updated record")
                sys.exit(1)
        if not args.reason or not args.reason.strip():
            logger.error("Provenance law: --reason is REQUIRED. Mutations are never anonymous.")
            sys.exit(1)
        if not HANDLE or not APP_PASSWORD:
            logger.error("Missing credentials. Set MATADISCO_HANDLE and MATADISCO_APP_PASSWORD in .env")
            sys.exit(1)
        producer = MatadiscoProducer(PDS_URL, HANDLE, APP_PASSWORD, dry_run=args.dry_run)
        if not args.dry_run and not producer.authenticate():
            sys.exit(1)

        # FETCH-BEFORE-MUTATE: snapshot the live before-state (also proves the rkey exists)
        before_state = producer.fetch_record(args.rkey)
        if before_state is None and not args.dry_run:
            logger.error(f"ABORT: no live record at cx.vmx.matadisco/{args.rkey} on this repo. Nothing to mutate. (Check with listRecords; refusing to act blind.)")
            sys.exit(1)

        if args.edit:
            record = load_record(args.file)
            if record is None:
                sys.exit(1)
            ok = producer.edit_record(args.rkey, record)
            if ok and not args.dry_run:
                append_ledger("edit", args.rkey, args.reason, before=before_state.get("value") if before_state else None, after=record, result_uri=f"at://{producer.did}/{COLLECTION}/{args.rkey}")
            logger.info(f"Edit outcome: {ok} for cx.vmx.matadisco/{args.rkey}")
            sys.exit(0 if ok else 1)

        if args.delete:
            ok = producer.delete_record(args.rkey)
            if ok and not args.dry_run:
                append_ledger("delete", args.rkey, args.reason, before=before_state.get("value") if before_state else None, result_uri=f"at://{producer.did}/{COLLECTION}/{args.rkey}")
            logger.info(f"Deletion outcome: {ok} for cx.vmx.matadisco/{args.rkey}")
            sys.exit(0 if ok else 1)

    # Load records
    records = []
    if args.file:
        record = load_record(args.file)
        if record:
            records.append((args.file, record))
    elif args.dir:
        records = load_records_from_dir(args.dir)
    else:
        logger.error("❌ Please specify --file or --dir")
        sys.exit(1)

    if not records:
        logger.error("❌ No records loaded")
        sys.exit(1)

    # Validate mode (doesn't need credentials)
    if args.validate:
        logger.info(f"🔍 Validating {len(records)} record(s)...")
        producer = MatadiscoProducer(PDS_URL, "", "", dry_run=True)
        for filepath, record in records:
            logger.info(f"📄 {filepath}")
            producer.validate_record(record)
        return

    # Dry run or publish mode
    # Check credentials
    if not HANDLE or not APP_PASSWORD:
        logger.error("❌ Missing credentials. Set MATADISCO_HANDLE and MATADISCO_APP_PASSWORD in .env")
        sys.exit(1)

    producer = MatadiscoProducer(PDS_URL, HANDLE, APP_PASSWORD, dry_run=args.dry_run)

    # Authenticate (skip for dry run)
    if not args.dry_run:
        if not producer.authenticate():
            sys.exit(1)

    logger.info(f"📤 Publishing {len(records)} record(s)...")

    successful = 0
    for i, (filepath, record) in enumerate(records):
        logger.info(f"📄 {filepath} ({i+1}/{len(records)})")

        if producer.publish_record(record):
            successful += 1

        # Delay between publishes
        if args.spread and i < len(records) - 1:
            delay = producer.calculate_delay(i, len(records))
            logger.info(f"⏳ Waiting {delay:.1f}s before next publish...")
            time.sleep(delay)

    logger.info(f"📊 Summary: {successful}/{len(records)} published successfully")

    if successful < len(records):
        sys.exit(1)


if __name__ == "__main__":
    main()
