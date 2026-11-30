"""
CP00015 Track A1: Phase I Benchmark & Baseline Comparison Generator.

Compares Baseline v0 (raw PyMuPDF blocks + stateless heading regex) against
Upgraded Track A1 PDFParser across the 4-paper Class [A] RA pilot corpus and
freezes deterministic CSV artifacts inside benchmarks/.
"""

from __future__ import annotations

import csv
import json
import os
import sys
import time
from typing import Any, Dict, List

import pymupdf as fitz

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from ingestion.parser import PDFParser, compute_sha256  # noqa: E402


def run_raw_baseline(pdf_path: str) -> Dict[str, Any]:
    """Simulate original Phase I v0 baseline (raw blocks + stateless keyword sectioning)."""
    t0 = time.perf_counter()
    doc = fitz.open(pdf_path)
    full_text = "".join(page.get_text() + "\n" for page in doc)
    chunks: List[Dict[str, Any]] = []
    keywords = [
        "abstract",
        "introduction",
        "methods",
        "results",
        "discussion",
        "reference",
        "conclusion",
        "background",
    ]
    for page in doc:
        for block in page.get_text("blocks"):
            if block[6] != 0:
                continue
            txt = block[4].strip()
            if not txt:
                continue
            last_end = chunks[-1]["char_end"] if chunks else 0
            cs = full_text.find(txt, last_end)
            if cs == -1:
                cs = last_end
            ce = cs + len(txt)
            first_line = txt.split("\n")[0].strip()
            is_heading = len(first_line) < 100 and (
                first_line.isupper() or any(k in first_line.lower() for k in keywords)
            )
            chunks.append(
                {
                    "text": txt,
                    "char_start": cs,
                    "char_end": ce,
                    "section_title": first_line if is_heading else "Body Section",
                }
            )
    pages = len(doc)
    doc.close()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    exact = sum(1 for c in chunks if full_text[c["char_start"] : c["char_end"]] == c["text"])
    return {
        "pages": pages,
        "chunks": chunks,
        "exact_spans": exact,
        "elapsed_ms": elapsed_ms,
    }


def main() -> None:
    manifest_path = os.path.join(ROOT_DIR, "doi_manifest.json")
    pdf_dir = os.path.join(ROOT_DIR, "data", "pilot_papers")
    out_dir = os.path.join(ROOT_DIR, "benchmarks")
    os.makedirs(out_dir, exist_ok=True)

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    corpus_rows: List[Dict[str, Any]] = []
    agg_base = {"chunks": 0, "exact": 0, "short": 0, "body": 0, "chars": 0, "over1200": 0, "ms": 0.0}
    agg_up = {"chunks": 0, "exact": 0, "short": 0, "body": 0, "chars": 0, "over1200": 0, "ms": 0.0}

    for entry in manifest:
        pdf_path = os.path.join(pdf_dir, entry["filename"])
        sha256 = compute_sha256(pdf_path)

        base = run_raw_baseline(pdf_path)
        bc = base["chunks"]
        b_short = sum(1 for c in bc if len(c["text"]) < 15)
        b_body = sum(1 for c in bc if c["section_title"] == "Body Section")
        b_chars = sum(len(c["text"]) for c in bc)
        b_over = sum(1 for c in bc if len(c["text"]) > 1200)

        t0 = time.perf_counter()
        with PDFParser(pdf_path, entry["doi"], entry["title"]) as parser:
            full_text = parser.extract_full_text()
            uc = parser.parse_chunks()
        up_ms = (time.perf_counter() - t0) * 1000.0

        u_exact = sum(1 for c in uc if full_text[c["char_start"] : c["char_end"]] == c["text"])
        u_short = sum(1 for c in uc if len(c["text"]) < 15)
        u_body = sum(1 for c in uc if c["section_title"] == "Body Section")
        u_chars = sum(len(c["text"]) for c in uc)
        u_over = sum(1 for c in uc if len(c["text"]) > 1200)
        u_tables = sum(1 for c in uc if c["metadata"].get("is_table"))
        u_caps = sum(1 for c in uc if c["metadata"].get("is_caption"))
        u_foots = sum(1 for c in uc if c["metadata"].get("is_footnote"))

        corpus_rows.append(
            {
                "filename": entry["filename"],
                "doi": entry["doi"],
                "pmcid": entry.get("pmcid", ""),
                "file_sha256": sha256,
                "pages": base["pages"],
                "baseline_blocks": len(bc),
                "upgraded_chunks": len(uc),
                "span_accuracy_pct": round(100.0 * u_exact / len(uc), 2),
                "avg_chunk_chars": round(u_chars / len(uc), 1),
                "max_chunk_chars": max(len(c["text"]) for c in uc),
                "short_fragments_lt15": u_short,
                "body_section_fallback_pct": round(100.0 * u_body / len(uc), 2),
                "table_chunks": u_tables,
                "caption_chunks": u_caps,
                "footnote_chunks": u_foots,
                "parse_time_ms": round(up_ms, 1),
            }
        )

        agg_base["chunks"] += len(bc)
        agg_base["exact"] += base["exact_spans"]
        agg_base["short"] += b_short
        agg_base["body"] += b_body
        agg_base["chars"] += b_chars
        agg_base["over1200"] += b_over
        agg_base["ms"] += base["elapsed_ms"]

        agg_up["chunks"] += len(uc)
        agg_up["exact"] += u_exact
        agg_up["short"] += u_short
        agg_up["body"] += u_body
        agg_up["chars"] += u_chars
        agg_up["over1200"] += u_over
        agg_up["ms"] += up_ms

    corpus_csv = os.path.join(out_dir, "phase1_corpus_metrics.csv")
    with open(corpus_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(corpus_rows[0].keys()))
        writer.writeheader()
        writer.writerows(corpus_rows)

    comp_rows = [
        {
            "system": "Baseline v0 (Raw PyMuPDF Blocks)",
            "total_chunks": agg_base["chunks"],
            "span_accuracy_pct": round(100.0 * agg_base["exact"] / agg_base["chunks"], 2),
            "avg_chunk_chars": round(agg_base["chars"] / agg_base["chunks"], 1),
            "short_fragment_rate_pct": round(100.0 * agg_base["short"] / agg_base["chunks"], 2),
            "body_section_fallback_pct": round(100.0 * agg_base["body"] / agg_base["chunks"], 2),
            "oversized_gt1200_count": agg_base["over1200"],
            "total_runtime_ms": round(agg_base["ms"], 1),
        },
        {
            "system": "Upgraded Track A1 (Section-Aware Column Parser)",
            "total_chunks": agg_up["chunks"],
            "span_accuracy_pct": round(100.0 * agg_up["exact"] / agg_up["chunks"], 2),
            "avg_chunk_chars": round(agg_up["chars"] / agg_up["chunks"], 1),
            "short_fragment_rate_pct": round(100.0 * agg_up["short"] / agg_up["chunks"], 2),
            "body_section_fallback_pct": round(100.0 * agg_up["body"] / agg_up["chunks"], 2),
            "oversized_gt1200_count": agg_up["over1200"],
            "total_runtime_ms": round(agg_up["ms"], 1),
        },
    ]

    comp_csv = os.path.join(out_dir, "phase1_baseline_vs_upgraded.csv")
    with open(comp_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(comp_rows[0].keys()))
        writer.writeheader()
        writer.writerows(comp_rows)

    print("Saved:", corpus_csv)
    print("Saved:", comp_csv)
    print("\n--- Baseline vs Upgraded Summary ---")
    for r in comp_rows:
        print(r)


if __name__ == "__main__":
    main()
