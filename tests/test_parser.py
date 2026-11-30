import json
import os
import tempfile
import unittest

import pymupdf as fitz

from ingestion.parser import PDFParser, compute_sha256


class TestPDFParser(unittest.TestCase):
    def setUp(self):
        self.temp_pdf_fd, self.temp_pdf_path = tempfile.mkstemp(suffix=".pdf")
        os.close(self.temp_pdf_fd)

        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((50, 72), "Abstract\nThis is a test abstract for rheumatoid arthritis phytochemical modulation.")
        page = doc.new_page()
        page.insert_text((50, 72), "Methods\nWe evaluated curcumin at 50 mg/kg against NF-kappaB signaling.")
        doc.save(self.temp_pdf_path)
        doc.close()

    def tearDown(self):
        if os.path.exists(self.temp_pdf_path):
            os.remove(self.temp_pdf_path)

    def test_sha256(self):
        sha = compute_sha256(self.temp_pdf_path)
        self.assertEqual(len(sha), 64)
        self.assertEqual(sha, compute_sha256(self.temp_pdf_path))

    def test_parser_chunks_and_exact_spans(self):
        doi = "10.1038/example.doi"
        title = "Test Paper Title"
        with PDFParser(self.temp_pdf_path, doi, title) as parser:
            full_text = parser.extract_full_text()
            chunks = parser.parse_chunks()

        self.assertGreater(len(chunks), 0)
        self.assertEqual(chunks[0]["doi"], doi)
        self.assertEqual(chunks[0]["title"], title)
        self.assertEqual(chunks[0]["section_title"], "Abstract")
        self.assertEqual(chunks[-1]["section_title"], "Methods")

        seen_ids = set()
        for c in chunks:
            self.assertEqual(len(c["chunk_id"]), 64)
            self.assertNotIn(c["chunk_id"], seen_ids)
            seen_ids.add(c["chunk_id"])
            self.assertEqual(full_text[c["char_start"] : c["char_end"]], c["text"])

    def test_pilot_corpus_span_parity_and_manifest(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        manifest_path = os.path.join(root, "doi_manifest.json")
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        for entry in manifest:
            pdf_path = os.path.join(root, "data", "pilot_papers", entry["filename"])
            if not os.path.exists(pdf_path):
                continue
            if entry.get("file_sha256"):
                self.assertEqual(compute_sha256(pdf_path), entry["file_sha256"])

            with PDFParser(pdf_path, entry["doi"], entry["title"]) as parser:
                full_text = parser.extract_full_text()
                chunks = parser.parse_chunks()

            self.assertGreater(len(chunks), 0)
            exact = sum(1 for c in chunks if full_text[c["char_start"] : c["char_end"]] == c["text"])
            self.assertGreaterEqual(exact / len(chunks), 0.99)
            self.assertEqual(exact, len(chunks))


if __name__ == "__main__":
    unittest.main()
