"""LlamaParse-based document processor for cloud PDF parsing."""
import os
import tempfile
from typing import List, Optional, Dict, Any
from pathlib import Path

from ..config import get_settings


class LlamaParseProcessor:
    """
    Cloud-based PDF processor using LlamaParse.

    Features:
    - 99%+ table extraction accuracy
    - Mermaid syntax for flowcharts
    - VLM-powered OCR
    - Auto-rotation and skew correction
    - Image extraction with captions
    """

    def __init__(self, tier: str = "agentic_plus"):
        """
        Initialize LlamaParse processor.

        Args:
            tier: Parsing tier ("fast", "cost_effective", "agentic", "agentic_plus")
        """
        self.settings = get_settings()
        self.tier = tier
        self._parser = None

    def _get_parser(self):
        """Get or create LlamaParse parser."""
        if self._parser is None:
            try:
                from llama_cloud_services import LlamaParse

                api_key = self.settings.llamaparse_api_key
                if not api_key:
                    raise ValueError("LLAMAPARSE_API_KEY not configured")

                self._parser = LlamaParse(
                    api_key=api_key,
                    tier=self.tier,
                    verbose=True,
                )
            except ImportError:
                raise ImportError(
                    "llama-cloud-services package not installed. Install with: pip install llama-cloud-services"
                )

        return self._parser

    def process_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Process a PDF file using LlamaParse.

        Args:
            file_path: Path to the PDF file

        Returns:
            Dictionary with extracted content
        """
        parser = self._get_parser()

        # Parse document
        result = parser.parse(file_path)

        # Get markdown output
        markdown_docs = result.get_markdown_documents()
        markdown_content = "\n\n".join([doc.text for doc in markdown_docs])

        # Get images if available
        images = []
        try:
            image_docs = result.get_image_documents(
                include_screenshot_images=True,
                include_object_images=True,
            )
            for idx, img_doc in enumerate(image_docs):
                images.append({
                    "index": idx,
                    "caption": getattr(img_doc, 'caption', None),
                    "metadata": getattr(img_doc, 'metadata', {}),
                })
        except Exception:
            pass

        # Extract tables from markdown (look for markdown table syntax)
        tables = self._extract_tables_from_markdown(markdown_content)

        return {
            "text": result.get_text() if hasattr(result, 'get_text') else markdown_content,
            "markdown": markdown_content,
            "tables": tables,
            "images": images,
            "structure": {
                "pages": len(markdown_docs),
            },
        }

    async def process_pdf_async(self, file_path: str) -> Dict[str, Any]:
        """
        Process a PDF file asynchronously.

        Args:
            file_path: Path to the PDF file

        Returns:
            Dictionary with extracted content
        """
        try:
            from llama_cloud_services import LlamaParse

            api_key = self.settings.llamaparse_api_key
            if not api_key:
                raise ValueError("LLAMAPARSE_API_KEY not configured")

            parser = LlamaParse(
                api_key=api_key,
                tier=self.tier,
                verbose=True,
            )

            # Async parse
            result = await parser.aparse(file_path)

            markdown_docs = result.get_markdown_documents()
            markdown_content = "\n\n".join([doc.text for doc in markdown_docs])

            return {
                "text": markdown_content,
                "markdown": markdown_content,
                "tables": self._extract_tables_from_markdown(markdown_content),
                "images": [],
                "structure": {"pages": len(markdown_docs)},
            }

        except Exception as e:
            return {
                "error": str(e),
                "text": "",
                "markdown": "",
                "tables": [],
                "images": [],
            }

    def process_pdf_with_patent_prompt(self, file_path: str) -> Dict[str, Any]:
        """
        Process PDF with patent-specific parsing instructions.

        Args:
            file_path: Path to the PDF file

        Returns:
            Dictionary with patent-optimized extraction
        """
        try:
            from llama_cloud_services import LlamaParse

            api_key = self.settings.llamaparse_api_key
            if not api_key:
                raise ValueError("LLAMAPARSE_API_KEY not configured")

            # Create parser with patent-specific prompt
            parser = LlamaParse(
                api_key=api_key,
                tier=self.tier,
                user_prompt="""This is a patent document. Please:
1. Preserve exact claim numbering and hierarchy
2. Convert all flowcharts and diagrams to Mermaid syntax
3. Extract figure descriptions with their numbers (FIG. 1, FIG. 2, etc.)
4. Maintain table structure precisely
5. Keep all reference numbers and citations intact
6. Identify section headers (Background, Summary, Claims, Abstract, etc.)
7. Extract the invention title if present (usually centered, ALL CAPS)
""",
                verbose=True,
            )

            result = parser.parse(file_path)

            markdown_docs = result.get_markdown_documents()
            markdown_content = "\n\n".join([doc.text for doc in markdown_docs])

            # Extract patent-specific elements
            extracted = {
                "text": markdown_content,
                "markdown": markdown_content,
                "tables": self._extract_tables_from_markdown(markdown_content),
                "images": [],
                "structure": {"pages": len(markdown_docs)},
                "patent_elements": self._extract_patent_elements(markdown_content),
            }

            # Get images
            try:
                image_docs = result.get_image_documents(
                    include_object_images=True,
                )
                for idx, img_doc in enumerate(image_docs):
                    extracted["images"].append({
                        "index": idx,
                        "caption": getattr(img_doc, 'caption', None),
                    })
            except Exception:
                pass

            return extracted

        except Exception as e:
            return {
                "error": str(e),
                "text": "",
                "markdown": "",
                "tables": [],
                "images": [],
            }

    def _extract_tables_from_markdown(self, markdown: str) -> List[Dict[str, Any]]:
        """Extract tables from markdown content."""
        tables = []
        lines = markdown.split("\n")
        current_table = []
        in_table = False

        for line in lines:
            # Detect markdown table rows (contain |)
            if "|" in line and line.strip().startswith("|"):
                in_table = True
                current_table.append(line)
            elif in_table and line.strip() == "":
                # End of table
                if current_table:
                    tables.append({
                        "markdown": "\n".join(current_table),
                        "rows": len(current_table),
                    })
                current_table = []
                in_table = False

        # Handle last table if no trailing newline
        if current_table:
            tables.append({
                "markdown": "\n".join(current_table),
                "rows": len(current_table),
            })

        return tables

    def _extract_patent_elements(self, markdown: str) -> Dict[str, Any]:
        """Extract patent-specific elements from markdown."""
        import re

        elements = {
            "title": None,
            "claims_section": None,
            "figures": [],
            "mermaid_diagrams": [],
        }

        lines = markdown.split("\n")

        # Find title (often first significant line, all caps)
        for line in lines[:20]:
            line = line.strip()
            if line and len(line) > 20 and line.isupper():
                elements["title"] = line
                break

        # Find mermaid diagrams
        mermaid_pattern = r'```mermaid\n(.*?)```'
        mermaid_matches = re.findall(mermaid_pattern, markdown, re.DOTALL)
        elements["mermaid_diagrams"] = mermaid_matches

        # Find figure references
        fig_pattern = r'(?:FIG(?:URE)?\.?\s*)(\d+[A-Z]?)'
        fig_matches = re.findall(fig_pattern, markdown, re.IGNORECASE)
        elements["figures"] = list(set(fig_matches))

        # Find claims section
        claims_start = None
        for idx, line in enumerate(lines):
            if "CLAIMS" in line.upper() and len(line.strip()) < 20:
                claims_start = idx
                break

        if claims_start:
            # Get claims content until next major section or end
            claims_lines = []
            for line in lines[claims_start + 1:]:
                if line.strip().upper() in ["ABSTRACT", "DRAWINGS", "APPENDIX"]:
                    break
                claims_lines.append(line)
            elements["claims_section"] = "\n".join(claims_lines)

        return elements

    def extract_with_schema(
        self,
        file_path: str,
        schema: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Extract structured data using a schema (LlamaExtract).

        Args:
            file_path: Path to the PDF file
            schema: Pydantic-compatible schema definition

        Returns:
            Extracted data matching the schema
        """
        try:
            from llama_cloud_services import LlamaExtract

            api_key = self.settings.llamaparse_api_key
            if not api_key:
                raise ValueError("LLAMAPARSE_API_KEY not configured")

            extractor = LlamaExtract(api_key=api_key)

            # Create extraction agent
            agent = extractor.create_agent(
                name="patent_extractor",
                schema=schema,
            )

            # Extract data
            result = agent.extract(file_path)

            return {
                "success": True,
                "data": result,
            }

        except ImportError:
            return {
                "success": False,
                "error": "LlamaExtract not available",
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
            }


# Singleton instance
_llamaparse_processor: Optional[LlamaParseProcessor] = None


def get_llamaparse_processor(tier: str = "agentic_plus") -> LlamaParseProcessor:
    """Get or create LlamaParse processor instance."""
    global _llamaparse_processor
    if _llamaparse_processor is None or _llamaparse_processor.tier != tier:
        _llamaparse_processor = LlamaParseProcessor(tier=tier)
    return _llamaparse_processor
