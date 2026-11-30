# Phase 1 Execution Plan & Status Tracker (CP00015 - Track A1)

**Student:** Asish Kumar Patra (Roll No: 23035010036)  
**Role:** Corpus Lead (Track A1)  
**Target Completion Date:** December 20, 2026  
**Repository Branch:** `track-a1-asish`  

---

## Executive Summary

To compress the 12-week Phase I schedule into a high-intensity **20-day sprint ending December 20, 2026**, this execution plan establishes the foundational data architecture, parsing pipeline, and verification harness for **CP00015 (Building an AI That Cannot Lie)**.

---

## 20-Day Timeline & Milestone Breakdown

| Sprint | Dates | Focus Area | Deliverables & Status |
| :--- | :--- | :--- | :--- |
| **Sprint 1** | Nov 30 – Dec 6 | **Schema & Baseline Parser** | • `schema_v1.json` (PassageChunk contract)<br>• `doi_manifest.json` (4 pilot papers)<br>• `ingestion/parser.py` (PyMuPDF engine)<br>• Unit test suite (`tests/test_parser.py`) |
| **Sprint 2** | Dec 7 – Dec 13 | **Parsing Fidelity & Layouts** | • Character offset indexing & SHA-256 verification<br>• Two-column layout & caption/footnote handling<br>• Mid-Audit 1: ≥ 99% span accuracy verification |
| **Sprint 3** | Dec 14 – Dec 20 | **Freezing & Reporting** | • Batch ingestion runner for 4+ pilot papers<br>• Tag `v1.0-phase1` in Git<br>• Report I drafting & Viva 1 preparation |

---

## Technical Specifications & Module Architecture

### 1. Data Contract (`schema_v1.json`)
The `PassageChunk` schema mandates:
- Unique SHA-256 `chunk_id` derived from DOI, section index, and character spans.
- Exact character offsets (`char_start`, `char_end`) for downstream citation verification.
- Metadata including page numbers, bounding boxes, and table flags.

### 2. Ingestion Module (`ingestion/parser.py`)
- Built on **PyMuPDF (`fitz`)**.
- Extracts text blocks with positional bounding boxes.
- Computes SHA-256 file hashes to guarantee provenance integrity.

---

## Next Steps for Execution
1. Download or place the 4 pilot PDFs in `data/pilot_papers/`.
2. Run parser batch processing over pilot papers.
3. Conduct span accuracy audit against raw text.
