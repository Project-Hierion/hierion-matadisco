# LLMDataHub Dataset Schema — Matadisco Records

## Overview

This document defines the schema for publishing LLMDataHub dataset metadata to the Matadisco decentralized data discovery network. Records follow the core `cx.vmx.matadisco` schema with custom metadata under the `project-hierion` top-level key.

## Core Schema

All records must include the core fields defined by the Matadisco lexicon:

```json
{
  "resource": "URI string",
  "publishedAt": "YYYY-MM-DD",
  "tags": ["array", "of", "strings"],
  "preview": {
    "mimeType": "string",
    "url": "URI string"
  }
}
```

## Core Field Definitions

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| resource | string | Yes | URI pointing to the dataset (GitHub, institutional site, or other open repository) |
| publishedAt | string | Yes | Date the dataset was published (ISO format YYYY-MM-DD) |
| tags | array | No | Max 20 tags, each 1-200 characters. Must include `project-hierion` plus dataset-specific tags |
| preview | object | No | Preview link with mimeType and URL for quick reference |

## Custom Top-Level Key: project-hierion

All Project Hierion metadata lives under the `project-hierion` key. This key must match the `project-hierion` tag in the tags array.

## $type Field

Records published to Matadisco require two `$type` fields:

- **Top-level `$type`** — Always `cx.vmx.matadisco`. This identifies the record as a Matadisco record to the network.
- **Custom `$type`** — Inside your custom key (`project-hierion`), use your Lexicon ID (`org.project-hierion.llmdatahub`). This identifies the structure of your custom data.

## Schema Structure

```json
{
  "project-hierion": {
    "$type": "org.project-hierion.llmdatahub",
    "datasetName": "string",
    "organization": "string",
    "authors": ["string"],
    "license": "string",
    "description": "string",
    "source": "URI",
    "originalRepo": "URI",
    "size": "string",
    "language": "string",
    "format": "string",
    "attribution": "string",
    "sourceDate": "string (with disclaimer)"
  }
}
```

## Field Definitions

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| datasetName | string | Yes | Short name of the dataset (e.g., "wikitext", "ultrachat") |
| organization | string | Yes | Organization that published the original dataset |
| authors | array | Yes | List of individual authors/creators |
| license | string | Yes | Open license (MIT, Apache, CC-BY, etc.) |
| description | string | Yes | Brief description of the dataset and its purpose |
| source | URI | Yes | Direct link to the dataset (same as `resource` field) |
| originalRepo | URI | Yes | Link to the original LLMDataHub repository |
| size | string | No | Approximate size of the dataset (rows, GB, etc.) |
| language | string | No | Primary language of the dataset |
| format | string | No | Data format (jsonl, parquet, csv, etc.) |
| attribution | string | Yes | Full attribution statement with credit to original creators |
| sourceDate | string | Yes | Date the dataset was sourced, with disclaimer if approximate |

## License Policy

Only datasets with explicit open licenses are published:

- MIT
- Apache 2.0
- CC-BY (any version)
- BSD (any version)
- GPL (any version)

Datasets with no license, unclear licensing, or restrictive terms are skipped.

## Tagging Guidelines

**Required tags:**

- `project-hierion` — always included

**Recommended tags:**

- Dataset name (e.g., wikitext, ultrachat)
- Category (e.g., instruction-tuning, pretraining, sft)
- Domain (e.g., text-generation, conversation)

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

*(Rows dated before the earliest recoverable commit on this clone (2026-12-15T03:52Z) predate the repo's recoverable commit history; exact times were not recorded and are not fabricated - Zulu datetime law, 2026-12-16T00:58Z.)*

| Date | Version | Changes |
|------|---------|---------|
| 2026-07-31 | 1.0 | Initial schema definition |
| 2026-08-05 | 1.1 | Added $type field documentation and corrected example |
| 2026-12-15T20:25Z | 1.2 | Restored code fences and tables; corrected org.org typos to org.project-hierion.* |
| 2026-12-15T20:34Z | 1.3 | Dropped dolphin example (corporate-platform-hosted dataset); replaced with an open-hosted neutral dataset per the Project Hierion corporate-giant ban |
