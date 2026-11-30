# Building an AI That Cannot Lie: A Self-Verifying Multi-Agent System for Scientific Literature, Phase I

**Institutional Track:** Indian Institute of Technology Guwahati (IITG) — Outreach Education and Skilling (OES), B.Sc. (Hons.) in Data Science and Artificial Intelligence (DS&AI), 36-Credit Capstone  
**Charter Baseline:** `IITG-OES-CP-2026-V2.0` · **Project Code:** `CP00015`  
**Student & Role:** Asish Kumar Patra (Roll No. `23035010036`) — **Track A1: Corpus Lead**  
**Git Branch & Release Tag:** `track-a1-asish` · `v1.0-phase1`  
**Project Mentor:** Arpan Nishu (Ph.D. Scholar, Dept. of Biosciences and Bioengineering, IIT Guwahati)  
**Doctoral Supervision:** Prof. Nanda Kishore (Dept. of Chemical Engineering, IIT Guwahati)

---

## 1. Executive Summary & Phase I Objectives

Large Language Models (LLMs) frequently synthesize fluent biomedical summaries that invent citations, swap drug doses, or drop assay context. Project **CP00015** prevents ungrounded generation by decoupling literature processing into four isolated agents: Retriever (Tracks A1–A2), Extractor (Tracks B1–B2), Context-Isolated Verifier (Tracks C1–C2), and Survivors-Only Synthesizer (Tracks D1–D3).

As **Track A1 (Corpus Lead)**, this Phase I deliverable establishes the deterministic Portable Document Format (PDF) ingestion layer (`ingestion/parser.py`), frozen Week-1 system contracts (`contracts/v1.0/`), cryptographic Secure Hash Algorithm 256-bit (SHA-256) file and chunk provenance (`doi_manifest.json`), and an automated stress-test and validation suite (`tests/`, `scripts/validate_chunks.py`). Across four Class [A] open-access peer-reviewed Rheumatoid Arthritis (RA) phytochemical papers (54 pages total), the upgraded Track A1 parser achieves **100.00% verbatim character-span parity** (exceeding the $\ge 99\%$ benchmark), eliminates all oversized blocks ($>1200$ characters), and cuts `"Body Section"` fallback labels from **92.29% to 8.76%**.

---

## 2. Symbolic AI vs. Statistical Machine Learning Differentiation

In accordance with Charter Section 2.2, Phase I strictly separates **Symbolic Artificial Intelligence (AI)** governance controls from downstream **Statistical Machine Learning (ML)** models ($\text{ML} \subset \text{AI}$):

- **Symbolic AI in Track A1 (Implemented in Phase I):**
  - Deterministic structural layout algebra (`_order_page_columns`) sorting top-spanning, left-column, right-column, and bottom-spanning bounding boxes without learned weights.
  - Rule-based regular-expression classifiers and typographic thresholds for section heading detection (`infer_section`), caption/footnote tagging, `"N / M"` and `"N of M"` journal page-number filtering, and table structure checks (`detect_table` + PyMuPDF `find_tables()`).
  - Canonical JSON Schema (`schema_v1.json`, `contracts/v1.0/schema_v1.json`) and Pydantic v2 runtime contracts (`contracts/v1.0/interfaces.py`) guaranteeing strict type invariants and SHA-256 lineage.
- **Statistical ML Integration (Downstream & Phase II):**
  - Track A1 outputs immutable `PassageChunk` objects that feed Track A2's dense embeddings + Best Matching 25 (BM25) Reciprocal Rank Fusion (RRF) retriever, Track B1's Quantized Low-Rank Adaptation (QLoRA) extractor, and Track C1's Natural Language Inference (NLI) verifier along the raw-source bypass.

---

## 3. Mathematical Formulations

### 3.1 Verbatim Character-Span Parity
Let $T_d$ denote the canonical reading-order raw text of document $d$, and let $\mathcal{C}_d = \{c_1, \dots, c_N\}$ be the extracted `PassageChunk` sequence where each chunk $c_i$ carries text $t_i$ and character interval $[a_i, b_i)$. Span fidelity $\text{Acc}_{\text{span}}$ is defined as:

$$\text{Acc}_{\text{span}}(d) = \frac{1}{N} \sum_{i=1}^{N} \mathbb{I}\!\left(T_d[a_i : b_i] = t_i \;\land\; 0 \le a_i < b_i \;\land\; b_{i-1} \le a_i\right) \times 100\%$$

Target benchmark: $\text{Acc}_{\text{span}} \ge 99.0\%$. Track A1 achieves **$\text{Acc}_{\text{span}} = 100.00\%$** across all 354 pilot chunks.

### 3.2 Extraction & Structural Precision Metrics
Consistent with Charter Section 6.2 [1, 2], structural classification quality (headings, tables, captions) is governed by Precision ($P$), Recall ($R$), and harmonic $F_1$:

$$P = \frac{\text{TP}}{\text{TP} + \text{FP}}, \qquad R = \frac{\text{TP}}{\text{TP} + \text{FN}}, \qquad F_1 = \frac{2PR}{P + R}$$

where $\text{TP}$, $\text{FP}$, and $\text{FN}$ denote true-positive, false-positive, and false-negative structural predictions respectively.

### 3.3 Deterministic Cryptographic Provenance
Each source PDF $f$ and chunk $c_i$ on 0-indexed page $p_i$ are fingerprinted via SHA-256:

$$h_{\text{file}}(f) = \text{SHA-256}(\text{bytes}(f)), \qquad \text{chunk\_id}_i = \text{SHA-256}\!\left(\text{DOI} \parallel p_i \parallel a_i \parallel b_i\right)$$

Any byte-level alteration to the source PDF or offset drift invalidates `validate_chunks.py` deterministically.

---

## 4. Class [A] Rheumatoid Arthritis Pilot Corpus

All four pilot papers are open-access, peer-reviewed Rheumatoid Arthritis phytochemical studies registered in `doi_manifest.json` with verified SHA-256 checksums:

| File | Digital Object Identifier (DOI) | PubMed Central ID (PMCID) | Botanical Compound & Target Context | Pages |
| :--- | :--- | :--- | :--- | :---: |
| `pilot_paper_1.pdf` | `10.1371/journal.pone.0145539` | `PMC4696817` | Curcumin metabolomic modulation in RA fibroblast-like synoviocytes (*PLoS ONE*, 2015) | 17 |
| `pilot_paper_2.pdf` | `10.3390/ijms17040498` | `PMC4848954` | Triptolide inhibition of TREM-1 inflammatory signaling in RA (*Int. J. Mol. Sci.*, 2016) | 14 |
| `pilot_paper_3.pdf` | `10.3892/mmr.2014.2070` | — | Resveratrol reduction of COX-2 and $\text{PGE}_2$ in adjuvant arthritis (*Mol. Med. Rep.*, 2014) | 7 |
| `pilot_paper_4.pdf` | `10.3390/pharmaceutics14030563` | `PMC8951435` | Berberine chitosan-coated bilosomes in RA inflammation (*Pharmaceutics*, 2022) | 16 |

---

## 5. Frozen Phase I Benchmarks & Baseline Comparison

Results below are frozen directly from `benchmarks/phase1_baseline_vs_upgraded.csv` and `benchmarks/phase1_corpus_metrics.csv` (`scripts/benchmark_phase1.py`):

### 5.1 Baseline v0 vs. Upgraded Track A1 Parser (Aggregate across 54 Pages)

| System Configuration | Total Chunks | Span Accuracy (%) | Avg. Chunk Length (chars) | Short Fragment Rate ($<15$ chars) | `"Body Section"` Fallback Rate (%) | Oversized Blocks ($>1200$ chars) | Runtime (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline v0** (Raw PyMuPDF Blocks) | 700 | 100.00% | 257.5 | 6.86% | 92.29% | 30 | 521.0 |
| **Upgraded Track A1** (Section-Aware Column Parser) | **354** | **100.00%** | **500.3** | **4.52%** | **8.76%** | **0** | 32,017.4 |

### 5.2 Per-Paper Phase I Frozen Metrics

| Paper | Baseline Blocks | Upgraded Chunks | Span Accuracy (%) | Avg. Chars | Max Chars | Short ($<15$) | `"Body Section"` (%) | Tables / Captions / Footnotes | Time (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `pilot_paper_1.pdf` | 334 | 91 | 100.00% | 499.4 | 1197 | 5 | 4.40% | 19 / 5 / 0 | 11,857.1 |
| `pilot_paper_2.pdf` | 105 | 88 | 100.00% | 518.0 | 1200 | 4 | 14.77% | 1 / 8 / 3 | 6,024.9 |
| `pilot_paper_3.pdf` | 77 | 56 | 100.00% | 563.6 | 1198 | 1 | 12.50% | 10 / 6 / 2 | 3,934.0 |
| `pilot_paper_4.pdf` | 184 | 119 | 100.00% | 458.0 | 1199 | 6 | 5.88% | 17 / 14 / 11 | 10,201.5 |

---

## 6. Candid Error Audit & Failure Diagnosis

1. **Structural Table Detection Latency (`32,017.4 ms` vs. `521.0 ms`):** Enabling PyMuPDF's vector/line `page.find_tables()` adds ~0.59s per page on average across 54 pages. In Phase II, running `find_tables()` selectively on pages with numeric/columnar signals or caching parsed manifests via SHA-256 deduplication will cut batch latency significantly.
2. **Residual `"Body Section"` Preamble (`8.76%`):** Front-matter metadata on page 1 (journal headers, author affiliations, correspondence lines) intentionally remains `"Body Section"` rather than misclassifying author names as section headings.
3. **Residual Short Fragments (`4.52%`, 16 / 354 chunks):** Manual inspection confirmed the remaining `<15`-character chunks are legitimate standalone sub-headings (e.g., `"Results"`, `"2.1. Results"`), axis-label tokens inside figures (`"Levels\n-1\n0\n1"`), or short DOI/license fragments separated by layout boundaries.
4. **Scanned / Non-Text PDFs (Phase II Target):** Current `PDFParser` targets born-digital open-access PDFs; scanned historical PDFs lacking embedded text layers will require the Phase II Geneal. Res. Open Bibliographic Data (GROBID) + Optical Character Recognition (OCR) fallback pipeline.

---

## 7. Automated Verification & Reproducibility

- **`pytest -v`:** 10/10 unit and Week 7–9 stress tests pass (`tests/test_parser.py`, `tests/test_parser_robust.py`), verifying SHA-256 determinism, two-column reading order, caption/footnote tagging, oversized block splitting, contiguous table grouping, bold figure-legend rejection, and live 4-paper corpus parity.
- **`python scripts/validate_chunks.py`:** Validates JSON schema compliance, `contracts/v1.0/interfaces.py` Pydantic v2 `PassageChunk` instantiation, PDF SHA-256 integrity, monotonic non-overlapping offsets, and 100.00% verbatim span parity on all four parsed outputs.
- **Continuous Integration:** `.github/workflows/ci.yml` executes both `pytest -v` and `scripts/validate_chunks.py` on every push to `main` or `track-a1-asish`.

---

## 8. List of Abbreviations

| Abbreviation | Full Expansion |
| :--- | :--- |
| BM25 | Best Matching 25 Ranking |
| CI | Continuous Integration |
| COX-2 | Cyclooxygenase-2 |
| DOI | Digital Object Identifier |
| DS&AI | Data Science and Artificial Intelligence |
| GROBID | Geneal. Res. Open Bibliographic Data |
| IITG | Indian Institute of Technology Guwahati |
| LLM | Large Language Model |
| ML | Machine Learning |
| NLI | Natural Language Inference |
| OCR | Optical Character Recognition |
| OES | Outreach Education and Skilling |
| PDF | Portable Document Format |
| $\text{PGE}_2$ | Prostaglandin $\text{E}_2$ |
| PMCID | PubMed Central Identifier |
| QLoRA | Quantized Low-Rank Adaptation |
| RA | Rheumatoid Arthritis |
| RRF | Reciprocal Rank Fusion |
| SHA-256 | Secure Hash Algorithm 256-bit |
| SI | International System of Units |
| TREM-1 | Triggering Receptor Expressed on Myeloid Cells 1 |

---

## References

[1] C. D. Manning, P. Raghavan, and H. Schütze, *Introduction to Information Retrieval*. Cambridge, UK: Cambridge University Press, 2008.  
[2] C. J. van Rijsbergen, *Information Retrieval*, 2nd ed. London, UK: Butterworths, 1979.  
[3] J. Cohen, "A coefficient of agreement for nominal scales," *Educational and Psychological Measurement*, vol. 20, no. 1, pp. 37–46, 1960.  
[4] T. Dettmers, A. Pagnoni, A. Holtzman, and L. Zettlemoyer, "QLoRA: Efficient finetuning of quantized LLMs," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 36, 2023.
