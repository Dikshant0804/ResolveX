"""
Document Processing Module
Extracts text from PDFs using PyMuPDF and chunks into semantic units.
"""

import os
import re
from typing import List, Dict, Tuple
import fitz  # PyMuPDF


class DocumentChunk:
    """Represents a semantic chunk of text with metadata."""

    def __init__(self, text: str, source: str, page: int, chunk_id: int):
        self.text = text
        self.source = source
        self.page = page
        self.chunk_id = chunk_id
        self.metadata = {
            "source": source,
            "page": page,
            "chunk_id": chunk_id,
            "length": len(text)
        }

    def __repr__(self):
        return f"<Chunk {self.chunk_id}: {len(self.text)} chars, page {self.page}>"


class DocumentProcessor:
    """
    Processes PDF documents and extracts semantically meaningful chunks.
    """

    def __init__(self, chunk_size: int = 500, overlap: int = 100):
        """
        Initialize document processor.

        Args:
            chunk_size: Target characters per chunk
            overlap: Overlap between consecutive chunks (for context preservation)
        """
        self.chunk_size = chunk_size
        self.overlap = overlap

    def extract_pdf(self, pdf_path: str) -> Dict[str, str]:
        """
        Extract text from PDF using PyMuPDF.

        Args:
            pdf_path: Path to PDF file

        Returns:
            Dictionary with page_num as key, text as value
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        pages_text = {}
        try:
            with fitz.open(pdf_path) as doc:
                for page_num, page in enumerate(doc, 1):
                    text = page.get_text()
                    # Clean up text: remove excessive whitespace
                    text = re.sub(r'\n\s*\n', '\n', text)  # Remove multiple newlines
                    text = re.sub(r' +', ' ', text)  # Normalize spaces
                    pages_text[page_num] = text.strip()
        except Exception as e:
            raise RuntimeError(f"Error extracting PDF {pdf_path}: {str(e)}")

        return pages_text

    def chunk_by_sentences(self, text: str, source: str, page: int) -> List[DocumentChunk]:
        """
        Split text into chunks at sentence boundaries.
        Respects semantic units better than fixed-size chunking.

        Args:
            text: Text to chunk
            source: Document source/name
            page: Page number

        Returns:
            List of DocumentChunk objects
        """
        # Split by sentence boundaries (periods followed by space and capital letter)
        sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)

        chunks = []
        current_chunk = ""
        chunk_id = 0

        for sentence in sentences:
            # If adding sentence exceeds chunk_size, save current chunk and start new
            if len(current_chunk) + len(sentence) > self.chunk_size and current_chunk:
                chunks.append(
                    DocumentChunk(
                        text=current_chunk.strip(),
                        source=source,
                        page=page,
                        chunk_id=chunk_id
                    )
                )
                # Start new chunk with overlap from previous
                current_chunk = current_chunk[-self.overlap:] + " " + sentence
                chunk_id += 1
            else:
                current_chunk += " " + sentence if current_chunk else sentence

        # Add final chunk
        if current_chunk.strip():
            chunks.append(
                DocumentChunk(
                    text=current_chunk.strip(),
                    source=source,
                    page=page,
                    chunk_id=chunk_id
                )
            )

        return chunks

    def process_pdf(self, pdf_path: str) -> List[DocumentChunk]:
        """
        End-to-end PDF processing: extract and chunk.

        Args:
            pdf_path: Path to PDF file

        Returns:
            List of DocumentChunk objects
        """
        # Extract text from all pages
        pages_text = self.extract_pdf(pdf_path)

        # Chunk each page
        all_chunks = []
        source = os.path.basename(pdf_path)

        for page_num, text in pages_text.items():
            chunks = self.chunk_by_sentences(text, source, page_num)
            all_chunks.extend(chunks)

        return all_chunks

    def chunk_markdown(self, md_text: str, source: str = "markdown") -> List[DocumentChunk]:
        """
        Chunk markdown text by sections and subsections.
        Better for structured documents like policies.

        Args:
            md_text: Markdown text
            source: Source name

        Returns:
            List of DocumentChunk objects
        """
        chunks = []
        chunk_id = 0

        # Split by headers (# and ##)
        sections = re.split(r'\n(#{1,2}\s+.+)\n', md_text)

        current_chunk = ""
        for section in sections:
            if section.startswith('#'):
                # This is a header
                if current_chunk.strip():
                    chunks.append(
                        DocumentChunk(
                            text=current_chunk.strip(),
                            source=source,
                            page=1,
                            chunk_id=chunk_id
                        )
                    )
                    chunk_id += 1
                current_chunk = section
            else:
                current_chunk += "\n" + section

        # Add final chunk
        if current_chunk.strip():
            chunks.append(
                DocumentChunk(
                    text=current_chunk.strip(),
                    source=source,
                    page=1,
                    chunk_id=chunk_id
                )
            )

        return chunks


# Example usage
if __name__ == "__main__":
    processor = DocumentProcessor(chunk_size=500, overlap=100)

    # Process markdown policy
    policy_text = """
    # Return Policy

    ## Electronics (14 days)
    Electronics can be returned within 14 days of delivery.
    Items must be in original condition with all accessories.

    ## Clothing (30 days)
    Clothing items can be returned within 30 days.
    Tags must be intact and unworn.
    """

    chunks = processor.chunk_markdown(policy_text, "policy.md")
    for chunk in chunks:
        print(f"{chunk} -> {chunk.text[:50]}...")
