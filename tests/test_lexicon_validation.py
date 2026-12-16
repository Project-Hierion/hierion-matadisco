"""Lexicon-driven validation tests (vmx #19 feedback: machine-validatable schemas).

Regression guard for the dispatch bug found 2026-12-16T02:26Z: records carrying
a custom section (cadmies/project-hierion) MUST be validated against their
custom Lexicon — not merely the base Matadisco lexicon — so a drifted section
FAILS. Offline only; no network.
"""
import json
import copy
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from matadisco_producer import MatadiscoProducer  # noqa: E402
from lexicon_validator import load_lexicons, LexiconDefinition  # noqa: E402

LEXICON_DIR = REPO_ROOT / "docs" / "lexicon"
ANATTA = REPO_ROOT / "docs" / "records" / "test-concept-anatta.json"


@pytest.fixture
def producer():
    return MatadiscoProducer("http://localhost", "test", "test", dry_run=True)


@pytest.fixture
def anatta():
    return json.loads(ANATTA.read_text())


class TestLexiconFiles:
    """The shipped Lexicon JSONs must parse and be self-consistent."""

    def test_both_custom_lexicons_load(self):
        lexicons = load_lexicons(LEXICON_DIR)
        assert "org.project-hierion.cadmies" in lexicons
        assert "org.project-hierion.llmdatahub" in lexicons

    def test_lexicon_required_fields_declared(self):
        lexicons = load_lexicons(LEXICON_DIR)
        assert "definition" in lexicons["org.project-hierion.cadmies"].required
        assert "license" in lexicons["org.project-hierion.llmdatahub"].required


class TestDispatchRegression:
    """Custom-section records must validate against their CUSTOM lexicon."""

    def test_missing_required_section_field_rejected(self, producer, anatta):
        bad = copy.deepcopy(anatta)
        del bad["cadmies"]["definition"]
        assert not producer.validate_record(bad), (
            "drifted section passed validation — dispatch bug regression"
        )

    def test_wrong_type_section_field_rejected(self, producer, anatta):
        bad = copy.deepcopy(anatta)
        bad["cadmies"]["domains"] = "not-a-list"
        assert not producer.validate_record(bad)

    def test_valid_full_record_passes(self, producer, anatta):
        assert producer.validate_record(anatta)

    def test_bare_matadisco_record_still_valid(self, producer, anatta):
        bare = copy.deepcopy(anatta)
        del bare["cadmies"]
        assert producer.validate_record(bare)
