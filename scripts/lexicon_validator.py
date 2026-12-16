"""Lexicon-driven validation for the Matadisco producer. Built 2026-12-16T02:16Z.

Loads Lexicon JSON definitions and validates records against them, replacing
hand-rolled field enumeration with schema-derived checks (vmx feedback #19:
custom keys should be machine-validatable, not only documented).
"""
import json
import logging
from pathlib import Path
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class LexiconDefinition:
    """A parsed ATProto Lexicon record definition."""

    def __init__(self, lexicon_doc: Dict[str, Any]):
        self.doc = lexicon_doc
        self.id = lexicon_doc["id"]
        main = lexicon_doc["defs"]["main"]
        if main.get("type") != "record":
            raise ValueError(f"{self.id}: main def must be type record")
        self.required: List[str] = list(main.get("required", []))
        self.properties: Dict[str, Any] = main["properties"]


def load_lexicons(lexicon_dir) -> Dict[str, LexiconDefinition]:
    """Load every .json lexicon in a directory, keyed by lexicon id."""
    lexicons = {}
    for path in sorted(Path(lexicon_dir).glob("*.json")):
        doc = json.loads(path.read_text())
        if doc.get("lexicon") != 1:
            raise ValueError(f"{path}: not a lexicon document")
        if not doc.get("id"):
            raise ValueError(f"{path}: missing id")
        d = LexiconDefinition(doc)
        lexicons[d.id] = d
        logger.info("Loaded lexicon %s from %s", d.id, path.name)
    return lexicons


def validate_against_lexicon(record, lex, record_label) -> bool:
    """Validate a record body against a LexiconDefinition.

    Missing required fields are errors. Type-checked: string, integer,
    boolean, array (recursive item checks when declared). URI-format fields
    get a shape warning. Unknown fields tolerated (open records), logged debug.
    """
    ok = True
    for field in lex.required:
        if field not in record:
            logger.error("Missing required field [%s] in %s (%s)",
                         field, record_label, lex.id)
            ok = False
    for name, spec in lex.properties.items():
        if name not in record:
            continue
        ok &= _check_field(name, record[name], spec, record_label, lex.id)
    unknown = [k for k in record.keys() if k not in lex.properties and k != "$type"]
    if unknown:
        logger.debug("%s (%s): undeclared fields present: %s (tolerated)",
                     record_label, lex.id, unknown)
    return ok


def _check_field(name, value, spec, label, lex_id) -> bool:
    t = spec.get("type")
    if t == "string":
        if not isinstance(value, str):
            logger.error("Field [%s] in %s must be string (%s)", name, label, lex_id)
            return False
        fmt = spec.get("format")
        if fmt == "uri" and not value.startswith(("http://", "https://", "ipfs://", "at://")):
            logger.warning("Field [%s] in %s is not a recognized URI form: %r",
                           name, label, value)
        mn, mx = spec.get("minLength"), spec.get("maxLength")
        if mn is not None and len(value) < mn:
            logger.error("Field [%s] shorter than minLength %s (%s)", name, mn, lex_id)
            return False
        if mx is not None and len(value) > mx:
            logger.error("Field [%s] exceeds maxLength %s (%s)", name, mx, lex_id)
            return False
        return True
    if t == "integer":
        if not isinstance(value, int):
            logger.error("Field [%s] must be integer (%s)", name, lex_id)
            return False
        return True
    if t == "boolean":
        if not isinstance(value, bool):
            logger.error("Field [%s] must be boolean (%s)", name, lex_id)
            return False
        return True
    if t == "array":
        if not isinstance(value, list):
            logger.error("Field [%s] must be array (%s)", name, lex_id)
            return False
        mn, mx = spec.get("minItems"), spec.get("maxItems")
        if mn is not None and len(value) < mn:
            logger.error("Field [%s] has fewer than minItems %s (%s)", name, mn, lex_id)
            return False
        if mx is not None and len(value) > mx:
            logger.error("Field [%s] exceeds maxItems %s (%s)", name, mx, lex_id)
            return False
        item_spec = spec.get("items")
        inner_ok = True
        if item_spec:
            for item in value:
                inner_ok &= _check_field(name + "[]", item, item_spec, label, lex_id)
        return inner_ok
    logger.debug("Field [%s] type %r not strictly checked (%s)", name, t, lex_id)
    return True
