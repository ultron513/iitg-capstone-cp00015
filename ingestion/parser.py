"""
CP00015 Track A1: Corpus Lead — PDF Ingestion, Section-Aware Chunker & SHA-256 Registry.

Extracts column-ordered, section-aware PassageChunk records from scientific PDFs
with exact verbatim character offsets (char_start, char_end) against canonical raw text,
PyMuPDF table/caption/footnote classification, and cryptographic SHA-256 provenance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import statistics
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

try:
    import pymupdf as fitz
except ImportError:  # pragma: no cover
    try:
        import fitz  # type: ignore
    except ImportError:
        print("Error: PyMuPDF (pymupdf) is not installed. Run: pip install PyMuPDF", file=sys.stderr)
        sys.exit(1)


_SECTION_KEYWORDS = (
    "abstract",
    "introduction",
    "background",
    "related work",
    "materials and methods",
    "methods",
    "methodology",
    "experimental",
    "results and discussion",
    "results",
    "discussion",
    "conclusions",
    "conclusion",
    "acknowledgements",
    "acknowledgments",
    "references",
    "bibliography",
    "appendix",
    "supplementary",
)

_SECTION_KEYWORD_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+|[IVXLC]+\.\s+)?(?:"
    + "|".join(re.escape(k) for k in _SECTION_KEYWORDS)
    + r")(?:\s*[:.\-])?$",
    re.IGNORECASE,
)

_NUMBERED_HEADING_RE = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?|[IVXLC]+\.)\s+[A-Z][A-Za-z0-9\s,\-:()/]{2,85}$"
)

_TABLE_CAPTION_RE = re.compile(r"^\s*Table\s+(?:\d+|[IVX]+)\s*[:.\-\s]", re.IGNORECASE)
_FIGURE_CAPTION_RE = re.compile(r"^\s*(?:Figure|Fig\.)\s+(?:\d+|[IVX]+)\s*[:.\-\s]", re.IGNORECASE)
_PAGE_NUMBER_RE = re.compile(
    r"^\s*(?:(?:page\s+)?\d{1,3}(?:\s*(?:/|of)\s*\d{1,3})?|[ivxlc]{1,5})\s*$",
    re.IGNORECASE,
)
_ARXIV_STAMP_RE = re.compile(r"^\s*arXiv:\d{4}\.\d+(?:v\d+)?\s", re.IGNORECASE)
_FOOTNOTE_START_RE = re.compile(r"^(?:[*†‡§#]|\d{1,2})\s+[A-Za-z]")
_MATH_NOISE_RE = re.compile(r"[=∈→←∑∏≤≥≈≠±]|^<[^>]+>$")
_STANDALONE_SEC_NUM_RE = re.compile(r"^(?:\d+(?:\.\d+)*\.?|[IVXLC]+\.?)$")
_AUTHOR_OR_AFFIL_RE = re.compile(
    r"[∗*†‡§@]|(?:university|institute|research|google|stanford|facebook|department|gmail\.com)",
    re.IGNORECASE,
)
_SENTENCE_STARTER_RE = re.compile(r"^(?:the|a|an|this|these|those|in|as|for|we|our|to|of)\s+", re.IGNORECASE)


def compute_sha256(file_path: str) -> str:
    """Compute the SHA-256 hex digest of a file using streaming reads."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(65536), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


@dataclass
class _RawBlock:
    page_num: int
    column: int  # 0=full-width/top, 1=left, 2=right, 3=full-width/bottom
    text: str
    bbox: List[float]
    font_size: float
    is_bold: bool
    is_table_region: bool
    char_start: int = 0
    char_end: int = 0


def _bbox_intersection_ratio(inner: List[float], outer: Tuple[float, float, float, float]) -> float:
    ix0 = max(inner[0], outer[0])
    iy0 = max(inner[1], outer[1])
    ix1 = min(inner[2], outer[2])
    iy1 = min(inner[3], outer[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter_area = (ix1 - ix0) * (iy1 - iy0)
    inner_area = max(1e-6, (inner[2] - inner[0]) * (inner[3] - inner[1]))
    return inter_area / inner_area


class PDFParser:
    """Section-aware, column-ordered PyMuPDF parser with exact character-span provenance."""

    def __init__(self, pdf_path: str, doi: str, title: str, max_chunk_chars: int = 1200):
        self.pdf_path = pdf_path
        self.doi = doi
        self.title = title
        self.max_chunk_chars = max_chunk_chars
        self.doc = fitz.open(pdf_path)
        self._closed = False
        self._ordered_blocks: Optional[List[_RawBlock]] = None
        self._full_text: Optional[str] = None
        self._body_font_size: float = 10.0

    def __enter__(self) -> "PDFParser":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying PyMuPDF document handle."""
        if not self._closed and self.doc is not None:
            self.doc.close()
            self._closed = True

    def _extract_page_table_bboxes(self, page: Any) -> List[Tuple[float, float, float, float]]:
        """Detect structural table bounding boxes via PyMuPDF's table finder."""
        try:
            finder = page.find_tables()
            return [tuple(t.bbox) for t in getattr(finder, "tables", [])]
        except Exception:
            return []

    def _extract_page_raw_blocks(self, page: Any, page_num: int) -> List[_RawBlock]:
        """Extract text blocks with font metadata, splitting accidental cross-column merges."""
        page_dict = page.get_text("dict", flags=fitz.TEXTFLAGS_TEXT)
        page_width = float(page.rect.width) if page.rect.width else 600.0
        table_bboxes = self._extract_page_table_bboxes(page)
        mid_x = page_width * 0.5

        raw_blocks: List[_RawBlock] = []
        for block in page_dict.get("blocks", []):
            if block.get("type", 0) != 0:
                continue
            lines = block.get("lines", [])
            if not lines:
                continue

            block_bbox = list(block["bbox"])
            in_table_region = any(_bbox_intersection_ratio(block_bbox, tb) > 0.35 for tb in table_bboxes)

            # Split any single line whose spans jump across a wide column gutter, then group by side
            exploded_lines: List[Dict[str, Any]] = []
            if not in_table_region:
                for line in lines:
                    spans = line.get("spans", [])
                    if len(spans) > 1:
                        cur_spans = [spans[0]]
                        for sp in spans[1:]:
                            prev_sp = cur_spans[-1]
                            gap = sp["bbox"][0] - prev_sp["bbox"][2]
                            crosses_mid = prev_sp["bbox"][2] <= mid_x + 12 and sp["bbox"][0] >= mid_x - 12
                            if gap >= 18 and crosses_mid:
                                exploded_lines.append(
                                    {
                                        "bbox": [
                                            min(s["bbox"][0] for s in cur_spans),
                                            min(s["bbox"][1] for s in cur_spans),
                                            max(s["bbox"][2] for s in cur_spans),
                                            max(s["bbox"][3] for s in cur_spans),
                                        ],
                                        "spans": cur_spans,
                                    }
                                )
                                cur_spans = [sp]
                            else:
                                cur_spans.append(sp)
                        exploded_lines.append(
                            {
                                "bbox": [
                                    min(s["bbox"][0] for s in cur_spans),
                                    min(s["bbox"][1] for s in cur_spans),
                                    max(s["bbox"][2] for s in cur_spans),
                                    max(s["bbox"][3] for s in cur_spans),
                                ],
                                "spans": cur_spans,
                            }
                        )
                    else:
                        exploded_lines.append(line)
            else:
                exploded_lines = lines

            sub_groups: List[List[Dict[str, Any]]] = [[]]
            if not in_table_region:
                for line in exploded_lines:
                    lb = line["bbox"]
                    line_side = (
                        "left" if lb[2] <= mid_x + 12 else ("right" if lb[0] >= mid_x - 12 else "wide")
                    )
                    if sub_groups[-1]:
                        prev_lb = sub_groups[-1][-1]["bbox"]
                        prev_side = (
                            "left"
                            if prev_lb[2] <= mid_x + 12
                            else ("right" if prev_lb[0] >= mid_x - 12 else "wide")
                        )
                        if line_side != "wide" and prev_side != "wide" and line_side != prev_side:
                            sub_groups.append([])
                    sub_groups[-1].append(line)
            else:
                sub_groups = [lines]

            for group in sub_groups:
                if not group:
                    continue
                line_texts: List[str] = []
                font_sizes: List[float] = []
                bold_chars = 0
                total_chars = 0
                x0 = min(l["bbox"][0] for l in group)
                y0 = min(l["bbox"][1] for l in group)
                x1 = max(l["bbox"][2] for l in group)
                y1 = max(l["bbox"][3] for l in group)

                for line in group:
                    spans = line.get("spans", [])
                    l_text = "".join(s.get("text", "") for s in spans)
                    if l_text.strip():
                        line_texts.append(l_text.rstrip())
                    for s in spans:
                        st = s.get("text", "").strip()
                        if not st:
                            continue
                        n = len(st)
                        total_chars += n
                        font_sizes.append(float(s.get("size", 10.0)))
                        flags = int(s.get("flags", 0))
                        font_name = str(s.get("font", "")).lower()
                        if (flags & 16) or "bold" in font_name or "medi" in font_name:
                            bold_chars += n

                text = "\n".join(line_texts).strip()
                if not text:
                    continue
                avg_size = statistics.median(font_sizes) if font_sizes else 10.0
                is_bold = total_chars > 0 and (bold_chars / total_chars) >= 0.6
                sub_bbox = [x0, y0, x1, y1]
                sub_in_table = in_table_region or any(
                    _bbox_intersection_ratio(sub_bbox, tb) > 0.35 for tb in table_bboxes
                )
                raw_blocks.append(
                    _RawBlock(
                        page_num=page_num,
                        column=0,
                        text=text,
                        bbox=sub_bbox,
                        font_size=avg_size,
                        is_bold=is_bold,
                        is_table_region=sub_in_table,
                    )
                )

        return self._order_page_columns(raw_blocks, page_width)

    def _order_page_columns(self, blocks: List[_RawBlock], page_width: float) -> List[_RawBlock]:
        """Order blocks in true reading order (top spanning -> left col -> right col -> bottom spanning)."""
        if not blocks:
            return []

        mid_x = page_width * 0.5
        left: List[_RawBlock] = []
        right: List[_RawBlock] = []
        wide: List[_RawBlock] = []

        # Partition blocks into strictly disjoint sets (wide vs left vs right)
        for b in blocks:
            if b.bbox[0] < mid_x - 15 and b.bbox[2] > mid_x + 15:
                wide.append(b)
            elif ((b.bbox[0] + b.bbox[2]) * 0.5) <= mid_x:
                left.append(b)
            else:
                right.append(b)

        # Check if left and right blocks actually overlap vertically (true two-column layout)
        has_two_col = False
        if left and right:
            for lb in left:
                for rb in right:
                    if min(lb.bbox[3], rb.bbox[3]) > max(lb.bbox[1], rb.bbox[1]):
                        has_two_col = True
                        break
                if has_two_col:
                    break

        if not has_two_col:
            blocks.sort(key=lambda b: (round(b.bbox[1], 1), round(b.bbox[0], 1)))
            for b in blocks:
                b.column = 0
            return blocks

        col_top = min(min(b.bbox[1] for b in left), min(b.bbox[1] for b in right))
        col_bot = max(max(b.bbox[3] for b in left), max(b.bbox[3] for b in right))

        top_wide: List[_RawBlock] = []
        mid_wide: List[_RawBlock] = []
        bot_wide: List[_RawBlock] = []
        for wb in wide:
            if wb.bbox[3] <= col_top + 5:
                wb.column = 0
                top_wide.append(wb)
            elif wb.bbox[1] >= col_bot - 5:
                wb.column = 3
                bot_wide.append(wb)
            else:
                wb.column = 0
                mid_wide.append(wb)

        for lb in left:
            lb.column = 1
        for rb in right:
            rb.column = 2

        top_wide.sort(key=lambda b: (round(b.bbox[1], 1), round(b.bbox[0], 1)))
        mid_wide.sort(key=lambda b: (round(b.bbox[1], 1), round(b.bbox[0], 1)))
        left.sort(key=lambda b: (round(b.bbox[1], 1), round(b.bbox[0], 1)))
        right.sort(key=lambda b: (round(b.bbox[1], 1), round(b.bbox[0], 1)))
        bot_wide.sort(key=lambda b: (round(b.bbox[1], 1), round(b.bbox[0], 1)))

        return top_wide + mid_wide + left + right + bot_wide

    def _build_canonical_corpus(self) -> None:
        """Extract all ordered blocks once and assemble canonical full_text with exact offsets."""
        if self._ordered_blocks is not None and self._full_text is not None:
            return

        all_blocks: List[_RawBlock] = []
        font_samples: List[float] = []
        for page_num, page in enumerate(self.doc):
            page_blocks = self._extract_page_raw_blocks(page, page_num)
            for b in page_blocks:
                if len(b.text) >= 40:
                    font_samples.append(b.font_size)
                all_blocks.append(b)

        self._body_font_size = statistics.median(font_samples) if font_samples else 10.0

        parts: List[str] = []
        cursor = 0
        for b in all_blocks:
            b.char_start = cursor
            b.char_end = cursor + len(b.text)
            parts.append(b.text)
            cursor = b.char_end + 1  # +1 for '\n' separator

        self._ordered_blocks = all_blocks
        self._full_text = "\n".join(parts)

    def extract_full_text(self) -> str:
        """Return the canonical reading-order raw text of the document."""
        self._build_canonical_corpus()
        assert self._full_text is not None
        return self._full_text

    def _detect_repeated_margin_lines(self) -> set[str]:
        """Identify running headers/footers repeated across multiple pages."""
        self._build_canonical_corpus()
        assert self._ordered_blocks is not None
        margin_pages: Dict[str, set[int]] = {}
        for b in self._ordered_blocks:
            page_h = float(self.doc[b.page_num].rect.height) or 800.0
            in_margin = b.bbox[1] < 0.08 * page_h or b.bbox[3] > 0.92 * page_h
            if in_margin and len(b.text) <= 90:
                norm = " ".join(b.text.split())
                margin_pages.setdefault(norm, set()).add(b.page_num)
        return {txt for txt, pages in margin_pages.items() if len(pages) >= 2}

    def _is_header_or_footer(self, block: _RawBlock, repeated_margins: set[str]) -> bool:
        page_h = float(self.doc[block.page_num].rect.height) or 800.0
        in_margin = block.bbox[1] < 0.08 * page_h or block.bbox[3] > 0.92 * page_h
        if _ARXIV_STAMP_RE.match(block.text):
            return True
        if in_margin and _PAGE_NUMBER_RE.match(block.text):
            return True
        if in_margin and " ".join(block.text.split()) in repeated_margins:
            return True
        return False

    def _is_caption(self, text: str) -> bool:
        return bool(_TABLE_CAPTION_RE.match(text) or _FIGURE_CAPTION_RE.match(text))

    def _is_footnote(self, block: _RawBlock) -> bool:
        page_h = float(self.doc[block.page_num].rect.height) or 800.0
        near_bottom = block.bbox[1] > 0.80 * page_h
        smaller_font = block.font_size <= self._body_font_size * 0.90
        return bool(near_bottom and (smaller_font or _FOOTNOTE_START_RE.match(block.text)))

    def infer_section(
        self,
        text: str,
        font_size: float = 0.0,
        is_bold: bool = False,
        body_font_size: float = 0.0,
        page_num: int = 1,
    ) -> str:
        """Detect whether a block opens a named section heading, else return 'Body Section'."""
        lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
        if not lines:
            return "Body Section"

        candidate = lines[0]
        # Handle PDFs that put the section number on line 1 and the title on line 2 (e.g., "1\nIntroduction")
        if _STANDALONE_SEC_NUM_RE.match(candidate) and len(lines) >= 2 and len(lines[1]) < 90:
            candidate = f"{candidate} {lines[1]}"

        if not candidate or len(candidate) > 100:
            return "Body Section"
        if _MATH_NOISE_RE.search(candidate) or _AUTHOR_OR_AFFIL_RE.search(candidate):
            return "Body Section"
        if self._is_caption(candidate):
            return "Body Section"

        alpha_count = sum(1 for c in candidate if c.isalpha())
        if alpha_count < 3:
            return "Body Section"

        words = candidate.split()
        if len(words) > 10:
            return "Body Section"

        if _SECTION_KEYWORD_RE.match(candidate):
            return candidate

        if _NUMBERED_HEADING_RE.match(candidate) and not candidate.endswith("."):
            return candidate

        # All-caps heading (excluding short acronyms, chart labels with digits/parens, or page-1 title/authors)
        if (
            candidate.isupper()
            and page_num > 0
            and not any(c.isdigit() or c in "()" for c in candidate)
            and (len(words) >= 2 or alpha_count >= 6)
        ):
            return candidate

        # Font-size or bold signal for unnumbered headings (only after page 1 title/author preamble)
        ref_size = body_font_size or self._body_font_size
        if page_num > 0 and font_size > 0 and ref_size > 0:
            if (
                len(words) <= 7
                and (font_size >= ref_size * 1.15 or (is_bold and len(words) <= 6))
                and not candidate.endswith((".", ",", ";", ":"))
                and not _SENTENCE_STARTER_RE.match(candidate)
                and not any(c in "()" for c in candidate)
            ):
                return candidate

        return "Body Section"

    def detect_table(self, text: str, in_table_region: bool = False) -> bool:
        """Detect structural tables and explicit table captions without prose false positives."""
        if in_table_region:
            return True
        if _TABLE_CAPTION_RE.match(text):
            return True
        if _ARXIV_STAMP_RE.match(text):
            return False

        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if len(lines) < 2 and "|" not in text and "\t" not in text:
            return False

        # Multi-column pipe/tab tables
        if sum(1 for ln in lines if "|" in ln or "\t" in ln) >= 2:
            return True

        # Multi-line dense numeric/operator blocks (require >= 2 lines and >= 4 digits)
        digit_count = sum(1 for c in text if c.isdigit())
        sym_count = sum(1 for c in text if c.isdigit() or c in "|+-=")
        if len(lines) >= 2 and len(text) > 20 and digit_count >= 4 and (sym_count / len(text)) > 0.25:
            return True

        return False

    def _make_chunk(
        self,
        page_num: int,
        section_title: str,
        text: str,
        char_start: int,
        char_end: int,
        bbox: List[float],
        is_table: bool,
        is_caption: bool,
        is_footnote: bool,
        full_doc_text: str,
    ) -> Dict[str, Any]:
        """Build a schema-validated PassageChunk dict and strictly verify exact verbatim span."""
        if full_doc_text[char_start:char_end] != text:
            raise ValueError(
                f"Span parity failure on page {page_num + 1} [{char_start}:{char_end}]: "
                f"expected {text[:40]!r}, got {full_doc_text[char_start:char_end][:40]!r}"
            )
        raw_id = f"{self.doi}:{page_num}:{char_start}:{char_end}"
        chunk_id = hashlib.sha256(raw_id.encode("utf-8")).hexdigest()
        return {
            "chunk_id": chunk_id,
            "doi": self.doi,
            "title": self.title,
            "section_title": section_title,
            "text": text,
            "char_start": char_start,
            "char_end": char_end,
            "metadata": {
                "page_number": page_num + 1,
                "bbox": [round(float(x), 2) for x in bbox],
                "is_table": is_table,
                "is_caption": is_caption,
                "is_footnote": is_footnote,
            },
        }

    def _emit_bounded_spans(
        self,
        page_num: int,
        section_title: str,
        char_start: int,
        char_end: int,
        bbox: List[float],
        is_table: bool,
        is_caption: bool,
        is_footnote: bool,
        full_doc_text: str,
    ) -> List[Dict[str, Any]]:
        """Emit one or more chunks bounded by max_chunk_chars while preserving exact spans."""
        span_len = char_end - char_start
        if span_len <= self.max_chunk_chars:
            text = full_doc_text[char_start:char_end]
            return [
                self._make_chunk(
                    page_num=page_num,
                    section_title=section_title,
                    text=text,
                    char_start=char_start,
                    char_end=char_end,
                    bbox=bbox,
                    is_table=is_table,
                    is_caption=is_caption,
                    is_footnote=is_footnote,
                    full_doc_text=full_doc_text,
                )
            ]

        # Split oversized single blocks along line boundaries (fallback to space/hard slice)
        out: List[Dict[str, Any]] = []
        cur = char_start
        while cur < char_end:
            limit = min(char_end, cur + self.max_chunk_chars)
            if limit < char_end:
                nl = full_doc_text.rfind("\n", cur, limit + 1)
                if nl > cur:
                    end = nl
                else:
                    sp = full_doc_text.rfind(" ", cur, limit + 1)
                    end = sp if sp > cur else limit
            else:
                end = char_end

            piece = full_doc_text[cur:end]
            stripped_left = len(piece) - len(piece.lstrip())
            stripped_right = len(piece) - len(piece.rstrip())
            s_start = cur + stripped_left
            s_end = end - stripped_right
            if s_start < s_end:
                out.append(
                    self._make_chunk(
                        page_num=page_num,
                        section_title=section_title,
                        text=full_doc_text[s_start:s_end],
                        char_start=s_start,
                        char_end=s_end,
                        bbox=bbox,
                        is_table=is_table,
                        is_caption=is_caption,
                        is_footnote=is_footnote,
                        full_doc_text=full_doc_text,
                    )
                )
            cur = end + 1 if end < char_end and full_doc_text[end] in ("\n", " ") else end
        return out

    def parse_chunks(self) -> List[Dict[str, Any]]:
        """Parse the PDF into section-aware, column-ordered PassageChunks with 100% span parity."""
        self._build_canonical_corpus()
        assert self._ordered_blocks is not None
        assert self._full_text is not None

        full_doc_text = self._full_text
        repeated_margins = self._detect_repeated_margin_lines()
        chunks: List[Dict[str, Any]] = []

        current_section = "Body Section"
        pending: Optional[Dict[str, Any]] = None

        def flush_pending() -> None:
            nonlocal pending
            if pending is None:
                return
            chunks.extend(
                self._emit_bounded_spans(
                    page_num=pending["page_num"],
                    section_title=pending["section_title"],
                    char_start=pending["char_start"],
                    char_end=pending["char_end"],
                    bbox=pending["bbox"],
                    is_table=pending["is_table"],
                    is_caption=False,
                    is_footnote=False,
                    full_doc_text=full_doc_text,
                )
            )
            pending = None

        for b in self._ordered_blocks:
            if self._is_header_or_footer(b, repeated_margins):
                flush_pending()
                continue

            is_table = self.detect_table(b.text, in_table_region=b.is_table_region)
            is_caption = self._is_caption(b.text)
            is_footnote = (not is_caption) and (not is_table) and self._is_footnote(b)

            # Standalone heading detection (skip tables, captions, footnotes)
            detected_heading = "Body Section"
            if not is_table and not is_caption and not is_footnote:
                detected_heading = self.infer_section(
                    b.text,
                    font_size=b.font_size,
                    is_bold=b.is_bold,
                    body_font_size=self._body_font_size,
                    page_num=b.page_num,
                )

            if detected_heading != "Body Section":
                flush_pending()
                current_section = detected_heading
                if "\n" not in b.text and len(b.text) < 100:
                    pending = {
                        "page_num": b.page_num,
                        "column": b.column,
                        "section_title": current_section,
                        "char_start": b.char_start,
                        "char_end": b.char_end,
                        "bbox": list(b.bbox),
                        "is_table": False,
                    }
                    continue

            if is_caption or is_footnote:
                flush_pending()
                chunks.extend(
                    self._emit_bounded_spans(
                        page_num=b.page_num,
                        section_title=current_section,
                        char_start=b.char_start,
                        char_end=b.char_end,
                        bbox=b.bbox,
                        is_table=is_table,
                        is_caption=is_caption,
                        is_footnote=is_footnote,
                        full_doc_text=full_doc_text,
                    )
                )
                continue

            # Merge strictly contiguous body blocks (or contiguous table rows) within same page, column & section
            can_merge = (
                pending is not None
                and pending["page_num"] == b.page_num
                and pending["column"] == b.column
                and pending["section_title"] == current_section
                and pending["is_table"] == is_table
                and pending["char_end"] + 1 == b.char_start
                and (b.char_end - pending["char_start"]) <= self.max_chunk_chars
            )
            if can_merge:
                assert pending is not None
                pending["char_end"] = b.char_end
                pending["bbox"] = [
                    min(pending["bbox"][0], b.bbox[0]),
                    min(pending["bbox"][1], b.bbox[1]),
                    max(pending["bbox"][2], b.bbox[2]),
                    max(pending["bbox"][3], b.bbox[3]),
                ]
            else:
                flush_pending()
                pending = {
                    "page_num": b.page_num,
                    "column": b.column,
                    "section_title": current_section,
                    "char_start": b.char_start,
                    "char_end": b.char_end,
                    "bbox": list(b.bbox),
                    "is_table": is_table,
                }

        flush_pending()
        return chunks


def _derive_raw_text_path(output_path: str) -> str:
    if output_path.endswith("_chunks.json"):
        return output_path[: -len("_chunks.json")] + "_raw.txt"
    return os.path.splitext(output_path)[0] + "_raw.txt"


def parse_single_pdf(pdf_path: str, doi: str, title: str, output_path: str) -> Dict[str, Any]:
    """Parse one PDF and write both the structured JSON chunks and canonical raw text."""
    with PDFParser(pdf_path, doi, title) as pdf_parser:
        raw_text = pdf_parser.extract_full_text()
        chunks = pdf_parser.parse_chunks()

    out_abs = os.path.abspath(output_path)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)

    raw_text_path = _derive_raw_text_path(out_abs)
    with open(raw_text_path, "w", encoding="utf-8", newline="\n") as rf:
        rf.write(raw_text)
    raw_text_sha256 = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()

    output_data = {
        "doi": doi,
        "title": title,
        "file_sha256": compute_sha256(pdf_path),
        "raw_text_file": os.path.basename(raw_text_path),
        "raw_text_sha256": raw_text_sha256,
        "total_chunks": len(chunks),
        "chunks": chunks,
    }
    with open(out_abs, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    return output_data


def load_paper_bundle(chunks_json_path: str) -> Tuple[Dict[str, Any], str]:
    """Load parsed JSON metadata/chunks plus canonical raw text without requiring PyMuPDF."""
    with open(chunks_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    raw_name = data.get("raw_text_file")
    if raw_name:
        raw_path = os.path.join(os.path.dirname(os.path.abspath(chunks_json_path)), raw_name)
    else:
        raw_path = _derive_raw_text_path(os.path.abspath(chunks_json_path))
    with open(raw_path, "r", encoding="utf-8") as rf:
        raw_text = rf.read()
    return data, raw_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Corpus Lead Parser for CP00015 Track A1")
    parser.add_argument("--pdf", help="Path to input PDF file")
    parser.add_argument("--doi", help="DOI of the paper")
    parser.add_argument("--title", help="Title of the paper")
    parser.add_argument("--output", help="Path to output JSON chunks file")
    parser.add_argument("--manifest", help="Path to doi_manifest.json for batch parsing")
    parser.add_argument("--pdf-dir", default="data/pilot_papers", help="Directory containing PDFs")
    parser.add_argument("--output-dir", default="data/parsed_output", help="Directory for JSON outputs")

    args = parser.parse_args()

    if args.manifest:
        with open(args.manifest, "r", encoding="utf-8") as f:
            manifest = json.load(f)
        for entry in manifest:
            pdf_path = os.path.join(args.pdf_dir, entry["filename"])
            out_name = os.path.splitext(entry["filename"])[0] + "_chunks.json"
            output_path = os.path.join(args.output_dir, out_name)
            if not os.path.exists(pdf_path):
                print(f"Error: PDF file {pdf_path} not found.", file=sys.stderr)
                sys.exit(1)
            res = parse_single_pdf(pdf_path, entry["doi"], entry["title"], output_path)
            print(f"Parsed {pdf_path} -> {res['total_chunks']} chunks -> {output_path}")
        return

    if not (args.pdf and args.doi and args.title and args.output):
        parser.error("Either --manifest or all of --pdf, --doi, --title, --output are required.")

    if not os.path.exists(args.pdf):
        print(f"Error: PDF file {args.pdf} not found.", file=sys.stderr)
        sys.exit(1)

    res = parse_single_pdf(args.pdf, args.doi, args.title, args.output)
    print(f"Successfully parsed {args.pdf} into {res['total_chunks']} chunks. Output saved to {args.output}")


if __name__ == "__main__":
    main()
