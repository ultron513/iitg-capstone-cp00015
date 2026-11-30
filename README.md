# CP00015: Building an AI That Cannot Lie
### Self-Verifying Multi-Agent System for Scientific Literature
**Indian Institute of Technology Guwahati (IITG) — B.Sc. (Hons.) in Data Science and AI**

---

## Overview

Large Language Models frequently synthesize fluent summaries that introduce unverified citations, inaccurate numeric dosages, or fabricated facts. **Project CP00015** addresses this vulnerability by building a rigorous, self-verifying literature extraction and retrieval architecture designed to achieve a **0.0% hallucination rate** through isolated NLI verification and hard-deletion gates.

This repository hosts **Track A1 (Corpus Ingestion & Parsing)**, owned and maintained independently by **Asish Kumar Patra** (Roll No: `23035010036`), under the mentorship of Arpan Nishu (Ph.D. Scholar, Dept. of Biosciences & Bioengineering) and faculty supervision of Prof. Nanda Kishore (Dept. of Chemical Engineering).

---

## Architecture & Track Responsibilities

Track A1 forms the foundational entry point of the CP00015 pipeline. It ensures that raw PDF literature is converted into immutable, verifiable passage chunks with cryptographic provenance guarantees.

```
 [Raw Scientific PDF] ──> [Track A1: Ingestion & Parser] ──> [PassageChunk JSON + SHA-256] ──> [Track A2: Retrieval Lead]
```

### Key Module Features (`ingestion/parser.py`)
- **PyMuPDF (`fitz`) Engine:** Extracts text blocks with positional bounding boxes and layout preservation.
- **Exact Character Span Mapping:** Guarantees absolute `char_start` and `char_end` indexing against the raw document text ($\ge 99\%$ span fidelity).
- **Cryptographic Provenance:** Computes SHA-256 file hashes and deterministic chunk IDs to prevent data tampering.
- **Structural Heuristics:** Automated section header inference (`Abstract`, `Introduction`, `Methods`, `Results`, etc.) and table density classification.

---

## Repository Structure

```text
cp00015/
├── data/
│   ├── pilot_papers/          # Raw pilot PDF corpus (Attention Is All You Need, etc.)
│   └── parsed_output/         # Structured JSON chunks with character offsets
├── ingestion/
│   └── parser.py              # Core Corpus Ingestion module (Track A1 owner)
├── tests/
│   ├── test_parser.py         # Unit tests for SHA-256 & chunking contract
│   └── test_parser_robust.py  # Advanced heuristics & section/table detection tests
├── scripts/
│   └── validate_chunks.py     # Rigorous validation suite for parsed outputs
├── doi_manifest.json          # Official DOI registry and metadata mapping
├── schema_v1.json             # Official PassageChunk data contract schema
├── PHASE1_PLAN.md             # 20-day accelerated execution playbook
└── README.md                  # Project documentation
```

---

## Quick Start & Usage

### 1. Environment Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install PyMuPDF
```

### 2. Running Unit Tests
```bash
python3 -m unittest discover tests
```

### 3. Running the Parser on a PDF
```bash
python3 ingestion/parser.py \
    --pdf data/pilot_papers/pilot_paper_1.pdf \
    --doi "10.48550/arXiv.1706.03762" \
    --title "Attention Is All You Need" \
    --output data/parsed_output/pilot_paper_1_chunks.json
```

---

## Execution Roadmap & Milestone Status

| Phase | Timeline | Primary Objective | Status |
| :--- | :--- | :--- | :--- |
| **Phase I** | Nov 30 – Dec 20, 2026 | Corpus parser, DOI registry, $\ge 99\%$ span accuracy | **Completed / Active Sprint** |
| **Phase II** | Jan – Feb 2027 | Scale to 40+ papers, table linearization, GROBID fallback | **Upcoming** |
| **Phase III** | Mar – Apr 2027 | Live streaming ingestion, 15-paper blind split, Docker freeze | **Scheduled** |

---

## Institutional Governance

- **Institution:** Mehta Family School of Data Science and Artificial Intelligence, IIT Guwahati
- **Program:** Outreach Education and Skilling (OES) · 36-Credit Capstone Track
- **Document Baseline:** IITG-OES-CP-2026-V2.0
- **Integrity Pledge:** Zero-Hallucination Safety Standards

---
*Co-Authored-By: Claude Code <noreply@anthropic.com>*
