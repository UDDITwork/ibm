"""Unified advanced document processor with multiple backend support."""
import os
from typing import List, Optional, Dict, Any, Literal
from enum import Enum

from ..config import get_settings


class ParserBackend(str, Enum):
    """Available parser backends."""
    BASIC = "basic"  # pdfplumber/PyPDF2 (current)
    DOCLING = "docling"  # IBM Docling (best open-source)
    LLAMAPARSE = "llamaparse"  # LlamaParse cloud
    HYBRID = "hybrid"  # Docling + VLM (maximum quality)


class AdvancedDocumentProcessor:
    """
    Unified document processor with multiple backend support.

    Backends:
    - basic: pdfplumber/PyPDF2 (fast, basic quality)
    - docling: IBM Docling (excellent tables, structure)
    - llamaparse: LlamaParse cloud (fast, excellent quality)
    - hybrid: Docling + Gemini VLM (maximum quality for diagrams)
    """

    def __init__(
        self,
        backend: ParserBackend = ParserBackend.HYBRID,
        vlm_provider: str = "gemini",
    ):
        """
        Initialize advanced document processor.

        Args:
            backend: Parser backend to use
            vlm_provider: VLM provider for hybrid mode
        """
        self.backend = backend
        self.vlm_provider = vlm_provider
        self.settings = get_settings()

    async def process_document(
        self,
        file_path: str,
        document_type: str = "idf_pdf",
        context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Process a document using the configured backend.

        Args:
            file_path: Path to the document file
            document_type: Type of document (idf_pdf, claims_doc, transcription_docx)
            context: Optional context (e.g., invention title)

        Returns:
            Unified extraction result
        """
        if self.backend == ParserBackend.BASIC:
            return self._process_basic(file_path, document_type)
        elif self.backend == ParserBackend.DOCLING:
            return self._process_docling(file_path, context)
        elif self.backend == ParserBackend.LLAMAPARSE:
            return await self._process_llamaparse(file_path)
        elif self.backend == ParserBackend.HYBRID:
            return await self._process_hybrid(file_path, context)
        else:
            raise ValueError(f"Unknown backend: {self.backend}")

    def _process_basic(
        self,
        file_path: str,
        document_type: str,
    ) -> Dict[str, Any]:
        """Process using basic pdfplumber/PyPDF2."""
        from .document_processor import DocumentProcessor

        processor = DocumentProcessor()
        text = processor.extract_text(file_path, document_type)

        return {
            "backend": "basic",
            "success": True,
            "text": text or "",
            "markdown": text or "",
            "tables": [],
            "images": [],
            "figures": [],
            "structure": {},
        }

    def _process_docling(
        self,
        file_path: str,
        context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Process using Docling."""
        try:
            from .docling_processor import get_docling_processor

            processor = get_docling_processor(self.vlm_provider)
            result = processor.process_pdf(file_path)

            return {
                "backend": "docling",
                "success": True,
                "text": result.get("text", ""),
                "markdown": result.get("markdown", ""),
                "tables": result.get("tables", []),
                "images": result.get("images", []),
                "figures": processor.extract_figures_info(result.get("markdown", "")),
                "structure": result.get("structure", {}),
            }
        except ImportError as e:
            return {
                "backend": "docling",
                "success": False,
                "error": str(e),
                "text": "",
                "markdown": "",
                "tables": [],
                "images": [],
                "figures": [],
            }

    async def _process_llamaparse(self, file_path: str) -> Dict[str, Any]:
        """Process using LlamaParse."""
        try:
            from .llamaparse_processor import get_llamaparse_processor

            processor = get_llamaparse_processor(
                tier=self.settings.llamaparse_tier
            )
            result = processor.process_pdf_with_patent_prompt(file_path)

            if "error" in result:
                return {
                    "backend": "llamaparse",
                    "success": False,
                    "error": result["error"],
                    "text": "",
                    "markdown": "",
                    "tables": [],
                    "images": [],
                    "figures": [],
                }

            patent_elements = result.get("patent_elements", {})

            return {
                "backend": "llamaparse",
                "success": True,
                "text": result.get("text", ""),
                "markdown": result.get("markdown", ""),
                "tables": result.get("tables", []),
                "images": result.get("images", []),
                "figures": [{"number": f} for f in patent_elements.get("figures", [])],
                "mermaid_diagrams": patent_elements.get("mermaid_diagrams", []),
                "structure": result.get("structure", {}),
                "title": patent_elements.get("title"),
                "claims_section": patent_elements.get("claims_section"),
            }
        except Exception as e:
            return {
                "backend": "llamaparse",
                "success": False,
                "error": str(e),
                "text": "",
                "markdown": "",
                "tables": [],
                "images": [],
                "figures": [],
            }

    async def _process_hybrid(
        self,
        file_path: str,
        context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Process using Docling + VLM hybrid approach."""
        try:
            from .docling_processor import get_docling_processor

            processor = get_docling_processor(self.vlm_provider)

            # Use VLM-enhanced processing
            result = await processor.process_pdf_with_vlm(file_path, context)

            # Extract figures info
            figures = processor.extract_figures_info(result.get("markdown", ""))

            # Merge VLM image descriptions into figures
            for image_info in result.get("images", []):
                fig_num = self._match_image_to_figure(image_info, figures)
                if fig_num:
                    for fig in figures:
                        if fig["number"] == fig_num:
                            fig["vlm_description"] = image_info.get("vlm_description", "")
                            fig["diagram_type"] = image_info.get("diagram_type", "")
                            fig["extracted_text"] = image_info.get("extracted_text", "")

            return {
                "backend": "hybrid",
                "success": True,
                "text": result.get("text", ""),
                "markdown": result.get("markdown", ""),
                "tables": result.get("tables", []),
                "images": result.get("images", []),
                "figures": figures,
                "structure": result.get("structure", {}),
            }
        except ImportError as e:
            # Fallback to basic if Docling not available
            return {
                "backend": "hybrid",
                "success": False,
                "error": f"Hybrid processing unavailable: {str(e)}. Falling back to basic.",
                "fallback": self._process_basic(file_path, "idf_pdf"),
            }

    def _match_image_to_figure(
        self,
        image_info: Dict[str, Any],
        figures: List[Dict[str, Any]],
    ) -> Optional[str]:
        """Try to match an extracted image to a figure number."""
        # Use caption if available
        caption = image_info.get("caption", "")
        if caption:
            import re
            match = re.search(r'FIG(?:URE)?\.?\s*(\d+[A-Z]?)', caption, re.IGNORECASE)
            if match:
                return match.group(1)

        # Use page number to match
        page = image_info.get("page")
        if page is not None:
            for fig in figures:
                # If figure reference appears on same page, likely a match
                # This is a heuristic and may need refinement
                pass

        return None

    async def extract_patent_data(
        self,
        file_path: str,
        document_type: str = "claims_doc",
    ) -> Dict[str, Any]:
        """
        Extract structured patent data from a document.

        Args:
            file_path: Path to the document
            document_type: Type of document

        Returns:
            Structured patent extraction
        """
        # First, process the document
        result = await self.process_document(file_path, document_type)

        if not result.get("success", False):
            return result

        patent_data = {
            "success": True,
            "backend": result.get("backend"),
            "title": None,
            "claims": {
                "independent": [],
                "dependent": [],
            },
            "figures": result.get("figures", []),
            "tables": result.get("tables", []),
            "raw_text": result.get("text", ""),
            "markdown": result.get("markdown", ""),
        }

        # Extract title
        if result.get("title"):
            patent_data["title"] = result["title"]
        else:
            patent_data["title"] = self._extract_title(result.get("text", ""))

        # Extract claims if this is a claims document
        if document_type == "claims_doc" or result.get("claims_section"):
            claims_text = result.get("claims_section") or result.get("text", "")
            claims_data = self._parse_claims(claims_text)
            patent_data["claims"] = claims_data

        return patent_data

    def _extract_title(self, text: str) -> Optional[str]:
        """Extract title from document text."""
        lines = text.split("\n")

        # Look for centered, all-caps title before "CLAIMS"
        for idx, line in enumerate(lines[:30]):
            line = line.strip()

            # Skip empty lines and short lines
            if not line or len(line) < 15:
                continue

            # Check if this looks like a title
            if line.isupper() and "CLAIMS" not in line:
                # Verify it's not a section header
                if line not in ["BACKGROUND", "SUMMARY", "ABSTRACT", "DRAWINGS"]:
                    return line

        return None

    def _parse_claims(self, claims_text: str) -> Dict[str, List[Dict[str, Any]]]:
        """Parse claims into structured format."""
        import re

        claims = {
            "independent": [],
            "dependent": [],
        }

        # Find claim patterns
        claim_pattern = r'(?:^|\n)\s*(\d+)\.\s*(.*?)(?=(?:\n\s*\d+\.)|$)'
        matches = re.findall(claim_pattern, claims_text, re.DOTALL)

        for match in matches:
            claim_num = int(match[0])
            claim_text = match[1].strip()

            claim_data = {
                "number": claim_num,
                "text": claim_text,
            }

            # Check if dependent
            dep_match = re.search(r'claim\s+(\d+)', claim_text.lower())
            if dep_match:
                claim_data["parent_claim"] = int(dep_match.group(1))
                claims["dependent"].append(claim_data)
            else:
                claims["independent"].append(claim_data)

        return claims


# Factory function
def get_advanced_processor(
    backend: str = None,
    vlm_provider: str = None,
) -> AdvancedDocumentProcessor:
    """
    Get an advanced document processor instance.

    Args:
        backend: Parser backend ("basic", "docling", "llamaparse", "hybrid")
        vlm_provider: VLM provider for diagram understanding

    Returns:
        Configured AdvancedDocumentProcessor instance
    """
    settings = get_settings()

    # Use settings if not overridden
    if backend is None:
        backend = getattr(settings, 'parser_backend', 'hybrid')
    if vlm_provider is None:
        vlm_provider = getattr(settings, 'vlm_provider', 'gemini')

    # Convert string to enum
    try:
        backend_enum = ParserBackend(backend)
    except ValueError:
        backend_enum = ParserBackend.HYBRID

    return AdvancedDocumentProcessor(
        backend=backend_enum,
        vlm_provider=vlm_provider,
    )
