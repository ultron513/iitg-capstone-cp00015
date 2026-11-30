# Phase 1 Execution Plan & Status Tracker (CP00015 - Track A1)

**Student Developer:** Asish Kumar Patra (Roll No: `23035010036`)  
**Assigned Role:** Corpus Lead (Track A1)  
**Project Code:** CP00015 — *Building an AI That Cannot Lie*  
**Academic Cohort:** IITG OES B.Sc. (Hons.) Data Science & AI (2026–2027)  
**Assigned Branch:** `track-a1-asish`  
**Target Completion Date:** December 20, 2026  

---

## 1. Executive Summary & Sprint Strategy

Originally structured as a 12-week Phase I rollout, allocation timing requires compressing deliverables into an intensive **20-day sprint ending December 20, 2026**. Track A1 establishes the rigorous foundational data extraction pipeline, converting raw scientific literature into immutable, verifiable passage chunks equipped with exact character offsets and cryptographic provenance hashes.

---

## 2. 20-Day Accelerated Execution Timeline

| Sprint | Dates | Milestone Focus | Core Deliverables & Artifacts |
| :--- | :--- | :--- | :--- |
| **Sprint 1** | Nov 30 – Dec 6 | **Schema & Baseline Parser** | • `schema_v1.json` (`PassageChunk` contract)<br>• `doi_manifest.json` (4 pilot papers)<br>• `ingestion/parser.py` (PyMuPDF engine)<br>• Comprehensive test suite (`tests/`) |
| **Sprint 2** | Dec 7 – Dec 13 | **Parsing Fidelity & Layouts** | • Absolute character offset index validation<br>• Section header & table detection heuristics<br>• Mid-Audit 1: $\ge 99\%$ span fidelity verification |
| **Sprint 3** | Dec 14 – Dec 20 | **Freezing & Reporting** | • Batch corpus processing (4+ papers)<br>• Git tag `v1.0-phase1`<br>• Technical Report I & Viva 1 preparation |

---

## 3. Technical Specifications & Module Architecture

### Data Contract (`schema_v1.json`)
Every extracted passage chunk strictly conforms to the JSON schema, guaranteeing:
- **`chunk_id`**: 64-character SHA-256 hash combining DOI, page number, and span indices.
- **`doi` & `title`**: Cryptographic linkage to official registry entries.
- **`char_start` & `char_end`**: Exact positional offsets within the source text for citation verification.
- **`metadata`**: Page number, bounding box coordinates `[x0, y0, x1, y1]`, and table density flags.

### Core Ingestion Module (`ingestion/parser.py`)
- Engineered in Python using PyMuPDF (`fitz`).
- Pre-extracts document text to anchor block searches with zero offset drift.
- Incorporates robust heuristic classifiers for section title inference and table structure identification.

---

## 4. Verification & Quality Assurance Benchmarks

- **Span Fidelity Target:** $\ge 99.0\%$ match between extracted chunk text and raw document strings.
- **Test Coverage:** Automated unit test suite verifying hashing, schema validation, and heuristic accuracy.
- **Zero-Hallucination Compliance:** Designed to seamlessly feed downstream retrieval (Track A2) and isolation verification gates (Track C1).

---
*Co-Authored-By: Claude Code <noreply@anthropic.com>*
