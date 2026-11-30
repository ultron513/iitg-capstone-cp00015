import sys
import os
import json
import hashlib
import argparse
from typing import List, Dict, Any

try:
    import fitz  # PyMuPDF
except ImportError:
    print("Error: PyMuPDF (fitz) is not installed. Run: pip install PyMuPDF", file=sys.stderr)
    sys.exit(1)

def compute_sha256(file_path: str) -> str:
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

class PDFParser:
    def __init__(self, pdf_path: str, doi: str, title: str):
        self.pdf_path = pdf_path
        self.doi = doi
        self.title = title
        self.doc = fitz.open(pdf_path)

    def extract_full_text(self) -> str:
        full_text = ""
        for page in self.doc:
            full_text += page.get_text() + "\n"
        return full_text

    def parse_chunks(self) -> List[Dict[str, Any]]:
        chunks = []

        # Pre-extract full text to ensure stable absolute offsets
        full_doc_text = self.extract_full_text()

        for page_num, page in enumerate(self.doc):
            blocks = page.get_text("blocks")  # (x0, y0, x1, y1, text, block_no, block_type)

            for block in blocks:
                if block[6] == 0:  # Text block
                    text_content = block[4].strip()
                    if not text_content:
                        continue

                    # Locate this block text in the full document text for absolute accuracy
                    # We search starting from the end of the last chunk to avoid duplication issues
                    last_end = chunks[-1]["char_end"] if chunks else 0
                    char_start = full_doc_text.find(text_content, last_end)

                    if char_start == -1:
                        # Fallback for search failure
                        char_start = last_end

                    char_end = char_start + len(text_content)

                    # Generate deterministic chunk_id
                    raw_id_string = f"{self.doi}:{page_num}:{char_start}:{char_end}"
                    chunk_id = hashlib.sha256(raw_id_string.encode('utf-8')).hexdigest()

                    chunk = {
                        "chunk_id": chunk_id,
                        "doi": self.doi,
                        "title": self.title,
                        "section_title": self.infer_section(text_content),
                        "text": text_content,
                        "char_start": char_start,
                        "char_end": char_end,
                        "metadata": {
                            "page_number": page_num + 1,
                            "bbox": [block[0], block[1], block[2], block[3]],
                            "is_table": self.detect_table(text_content)
                        }
                    }
                    chunks.append(chunk)

        return chunks

    def infer_section(self, text: str) -> str:
        # Heuristic: If first line is short and looks like a heading
        first_line = text.split('\n')[0].strip()
        keywords = ['abstract', 'introduction', 'methods', 'results', 'discussion', 'reference', 'conclusion', 'background']
        if len(first_line) < 100 and (first_line.isupper() or any(h in first_line.lower() for h in keywords)):
            return first_line
        return "Body Section"

    def detect_table(self, text: str) -> bool:
        # Heuristic: high density of digits/special chars or specific keywords
        digit_count = sum(c.isdigit() or c in '|+-=' for c in text)
        if len(text) > 20 and (digit_count / len(text)) > 0.25:
            return True
        if any(kw in text.lower() for kw in ['table 1', 'table 2', 'table i', 'table ii']):
            return True
        return False

def main():
    parser = argparse.ArgumentParser(description="Corpus Lead Parser for CP00015 Track A1")
    parser.add_argument("--pdf", required=True, help="Path to input PDF file")
    parser.add_argument("--doi", required=True, help="DOI of the paper")
    parser.add_argument("--title", required=True, help="Title of the paper")
    parser.add_argument("--output", required=True, help="Path to output JSON chunks file")

    args = parser.parse_args()

    if not os.path.exists(args.pdf):
        print(f"Error: PDF file {args.pdf} not found.", file=sys.stderr)
        sys.exit(1)

    pdf_parser = PDFParser(args.pdf, args.doi, args.title)
    chunks = pdf_parser.parse_chunks()

    output_data = {
        "doi": args.doi,
        "title": args.title,
        "file_sha256": compute_sha256(args.pdf),
        "total_chunks": len(chunks),
        "chunks": chunks
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)

    print(f"Successfully parsed {args.pdf} into {len(chunks)} chunks. Output saved to {args.output}")

if __name__ == "__main__":
    main()
