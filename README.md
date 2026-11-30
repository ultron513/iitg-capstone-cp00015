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
├── .github/workflows/
│   └── ci.yml                 # Automated pytest & chunk validation CI
├── benchmarks/
│   ├── phase1_corpus_metrics.csv
│   └── phase1_baseline_vs_upgraded.csv
├── contracts/
│   └── v1.0/
│       ├── interfaces.py      # Shared PassageChunk, ExtractedRow, Verdict, EvidenceRecord contracts
│       └── schema_v1.json     # Canonical 12-field extraction JSON schema (SI units)
├── data/
│   ├── pilot_papers/          # Open-access RA phytochemical pilot PDFs (Class [A])
│   └── parsed_output/         # Structured JSON chunks with character offsets & SHA-256
├── ingestion/
│   └── parser.py              # Core Corpus Ingestion module (Track A1 owner)
├── report_phase1/
│   ├── main.tex               # Official IITG B.Sc. (Hons.) DS&AI DA487 LaTeX report
│   ├── student_details.tex    # Course, trimester, and mentor metadata
│   ├── references.bib         # Verified BibTeX bibliography
│   └── figures/               # Vector architecture and benchmark figures
├── tests/
│   ├── test_parser.py         # Unit tests for SHA-256, chunking, and corpus span parity
│   └── test_parser_robust.py  # Two-column, caption/footnote, table, and split/merge tests
├── scripts/
│   ├── benchmark_phase1.py    # Baseline v0 vs. Upgraded Track A1 CSV generator
│   └── validate_chunks.py     # Rigorous schema, SHA-256, and live span parity validator
├── doi_manifest.json          # Official DOI/PMCID registry, SHA-256 hashes, and metadata
├── pyproject.toml             # Pytest path configuration
├── requirements.txt           # Python dependencies (PyMuPDF, Pydantic v2, Pytest)
├── schema_v1.json             # PassageChunk JSON schema
├── PHASE1_PLAN.md             # 20-day accelerated execution playbook
├── REPORT_PHASE1.md           # OES-compliant Phase I Technical Report & Error Audit
└── README.md                  # Project documentation
```

---

## Quick Start & Usage

### 1. Environment Setup
```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### 2. Running Unit Tests & Validation
```bash
pytest -v
python scripts/validate_chunks.py
```

### 3. Running the Parser on a PDF or Manifest
```bash
python ingestion/parser.py \
    --manifest doi_manifest.json \
    --pdf-dir data/pilot_papers \
    --output-dir data/parsed_output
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
