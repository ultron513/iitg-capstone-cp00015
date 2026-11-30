"""
CP00015 Track A1: Rigorous Chunk, Provenance & Span Parity Validation Suite.

Verifies every parsed JSON file in data/parsed_output against:
  1. schema_v1.json field & type constraints
  2. contracts/v1.0/interfaces.py PassageChunk contract
  3. Cryptographic file_sha256 parity with doi_manifest.json & source PDF
  4. >= 99.0% (target 100%) verbatim character-span parity against PDFParser.extract_full_text()
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from typing import Any, Dict, List

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from contracts import PassageChunk  # noqa: E402
from ingestion import PDFParser, compute_sha256, load_paper_bundle  # noqa: E402

_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def validate_parsed_file(
    json_path: str,
    manifest_by_doi: Dict[str, Dict[str, Any]],
    pdf_dir: str,
    min_span_accuracy: float = 0.99,
) -> Dict[str, Any]:
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for req_top in ("doi", "title", "file_sha256", "raw_text_file", "raw_text_sha256", "total_chunks", "chunks"):
        if req_top not in data:
            raise ValueError(f"{json_path}: missing top-level key '{req_top}'")

    # Verify companion canonical *_raw.txt for zero-PyMuPDF downstream tracks (C1/D3)
    _, raw_text = load_paper_bundle(json_path)
    actual_raw_sha = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()
    if data["raw_text_sha256"] != actual_raw_sha:
        raise ValueError(
            f"{json_path}: raw_text_sha256 mismatch ({data['raw_text_sha256']} != {actual_raw_sha})"
        )

    chunks: List[Dict[str, Any]] = data["chunks"]
    if data["total_chunks"] != len(chunks):
        raise ValueError(
            f"{json_path}: total_chunks ({data['total_chunks']}) != len(chunks) ({len(chunks)})"
        )
    if len(chunks) == 0:
        raise ValueError(f"{json_path}: zero chunks extracted")

    seen_ids = set()
    prev_end = -1
    for i, chunk in enumerate(chunks):
        for req_field in ("chunk_id", "doi", "title", "section_title", "text", "char_start", "char_end", "metadata"):
            if req_field not in chunk:
                raise ValueError(f"{json_path} chunk[{i}]: missing required field '{req_field}'")

        cid = chunk["chunk_id"]
        if not isinstance(cid, str) or not _HEX64_RE.match(cid):
            raise ValueError(f"{json_path} chunk[{i}]: invalid SHA-256 chunk_id {cid!r}")
        if cid in seen_ids:
            raise ValueError(f"{json_path} chunk[{i}]: duplicate chunk_id {cid}")
        seen_ids.add(cid)

        if not isinstance(chunk["text"], str) or not chunk["text"].strip():
            raise ValueError(f"{json_path} chunk[{i}]: empty text")

        cs, ce = chunk["char_start"], chunk["char_end"]
        if not (isinstance(cs, int) and isinstance(ce, int)) or cs < 0 or cs >= ce:
            raise ValueError(f"{json_path} chunk[{i}]: invalid offsets ({cs}, {ce})")
        if cs < prev_end:
            raise ValueError(f"{json_path} chunk[{i}]: overlapping span start {cs} < prev_end {prev_end}")
        prev_end = ce

        meta = chunk["metadata"]
        if not isinstance(meta.get("page_number"), int) or meta["page_number"] < 1:
            raise ValueError(f"{json_path} chunk[{i}]: invalid page_number {meta.get('page_number')!r}")
        bbox = meta.get("bbox")
        if bbox is not None and (not isinstance(bbox, list) or len(bbox) != 4):
            raise ValueError(f"{json_path} chunk[{i}]: invalid bbox {bbox!r}")

        # Verify Week-1 PassageChunk contract adaptation
        PassageChunk.from_parser_dict(chunk)

    # Verify PDF SHA-256 and live verbatim span parity
    doi = data["doi"]
    manifest_entry = manifest_by_doi.get(doi)
    if manifest_entry is None:
        raise ValueError(f"{json_path}: DOI {doi!r} not registered in doi_manifest.json")

    pdf_path = os.path.join(pdf_dir, manifest_entry["filename"])
    if not os.path.exists(pdf_path):
        raise ValueError(f"{json_path}: source PDF missing at {pdf_path}")

    actual_sha = compute_sha256(pdf_path)
    if data["file_sha256"] != actual_sha:
        raise ValueError(
            f"{json_path}: file_sha256 mismatch ({data['file_sha256']} != {actual_sha})"
        )
    if manifest_entry.get("file_sha256") and manifest_entry["file_sha256"] != actual_sha:
        raise ValueError(
            f"{json_path}: doi_manifest.json file_sha256 mismatch for {manifest_entry['filename']}"
        )

    with PDFParser(pdf_path, doi, data["title"]) as parser:
        full_text = parser.extract_full_text()

    exact_raw = sum(1 for c in chunks if raw_text[c["char_start"] : c["char_end"]] == c["text"])
    if exact_raw != len(chunks):
        raise ValueError(f"{json_path}: raw_text span mismatch ({exact_raw}/{len(chunks)})")

    exact_matches = sum(1 for c in chunks if full_text[c["char_start"] : c["char_end"]] == c["text"])
    span_accuracy = exact_matches / len(chunks)
    if span_accuracy < min_span_accuracy:
        raise ValueError(
            f"{json_path}: span accuracy {span_accuracy:.4%} below threshold {min_span_accuracy:.2%}"
        )

    return {
        "file": os.path.basename(json_path),
        "chunks": len(chunks),
        "exact_matches": exact_matches,
        "span_accuracy": span_accuracy,
        "sha256_verified": True,
    }


def main() -> int:
    manifest_path = os.path.join(ROOT_DIR, "doi_manifest.json")
    pdf_dir = os.path.join(ROOT_DIR, "data", "pilot_papers")
    out_dir = os.path.join(ROOT_DIR, "data", "parsed_output")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    manifest_by_doi = {entry["doi"]: entry for entry in manifest}

    json_files = sorted(fn for fn in os.listdir(out_dir) if fn.endswith(".json"))
    if not json_files:
        print("Error: No JSON files found in data/parsed_output", file=sys.stderr)
        return 1

    for filename in json_files:
        report = validate_parsed_file(
            os.path.join(out_dir, filename),
            manifest_by_doi=manifest_by_doi,
            pdf_dir=pdf_dir,
        )
        print(
            f"[PASS] {report['file']}: {report['chunks']} chunks | "
            f"span_accuracy={report['span_accuracy']:.2%} "
            f"({report['exact_matches']}/{report['chunks']}) | sha256=OK"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
