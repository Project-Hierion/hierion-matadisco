# LLMDataHub License Audit

## Purpose

This document tracks the license audit of datasets in the Project Hierion fork of LLMDataHub. Only datasets with explicit open licenses are eligible for publication to Matadisco.

## Audit Criteria

A dataset passes the audit if it has one of the following licenses:
- MIT
- Apache 2.0
- CC-BY (any version)
- BSD (any version)
- GPL (any version)

A dataset fails the audit if:
- No license is specified
- License is unclear or ambiguous
- License is restrictive or non-open

## Audit Status

| Dataset | License | Status | Notes |
|---------|---------|--------|-------|
| dolphin | MIT | ✅ PASS | QuixiAI/Eric Hartford. Clean MIT license. |
| ultrachat | MIT | ✅ PASS | Clean MIT license. |
| redpajama | Apache 2.0 | ✅ PASS | Clean open license. |
| the_pile | MIT | ✅ PASS | EleutherAI. Clean MIT license. |
| openorca | MIT | ✅ PASS | Clean MIT license. |
| slim-pajama | Apache 2.0 | ✅ PASS | Clean open license. |
| wikitext | CC BY-SA 4.0 | ✅ PASS | Wikimedia. Clean CC license. |
| lima | CC BY-NC 4.0 | ❌ SKIP | Non-commercial restriction. Not open enough. |
| ... | ... | ... | More to be added |

## Full Audit (In Progress)

The full license audit is being conducted by reviewing each dataset in the LLMDataHub fork. This document will be updated as datasets are verified.

## Audit Log

| Date | Dataset | Action | Notes |
|------|---------|--------|-------|
| 2026-07-31 | dolphin | ✅ PASS | MIT license verified |
| 2026-07-31 | ultrachat | ✅ PASS | MIT license verified |
| 2026-07-31 | redpajama | ✅ PASS | Apache 2.0 verified |
| 2026-07-31 | the_pile | ✅ PASS | MIT verified |
| 2026-07-31 | openorca | ✅ PASS | MIT verified |
| 2026-07-31 | slim-pajama | ✅ PASS | Apache 2.0 verified |
| 2026-07-31 | wikitext | ✅ PASS | CC BY-SA 4.0 verified |
| 2026-07-31 | lima | ❌ SKIP | CC BY-NC 4.0 - non-commercial restriction |

**Note**: This is a starter document.

## Version History

| Date | Version | Changes |
|------|---------|---------|
| 2026-07-31 | 1.0 | Initial audit document (starter) |
| 2026-12-15 | 1.1 | Version history added for uniformity |
