"""Document processing service for text extraction."""
import os
from typing import Optional


class DocumentProcessor:
    """Service for extracting text from uploaded documents."""

    def extract_text(self, file_path: str, document_type: str) -> Optional[str]:
        """
        Extract text from a document based on its type.

        Args:
            file_path: Path to the document file
            document_type: Type of document (idf_pdf, transcription_docx, claims_doc)

        Returns:
            Extracted text or None if extraction fails
        """
        if not os.path.exists(file_path):
            return None

        file_ext = os.path.splitext(file_path)[1].lower()

        try:
            if file_ext == ".pdf":
                return self._extract_from_pdf(file_path)
            elif file_ext in [".docx", ".doc"]:
                return self._extract_from_docx(file_path)
            elif file_ext == ".txt":
                return self._extract_from_txt(file_path)
            else:
                return None
        except Exception as e:
            print(f"Error extracting text from {file_path}: {e}")
            return None

    def _extract_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file."""
        try:
            import pdfplumber

            text_parts = []
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)

            return "\n\n".join(text_parts)
        except ImportError:
            # Fallback to PyPDF2
            try:
                from PyPDF2 import PdfReader

                reader = PdfReader(file_path)
                text_parts = []
                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        text_parts.append(text)

                return "\n\n".join(text_parts)
            except ImportError:
                return ""

    def _extract_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file."""
        try:
            from docx import Document

            doc = Document(file_path)
            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
            return "\n\n".join(paragraphs)
        except ImportError:
            return ""

    def _extract_from_txt(self, file_path: str) -> str:
        """Extract text from plain text file."""
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> list:
        """
        Split text into overlapping chunks for embedding.

        Args:
            text: Text to chunk
            chunk_size: Maximum chunk size in characters
            overlap: Overlap between chunks in characters

        Returns:
            List of text chunks
        """
        if not text:
            return []

        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size

            # Try to break at a sentence boundary
            if end < len(text):
                # Look for sentence ending within the last 100 characters
                search_start = max(end - 100, start)
                for boundary in [". ", ".\n", "! ", "? "]:
                    idx = text.rfind(boundary, search_start, end)
                    if idx != -1:
                        end = idx + 1
                        break

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - overlap

        return chunks
