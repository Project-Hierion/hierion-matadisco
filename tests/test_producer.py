"""Offline validator tests for the Matadisco Producer.

These tests exercise validation logic ONLY. No network calls, no credentials,
safe for public CI. They validate the shipped example records against the
project-hierion custom Lexicons and the cx.vmx.matadisco base Lexicon.
"""
import json
import sys
from pathlib import Path

import pytest

# Allow direct import of the producer module regardless of CWD
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from matadisco_producer import (  # noqa: E402
    LEXICON_LLMDATAHUB,
    LEXICON_CADMIES,
    LEXICON_MATADISCO,
    MatadiscoProducer,
    load_record,
    load_records_from_dir,
)

RECORDS_DIR = REPO_ROOT / "docs" / "records"


@pytest.fixture
def producer():
    """Validator fixture — dry-run producer, no credentials, no network."""
    return MatadiscoProducer("http://localhost", "test", "test", dry_run=True)


@pytest.fixture(scope="session")
def example_records():
    """Load every shipped example record once."""
    files = sorted(RECORDS_DIR.glob("*.json"))
    assert files, "no example records found in docs/records/"
    return [(f.name, json.loads(f.read_text())) for f in files]


class TestLexiconConstants:
    """Guard the namespace invariants."""

    def test_lexicon_namespaces_are_org_dot(self):
        assert LEXICON_LLMDATAHUB == "org.project-hierion.llmdatahub"
        assert LEXICON_CADMIES == "org.project-hierion.cadmies"

    def test_matadisco_base_lexicon_is_cx_vmx(self):
        assert LEXICON_MATADISCO == "cx.vmx.matadisco"


class TestShippedRecords:
    """Every shipped record must validate against its declared Lexicon."""

    def test_all_example_records_validate(self, producer, example_records):
        for name, record in example_records:
            assert producer.validate_record(record), f"record failed validation: {name}"

    def test_every_record_has_known_type(self, example_records):
        known = {LEXICON_LLMDATAHUB, LEXICON_CADMIES, LEXICON_MATADISCO}
        for name, record in example_records:
            assert record.get("$type") in known, f"unknown $type in {name}: {record.get('$type')}"


class TestValidationNegatives:
    """The validator must reject malformed records honestly."""

    def test_missing_type_rejected(self, producer):
        assert not producer.validate_record({"resource": "https://example.com"})

    def test_unknown_lexicon_rejected(self, producer):
        bad = {"$type": "com.example.unknown", "resource": "https://x.example", "publishedAt": "2026-01-01T00:00:00Z"}
        assert not producer.validate_record(bad)

    def test_llmdatahub_missing_nested_field_rejected(self, producer):
        bad = {
            "$type": LEXICON_LLMDATAHUB,
            "resource": "https://example.com",
            "publishedAt": "2026-01-01T00:00:00Z",
            "project-hierion": {"datasetName": "x"},  # most nested fields missing
        }
        assert not producer.validate_record(bad)

    def test_cadmies_missing_nested_field_rejected(self, producer):
        bad = {
            "$type": LEXICON_CADMIES,
            "resource": "ipfs://bafyabc",
            "publishedAt": "2026-01-01T00:00:00Z",
            "cadmies": {"conceptName": "x"},
        }
        assert not producer.validate_record(bad)


class TestLoader:
    """Record loading helpers."""

    def test_load_record_valid_json(self, tmp_path):
        f = tmp_path / "r.json"
        f.write_text(json.dumps({"a": 1}))
        assert load_record(str(f)) == {"a": 1}

    def test_load_record_missing_returns_none(self, tmp_path):
        assert load_record(str(tmp_path / "nope.json")) is None

    def test_load_records_from_dir_sorted(self, tmp_path):
        for n in ["b.json", "a.json"]:
            (tmp_path / n).write_text(json.dumps({"$type": "t"}))
        out = load_records_from_dir(str(tmp_path))
        assert [name for name, _ in out] == [str(tmp_path / "a.json"), str(tmp_path / "b.json")]


class TestDelay:
    """Rate-limit spread calculation."""

    def test_single_record_no_delay(self, producer):
        assert producer.calculate_delay(0, 1) == 0.0

    def test_spread_is_monotonic(self, producer):
        delays = [producer.calculate_delay(i, 10) for i in range(10)]
        assert delays == sorted(delays)


class TestProvenanceLaws:
    """The provenance ledger and mutation safety rails."""

    def test_append_ledger_requires_reason(self, tmp_path, monkeypatch):
        ledger = tmp_path / "ledger.jsonl"
        monkeypatch.setattr("matadisco_producer.LEDGER_PATH", str(ledger))
        from matadisco_producer import append_ledger
        assert not append_ledger("delete", "rkey1", reason=None)
        assert not append_ledger("delete", "rkey1", reason="   ")
        assert not ledger.exists()

    def test_append_ledger_writes_valid_entry(self, tmp_path, monkeypatch):
        ledger = tmp_path / "ledger.jsonl"
        monkeypatch.setattr("matadisco_producer.LEDGER_PATH", str(ledger))
        from matadisco_producer import append_ledger
        ok = append_ledger("edit", "rkey1", "test reason", before={"a": 1}, after={"a": 2})
        assert ok and ledger.exists()
        import json
        entry = json.loads(ledger.read_text().strip())
        assert entry["action"] == "edit"
        assert entry["reason"] == "test reason"
        assert entry["before"] == {"a": 1} and entry["after"] == {"a": 2}
        assert entry["timestamp"].endswith("Z")

    def test_edit_record_dry_run_no_network(self, producer, capsys):
        rec = {chr(36)+"type": "cx.vmx.matadisco", "resource": "https://x.example", "publishedAt": "2026-01-01"}
        assert producer.edit_record("fakeRkey", rec)
        out = capsys.readouterr().out
        assert "resource" in out
