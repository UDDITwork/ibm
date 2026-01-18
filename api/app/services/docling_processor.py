"""Docling-based document processor for high-quality PDF parsing."""
import os
import atexit
import shutil
import tempfile
from typing import List, Optional, Dict, Any
from pathlib import Path

from ..config import get_settings


# Track all temp directories for cleanup on shutdown
_temp_dirs_to_cleanup: List[str] = []


def _cleanup_temp_dirs():
    """Clean up all registered temp directories on shutdown."""
    for path in _temp_dirs_to_cleanup:
        try:
            if os.path.exists(path):
                shutil.rmtree(path)
        except Exception:
            pass
    _temp_dirs_to_cleanup.clear()


# Register cleanup on application shutdown
atexit.register(_cleanup_temp_dirs)


class DoclingProcessor:
    """
    Advanced PDF processor using IBM Docling.

    Features:
    - 97.9% table extraction accuracy
    - Structure preservation (headers, sections)
    - Image/diagram extraction
    - OCR for scanned documents
    - Equation recognition (F1: 0.968)

    NOTE: Each instance tracks its own temp files for cleanup.
    Use the cleanup() method or context manager for proper resource management.
    """

    def __init__(self, vlm_provider: str = "gemini"):
        """
        Initialize Docling processor.

        Args:
            vlm_provider: VLM provider for diagram understanding
        """
        self.settings = get_settings()
        self.vlm_provider = vlm_provider
        self._converter = None
        self._vlm_service = None
        # Track temp directories created by this instance
        self._temp_dirs: List[str] = []

    def _get_converter(self):
        """Get or create Docling document converter."""
        if self._converter is None:
            try:
                from docling.document_converter import DocumentConverter
                from docling.datamodel.pipeline_options import PdfPipelineOptions
                from docling.datamodel.base_models import InputFormat

                # Configure pipeline for best quality
                pipeline_options = PdfPipelineOptions()
                pipeline_options.do_ocr = True
                pipeline_options.do_table_structure = True
                pipeline_options.generate_page_images = True
                pipeline_options.generate_picture_images = True

                self._converter = DocumentConverter(
                    allowed_formats=[InputFormat.PDF, InputFormat.DOCX, InputFormat.IMAGE],
                    format_options={InputFormat.PDF: pipeline_options},
                )
            except ImportError as e:
                raise ImportError(
                    f"Docling package not installed. Install with: pip install docling docling-core. Error: {e}"
                )

        return self._converter

    def _get_vlm_service(self):
        """Get VLM service for diagram processing."""
        if self._vlm_service is None:
            from .vlm_service import get_vlm_service
            self._vlm_service = get_vlm_service(self.vlm_provider)
        return self._vlm_service

    def process_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Process a PDF file and extract structured content.

        Args:
            file_path: Path to the PDF file

        Returns:
            Dictionary with extracted content:
            - text: Full extracted text
            - markdown: Markdown-formatted content
            - tables: List of extracted tables
            - images: List of extracted image paths
            - structure: Document structure metadata
        """
        converter = self._get_converter()

        # Convert document
        result = converter.convert(file_path)

        # Extract components
        extracted = {
            "text": "",
            "markdown": "",
            "tables": [],
            "images": [],
            "structure": {
                "pages": 0,
                "sections": [],
            },
        }

        # Get full text and markdown
        doc = result.document
        extracted["text"] = doc.export_to_text()
        extracted["markdown"] = doc.export_to_markdown()

        # Extract tables
        for table in doc.tables:
            table_data = {
                "content": table.export_to_dataframe().to_dict() if hasattr(table, 'export_to_dataframe') else str(table),
                "page": getattr(table, 'page_no', None),
                "caption": getattr(table, 'caption', None),
            }
            extracted["tables"].append(table_data)

        # Extract images/figures
        if hasattr(doc, 'pictures'):
            image_dir = tempfile.mkdtemp(prefix="docling_images_")
            # Track for cleanup
            self._temp_dirs.append(image_dir)
            _temp_dirs_to_cleanup.append(image_dir)

            for idx, picture in enumerate(doc.pictures):
                if hasattr(picture, 'image'):
                    image_path = os.path.join(image_dir, f"figure_{idx + 1}.png")
                    picture.image.save(image_path)
                    extracted["images"].append({
                        "path": image_path,
                        "page": getattr(picture, 'page_no', None),
                        "caption": getattr(picture, 'caption', None),
                    })

        # Extract structure
        extracted["structure"]["pages"] = len(doc.pages) if hasattr(doc, 'pages') else 0

        return extracted

    async def process_pdf_with_vlm(
        self,
        file_path: str,
        context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Process PDF with VLM enhancement for diagram understanding.

        Args:
            file_path: Path to the PDF file
            context: Optional context (e.g., invention title)

        Returns:
            Extracted content with VLM-enhanced diagram descriptions
        """
        # First, do basic Docling extraction
        extracted = self.process_pdf(file_path)

        # Then, enhance images with VLM descriptions
        if extracted["images"]:
            vlm = self._get_vlm_service()

            for image_info in extracted["images"]:
                # Get VLM description
                description = await vlm.describe_diagram(
                    image_info["path"],
                    context=context,
                )
                image_info["vlm_description"] = description

                # Classify diagram type
                diagram_type = await vlm.classify_diagram_type(image_info["path"])
                image_info["diagram_type"] = diagram_type

                # Extract text from diagram
                diagram_text = await vlm.extract_text_from_diagram(image_info["path"])
                image_info["extracted_text"] = diagram_text

        return extracted

    def extract_patent_sections(self, file_path: str) -> Dict[str, str]:
        """
        Extract patent-specific sections from an IDF PDF.

        Args:
            file_path: Path to the IDF PDF

        Returns:
            Dictionary mapping section names to content
        """
        extracted = self.process_pdf(file_path)
        markdown = extracted["markdown"]

        sections = {
            "title": "",
            "background": "",
            "summary": "",
            "brief_description_drawings": "",
            "detailed_description": "",
            "claims": "",
            "abstract": "",
        }

        # Parse markdown to find sections
        # IDF PDFs typically have section headers
        current_section = None
        current_content = []

        for line in markdown.split("\n"):
            line_lower = line.lower().strip()

            # Detect section headers
            if "background" in line_lower and ("##" in line or "**" in line):
                if current_section:
                    sections[current_section] = "\n".join(current_content)
                current_section = "background"
                current_content = []
            elif "summary" in line_lower and ("##" in line or "**" in line):
                if current_section:
                    sections[current_section] = "\n".join(current_content)
                current_section = "summary"
                current_content = []
            elif "brief description" in line_lower and "drawing" in line_lower:
                if current_section:
                    sections[current_section] = "\n".join(current_content)
                current_section = "brief_description_drawings"
                current_content = []
            elif "detailed description" in line_lower:
                if current_section:
                    sections[current_section] = "\n".join(current_content)
                current_section = "detailed_description"
                current_content = []
            elif "claims" in line_lower and ("##" in line or "**" in line):
                if current_section:
                    sections[current_section] = "\n".join(current_content)
                current_section = "claims"
                current_content = []
            elif "abstract" in line_lower and ("##" in line or "**" in line):
                if current_section:
                    sections[current_section] = "\n".join(current_content)
                current_section = "abstract"
                current_content = []
            elif current_section:
                current_content.append(line)

        # Save last section
        if current_section:
            sections[current_section] = "\n".join(current_content)

        # Try to extract title from beginning
        lines = markdown.split("\n")
        for line in lines[:10]:
            line = line.strip()
            if line and not line.startswith("#") and len(line) > 10:
                # Check if it looks like a title (centered, possibly all caps)
                if line.isupper() or line.istitle():
                    sections["title"] = line
                    break

        return sections

    def extract_claims_structure(self, claims_text: str) -> Dict[str, Any]:
        """
        Parse claims text into structured format.

        Args:
            claims_text: Raw claims text

        Returns:
            Structured claims data with independent and dependent claims
        """
        import re

        claims_data = {
            "title": "",
            "independent_claims": [],
            "dependent_claims": [],
            "all_claims": [],
        }

        # Try to find title (centered, all caps, before "CLAIMS")
        lines = claims_text.split("\n")
        claims_start_idx = 0

        for idx, line in enumerate(lines):
            line_stripped = line.strip()
            if line_stripped.upper() == "CLAIMS":
                claims_start_idx = idx + 1
                break
            elif line_stripped.isupper() and len(line_stripped) > 20:
                claims_data["title"] = line_stripped

        # Parse individual claims
        claims_text_only = "\n".join(lines[claims_start_idx:])

        # Match claim patterns: "1. A method..." or "Claim 1:" etc.
        claim_pattern = r'(?:^|\n)\s*(\d+)\.\s*(.*?)(?=(?:\n\s*\d+\.)|$)'
        matches = re.findall(claim_pattern, claims_text_only, re.DOTALL)

        for match in matches:
            claim_num = int(match[0])
            claim_text = match[1].strip()

            claim_data = {
                "number": claim_num,
                "text": claim_text,
                "is_independent": False,
                "parent_claim": None,
            }

            # Check if dependent (references another claim)
            dep_match = re.search(r'claim\s+(\d+)', claim_text.lower())
            if dep_match:
                claim_data["is_independent"] = False
                claim_data["parent_claim"] = int(dep_match.group(1))
                claims_data["dependent_claims"].append(claim_data)
            else:
                claim_data["is_independent"] = True
                claims_data["independent_claims"].append(claim_data)

            claims_data["all_claims"].append(claim_data)

        return claims_data

    def extract_figures_info(self, markdown: str) -> List[Dict[str, str]]:
        """
        Extract figure references from document.

        Args:
            markdown: Markdown content

        Returns:
            List of figure info dicts
        """
        import re

        figures = []

        # Match patterns like "FIG. 1", "Figure 1", "Fig. 1A"
        fig_pattern = r'(?:FIG(?:URE)?\.?\s*)(\d+[A-Z]?)'
        matches = re.finditer(fig_pattern, markdown, re.IGNORECASE)

        seen = set()
        for match in matches:
            fig_num = match.group(1)
            if fig_num not in seen:
                seen.add(fig_num)

                # Try to find description after figure reference
                start = match.end()
                end = min(start + 200, len(markdown))
                context = markdown[start:end]

                # Get first sentence
                sentence_end = context.find(".")
                if sentence_end > 0:
                    description = context[:sentence_end + 1].strip()
                else:
                    description = ""

                figures.append({
                    "number": fig_num,
                    "reference": match.group(0),
                    "context": description,
                })

        return figures

    def cleanup(self):
        """
        Clean up all temp directories created by this processor.

        Call this when done processing to prevent temp file accumulation.
        """
        for path in self._temp_dirs:
            try:
                if os.path.exists(path):
                    shutil.rmtree(path)
            except Exception:
                pass
        self._temp_dirs.clear()

        # Also remove from global cleanup list
        for path in list(_temp_dirs_to_cleanup):
            if path in self._temp_dirs:
                _temp_dirs_to_cleanup.remove(path)

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup temp files."""
        self.cleanup()
        return False

    def __del__(self):
        """Destructor - cleanup on garbage collection."""
        try:
            self.cleanup()
        except Exception:
            pass


# Singleton instance (use with caution - prefer request-scoped instances)
_docling_processor: Optional[DoclingProcessor] = None


def get_docling_processor(vlm_provider: str = "gemini") -> DoclingProcessor:
    """
    Get or create Docling processor instance.

    WARNING: This returns a singleton. For request-scoped isolation,
    use RequestScopedServices from service_factory.py instead.
    """
    global _docling_processor
    if _docling_processor is None or _docling_processor.vlm_provider != vlm_provider:
        # Cleanup old instance before creating new one
        if _docling_processor is not None:
            _docling_processor.cleanup()
        _docling_processor = DoclingProcessor(vlm_provider=vlm_provider)
    return _docling_processor


def create_docling_processor(vlm_provider: str = "gemini") -> DoclingProcessor:
    """
    Create a NEW Docling processor instance (not singleton).

    Use this for request-scoped processing to ensure isolation.
    Remember to call cleanup() or use as context manager.
    """
    return DoclingProcessor(vlm_provider=vlm_provider)
