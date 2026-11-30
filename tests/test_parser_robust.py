import os
import tempfile
import unittest

import pymupdf as fitz

from contracts import (
    EvidenceRecord,
    ExtractedRow,
    PassageChunk,
    Verdict,
    get_mock_fixtures,
)
from ingestion import PDFParser, load_paper_bundle, parse_single_pdf


class TestPDFParserRobust(unittest.TestCase):
    def setUp(self):
        self.temp_files = []

    def tearDown(self):
        for p in self.temp_files:
            if os.path.exists(p):
                os.remove(p)

    def _make_pdf(self, build_fn) -> str:
        fd, path = tempfile.mkstemp(suffix=".pdf")
        os.close(fd)
        self.temp_files.append(path)
        doc = fitz.open()
        build_fn(doc)
        doc.save(path)
        doc.close()
        return path

    def test_section_inference_and_false_positive_rejection(self):
        path = self._make_pdf(lambda d: d.new_page().insert_text((50, 72), "Abstract\nBody text."))
        with PDFParser(path, "10.1234/test", "Test Paper") as parser:
            self.assertEqual(parser.infer_section("ABSTRACT\nIntroduction text"), "ABSTRACT")
            self.assertEqual(parser.infer_section("1\nIntroduction"), "1 Introduction")
            self.assertEqual(parser.infer_section("2.1. Experimental Methods"), "2.1. Experimental Methods")
            self.assertEqual(parser.infer_section("Random body text here."), "Body Section")
            self.assertEqual(parser.infer_section("<EOS>"), "Body Section")
            self.assertEqual(parser.infer_section("BLEU"), "Body Section")
            self.assertEqual(
                parser.infer_section("Despite being new, this method has shown promising results."),
                "Body Section",
            )

    def test_stateful_section_propagation(self):
        def build(doc):
            p = doc.new_page()
            p.insert_text((50, 80), "1. Introduction")
            p.insert_text((50, 110), "Rheumatoid arthritis is a chronic autoimmune disorder affecting joints.")
            p.insert_text((50, 150), "2. Results")
            p.insert_text((50, 180), "Curcumin downregulated NF-kappaB and COX-2 expression at 20 uM.")

        path = self._make_pdf(build)
        with PDFParser(path, "10.1234/sec", "Section Test") as parser:
            chunks = parser.parse_chunks()

        intro_chunks = [c for c in chunks if "autoimmune" in c["text"]]
        results_chunks = [c for c in chunks if "Curcumin" in c["text"]]
        self.assertEqual(len(intro_chunks), 1)
        self.assertEqual(intro_chunks[0]["section_title"], "1. Introduction")
        self.assertEqual(len(results_chunks), 1)
        self.assertEqual(results_chunks[0]["section_title"], "2. Results")

    def test_table_detection_precision(self):
        path = self._make_pdf(lambda d: d.new_page().insert_text((50, 72), "Dummy"))
        with PDFParser(path, "10.1234/tbl", "Table Test") as parser:
            self.assertTrue(parser.detect_table("Table 1: IC50 results\nCurcumin | 12.5 uM | 85%"))
            self.assertTrue(parser.detect_table("Compound | Dose | Inhibition\nTriptolide | 10 nM | 92%"))
            self.assertFalse(parser.detect_table("This is standard prose with minimal numbers."))
            self.assertFalse(parser.detect_table("arXiv:1706.03762v7 [cs.CL] 2 Aug 2023"))
            self.assertFalse(parser.detect_table("As noted in Table 1, inhibition rises at 50 mg/kg."))
            self.assertFalse(parser.detect_table("PE(pos,2i+1) = cos(pos/100002i/dmodel)"))

    def test_two_column_reading_order_captions_and_footnotes(self):
        """Charter W7-9 stress test: two-column ordering, captions, footnotes, and zero overlaps."""
        def build(doc):
            p = doc.new_page(width=600, height=800)
            p.insert_text((50, 60), "Running Header Title", fontsize=9)
            p.insert_text((50, 110), "Left column first paragraph on\nsynovial inflammation.", fontsize=10)
            p.insert_text((320, 110), "Right column first paragraph on\nJAK1/STAT3 blockade.", fontsize=10)
            p.insert_text((50, 170), "Left column second paragraph on\nCOX-2 assays.", fontsize=10)
            p.insert_text((320, 170), "Right column second paragraph on\n5-LOX modulation.", fontsize=10)
            p.insert_text((50, 300), "Figure 1: Dose-response curve across concentrations.", fontsize=9)
            p.insert_text((50, 720), "* Corresponding author: n.arpan@iitg.ac.in", fontsize=8)
            p.insert_text((295, 770), "1", fontsize=9)

            p2 = doc.new_page(width=600, height=800)
            p2.insert_text((50, 60), "Running Header Title", fontsize=9)
            p2.insert_text((50, 110), "Page two continuation of Methods.", fontsize=10)
            p2.insert_text((295, 770), "2", fontsize=9)

        path = self._make_pdf(build)
        with PDFParser(path, "10.1234/twocol", "TwoCol Stress") as parser:
            full_text = parser.extract_full_text()
            chunks = parser.parse_chunks()

        # Verify left column precedes right column in output order
        texts = [c["text"] for c in chunks]
        joined = "\n".join(texts)
        self.assertLess(joined.index("Left column second"), joined.index("Right column first"))
        self.assertNotIn("Running Header Title", joined)

        # Verify caption and footnote metadata tagging
        cap_chunks = [c for c in chunks if c["metadata"].get("is_caption")]
        foot_chunks = [c for c in chunks if c["metadata"].get("is_footnote")]
        self.assertEqual(len(cap_chunks), 1)
        self.assertIn("Figure 1:", cap_chunks[0]["text"])
        self.assertEqual(len(foot_chunks), 1)
        self.assertIn("Corresponding author", foot_chunks[0]["text"])

        # Verify 100% span parity, monotonic non-overlapping offsets, and Week-1 contract compatibility
        prev_end = -1
        for c in chunks:
            self.assertEqual(full_text[c["char_start"] : c["char_end"]], c["text"])
            self.assertGreaterEqual(c["char_start"], prev_end)
            prev_end = c["char_end"]
            pc = PassageChunk.from_parser_dict(c)
            self.assertEqual(pc.span, (c["char_start"], c["char_end"]))

    def test_duplicate_blocks_no_span_collision(self):
        def build(doc):
            p1 = doc.new_page(width=600, height=800)
            p1.insert_text((50, 120), "Repeated biological assay observation.")
            p1.insert_text((50, 220), "Figure 1: Intermediate caption separator.")
            p1.insert_text((50, 320), "Repeated biological assay observation.")
            p2 = doc.new_page(width=600, height=800)
            p2.insert_text((50, 120), "Repeated biological assay observation.")

        path = self._make_pdf(build)
        with PDFParser(path, "10.1234/dup", "Duplicate Text") as parser:
            full_text = parser.extract_full_text()
            chunks = parser.parse_chunks()

        self.assertEqual(len(chunks), 4)
        self.assertEqual(len({c["chunk_id"] for c in chunks}), 4)
        for i in range(1, len(chunks)):
            self.assertLess(chunks[i - 1]["char_end"], chunks[i]["char_start"])
        for c in chunks:
            self.assertEqual(full_text[c["char_start"] : c["char_end"]], c["text"])

    def test_bold_legend_sentence_rejected_as_heading(self):
        path = self._make_pdf(lambda d: d.new_page().insert_text((50, 72), "Dummy"))
        with PDFParser(path, "10.1234/legend", "Legend Guard") as parser:
            self.assertEqual(
                parser.infer_section(
                    "The metabolites obtained from curcumin",
                    font_size=12.5,
                    is_bold=True,
                    body_font_size=10.0,
                    page_num=2,
                ),
                "Body Section",
            )
            self.assertEqual(
                parser.infer_section(
                    "Materials and Methods",
                    font_size=12.5,
                    is_bold=True,
                    body_font_size=10.0,
                    page_num=2,
                ),
                "Materials and Methods",
            )

    def test_oversized_block_splitting_and_table_grouping(self):
        def build(doc):
            p = doc.new_page(width=600, height=800)
            p.insert_text((50, 60), "References", fontsize=12)
            # Multi-line oversized block (> 250 chars when max_chunk_chars=200)
            lines = [f"[{i}] Reference citation curcumin rheumatoid arthritis assay {i}." for i in range(1, 9)]
            p.insert_text((50, 95), "\n".join(lines), fontsize=9)

            p2 = doc.new_page(width=600, height=800)
            p2.insert_text((50, 80), "Compound | Dose | Inhibition\nCurcumin | 20 uM | 78%", fontsize=9)
            p2.insert_text((50, 130), "Triptolide | 10 nM | 91%\nBerberine | 50 uM | 65%", fontsize=9)

        path = self._make_pdf(build)
        with PDFParser(path, "10.1234/split", "Split & Table Group", max_chunk_chars=200) as parser:
            full_text = parser.extract_full_text()
            chunks = parser.parse_chunks()

        ref_chunks = [c for c in chunks if c["metadata"]["page_number"] == 1]
        self.assertGreater(len(ref_chunks), 1)
        for c in chunks:
            self.assertLessEqual(len(c["text"]), 200)
            self.assertEqual(full_text[c["char_start"] : c["char_end"]], c["text"])

        tbl_chunks = [c for c in chunks if c["metadata"]["page_number"] == 2 and c["metadata"]["is_table"]]
        self.assertEqual(len(tbl_chunks), 1)
        self.assertIn("Curcumin", tbl_chunks[0]["text"])
        self.assertIn("Berberine", tbl_chunks[0]["text"])

    def test_contracts_validators_and_mock_fixtures(self):
        fixtures = get_mock_fixtures()
        self.assertIsInstance(fixtures["passage_chunk"], PassageChunk)
        self.assertIsInstance(fixtures["extracted_row"], ExtractedRow)
        self.assertIsInstance(fixtures["verdict"], Verdict)
        self.assertIsInstance(fixtures["evidence_record"], EvidenceRecord)

        # Invalid chunk_id, empty text, inverted span, and bad sha256 must raise
        with self.assertRaises(Exception):
            PassageChunk(
                chunk_id="short",
                paper_id="10.1/test",
                section="Results",
                text="Valid text",
                span=(0, 10),
            )
        with self.assertRaises(Exception):
            PassageChunk(
                chunk_id="a" * 64,
                paper_id="10.1/test",
                section="Results",
                text="   ",
                span=(0, 3),
            )
        with self.assertRaises(Exception):
            PassageChunk(
                chunk_id="a" * 64,
                paper_id="10.1/test",
                section="Results",
                text="Valid text",
                span=(10, 5),
            )
        with self.assertRaises(Exception):
            EvidenceRecord(row=fixtures["extracted_row"], flags=[], sha256="bad")

    def test_raw_text_bundle_export_without_pymupdf(self):
        path = self._make_pdf(lambda d: d.new_page().insert_text((50, 72), "Abstract\nCurcumin inhibited COX-2."))
        out_dir = tempfile.mkdtemp(prefix="cp00015_bundle_")
        try:
            out_json = os.path.join(out_dir, "sample_chunks.json")
            parse_single_pdf(path, "10.1234/bundle", "Bundle Test", out_json)
            data, raw_text = load_paper_bundle(out_json)
            self.assertTrue(os.path.exists(os.path.join(out_dir, data["raw_text_file"])))
            self.assertGreater(len(data["chunks"]), 0)
            for c in data["chunks"]:
                self.assertEqual(raw_text[c["char_start"] : c["char_end"]], c["text"])
        finally:
            for fn in os.listdir(out_dir):
                os.remove(os.path.join(out_dir, fn))
            os.rmdir(out_dir)


if __name__ == "__main__":
    unittest.main()
