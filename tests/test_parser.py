import unittest
import os
import json
import tempfile
import fitz  # PyMuPDF
from ingestion.parser import PDFParser, compute_sha256

class TestPDFParser(unittest.TestCase):
    def setUp(self):
        # Create a temporary PDF file for testing
        self.temp_pdf_fd, self.temp_pdf_path = tempfile.mkstemp(suffix=".pdf")
        os.close(self.temp_pdf_fd)

        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((50, 72), "Abstract\nThis is a test abstract for protein folding simulation.")
        page = doc.new_page()
        page.insert_text((50, 72), "Methods\nWe used AlphaFold to predict structures with high fidelity.")
        doc.save(self.temp_pdf_path)
        doc.close()

    def tearDown(self):
        if os.path.exists(self.temp_pdf_path):
            os.remove(self.temp_pdf_path)

    def test_sha256(self):
        sha = compute_sha256(self.temp_pdf_path)
        self.assertEqual(len(sha), 64)

    def test_parser_chunks(self):
        doi = "10.1038/example.doi"
        title = "Test Paper Title"
        parser = PDFParser(self.temp_pdf_path, doi, title)
        chunks = parser.parse_chunks()

        self.assertGreater(len(chunks), 0)
        self.assertEqual(chunks[0]["doi"], doi)
        self.assertEqual(chunks[0]["title"], title)
        self.assertIn("char_start", chunks[0])
        self.assertIn("char_end", chunks[0])

if __name__ == "__main__":
    unittest.main()
