import unittest
import os
import tempfile
import fitz
from ingestion.parser import PDFParser, compute_sha256

class TestPDFParserRobust(unittest.TestCase):
    def setUp(self):
        self.temp_pdf_fd, self.temp_pdf_path = tempfile.mkstemp(suffix=".pdf")
        os.close(self.temp_pdf_fd)

        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((50, 72), "Abstract\nThis is a rigorous test abstract.")
        doc.save(self.temp_pdf_path)
        doc.close()

    def tearDown(self):
        if os.path.exists(self.temp_pdf_path):
            os.remove(self.temp_pdf_path)

    def test_section_inference(self):
        parser = PDFParser(self.temp_pdf_path, "10.1234/test", "Test Paper")
        self.assertEqual(parser.infer_section("ABSTRACT\nIntroduction text"), "ABSTRACT")
        self.assertEqual(parser.infer_section("Random body text here."), "Body Section")

    def test_table_detection(self):
        parser = PDFParser(self.temp_pdf_path, "10.1234/test", "Test Paper")
        self.assertTrue(parser.detect_table("Table 1: Results breakdown 123456 | + - ="))
        self.assertFalse(parser.detect_table("This is standard prose with minimal numbers."))

if __name__ == "__main__":
    unittest.main()
