"""Patent extraction schemas for structured document parsing."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class Claim(BaseModel):
    """Individual patent claim."""

    number: int = Field(..., description="Claim number")
    text: str = Field(..., description="Full claim text")
    is_independent: bool = Field(default=True, description="Whether this is an independent claim")
    parent_claim: Optional[int] = Field(None, description="Parent claim number for dependent claims")
    claim_type: Optional[str] = Field(None, description="Type: method, system, apparatus, medium")


class FigureDescription(BaseModel):
    """Description of a patent figure/diagram."""

    number: str = Field(..., description="Figure number (e.g., '1', '1A', '2B')")
    reference: Optional[str] = Field(None, description="Full reference text (e.g., 'FIG. 1')")
    caption: Optional[str] = Field(None, description="Figure caption if present")
    description: Optional[str] = Field(None, description="Brief description from specification")
    vlm_description: Optional[str] = Field(None, description="VLM-generated detailed description")
    diagram_type: Optional[str] = Field(
        None,
        description="Type: flowchart, block_diagram, architecture, circuit, screenshot, graph, table"
    )
    extracted_text: Optional[str] = Field(None, description="Text extracted from the diagram")
    image_path: Optional[str] = Field(None, description="Path to extracted image file")


class TableExtraction(BaseModel):
    """Extracted table from document."""

    index: int = Field(..., description="Table index in document")
    content: Optional[Dict[str, Any]] = Field(None, description="Table content as dict")
    markdown: Optional[str] = Field(None, description="Table in markdown format")
    caption: Optional[str] = Field(None, description="Table caption if present")
    page: Optional[int] = Field(None, description="Page number where table appears")
    rows: Optional[int] = Field(None, description="Number of rows")
    columns: Optional[int] = Field(None, description="Number of columns")


class DocumentSection(BaseModel):
    """A section of the patent document."""

    section_type: str = Field(..., description="Section type: background, summary, claims, etc.")
    content: str = Field(..., description="Section content")
    start_page: Optional[int] = Field(None, description="Starting page number")
    end_page: Optional[int] = Field(None, description="Ending page number")


class PatentExtraction(BaseModel):
    """Complete structured extraction from a patent document."""

    # Document identification
    title: Optional[str] = Field(None, description="Invention title (centered, ALL CAPS)")
    case_number: Optional[str] = Field(None, description="Case/docket number")
    patent_number: Optional[str] = Field(None, description="Patent number if granted")
    application_number: Optional[str] = Field(None, description="Application number")
    filing_date: Optional[str] = Field(None, description="Filing date")

    # Inventors and assignees
    inventors: List[str] = Field(default_factory=list, description="List of inventors")
    assignee: Optional[str] = Field(None, description="Patent assignee/owner")

    # Technology classification
    technology_domain: Optional[str] = Field(
        None,
        description="Inferred technology domain: AI/ML, Cloud, Data Systems, Security, etc."
    )
    us_class: Optional[str] = Field(None, description="US patent classification")
    cpc_class: Optional[str] = Field(None, description="CPC classification")

    # Claims
    claims: List[Claim] = Field(default_factory=list, description="All claims")
    independent_claim: Optional[Claim] = Field(None, description="Primary independent claim (Claim 1)")
    dependent_claims: List[Claim] = Field(default_factory=list, description="Dependent claims")
    total_claims: int = Field(default=0, description="Total number of claims")

    # Figures
    figures: List[FigureDescription] = Field(default_factory=list, description="Figure descriptions")
    total_figures: int = Field(default=0, description="Total number of figures")

    # Tables
    tables: List[TableExtraction] = Field(default_factory=list, description="Extracted tables")

    # Sections
    sections: Dict[str, str] = Field(
        default_factory=dict,
        description="Sections: background, summary, detailed_description, abstract, etc."
    )

    # Raw content
    raw_text: Optional[str] = Field(None, description="Full raw text")
    markdown: Optional[str] = Field(None, description="Full markdown content")

    # Metadata
    extraction_backend: Optional[str] = Field(None, description="Backend used: docling, llamaparse, hybrid")
    extraction_timestamp: Optional[datetime] = Field(None, description="When extraction was performed")
    page_count: Optional[int] = Field(None, description="Total pages in document")
    word_count: Optional[int] = Field(None, description="Total word count")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "PERFORMANCE MANAGEMENT OF REGULAR EXPRESSION QUERY SEARCHES ON DATA STORES",
                "case_number": "P202501028US01",
                "technology_domain": "Data Systems",
                "claims": [
                    {
                        "number": 1,
                        "text": "A method comprising: receiving a query...",
                        "is_independent": True,
                        "claim_type": "method",
                    }
                ],
                "figures": [
                    {
                        "number": "1",
                        "reference": "FIG. 1",
                        "diagram_type": "flowchart",
                        "vlm_description": "A flowchart showing the query processing pipeline...",
                    }
                ],
                "extraction_backend": "hybrid",
            }
        }


class IDFExtraction(BaseModel):
    """Extraction specific to Invention Disclosure Form (IDF) documents."""

    title: Optional[str] = Field(None, description="Invention title")
    inventors: List[str] = Field(default_factory=list, description="Inventors")
    background: Optional[str] = Field(None, description="Background section from IDF")
    problem_statement: Optional[str] = Field(None, description="Problem being solved")
    solution_description: Optional[str] = Field(None, description="Proposed solution")
    advantages: Optional[str] = Field(None, description="Advantages of the invention")
    prior_art: List[str] = Field(default_factory=list, description="Known prior art references")
    figures: List[FigureDescription] = Field(default_factory=list, description="Figures from IDF")
    keywords: List[str] = Field(default_factory=list, description="Technology keywords")


class ClaimsExtraction(BaseModel):
    """Extraction specific to Claims documents."""

    title: str = Field(..., description="Invention title (centered, ALL CAPS)")
    case_number: Optional[str] = Field(None, description="Case/docket number")
    independent_claim: Claim = Field(..., description="Claim 1 - the independent claim")
    dependent_claims: List[Claim] = Field(default_factory=list, description="Dependent claims 2-10")
    all_claims: List[Claim] = Field(default_factory=list, description="All claims in order")
    technology_domain: Optional[str] = Field(None, description="Inferred technology domain")

    class Config:
        json_schema_extra = {
            "example": {
                "title": "PERFORMANCE MANAGEMENT OF REGULAR EXPRESSION QUERY SEARCHES ON DATA STORES",
                "case_number": "P202501028US01",
                "independent_claim": {
                    "number": 1,
                    "text": "A method comprising: receiving, by a processor...",
                    "is_independent": True,
                    "claim_type": "method",
                },
                "dependent_claims": [
                    {
                        "number": 2,
                        "text": "The method of claim 1, wherein...",
                        "is_independent": False,
                        "parent_claim": 1,
                    }
                ],
                "technology_domain": "Data Systems",
            }
        }


class ExtractionResult(BaseModel):
    """Result of document extraction operation."""

    success: bool = Field(..., description="Whether extraction was successful")
    backend: str = Field(..., description="Backend used for extraction")
    document_type: str = Field(..., description="Type of document processed")
    extraction: Optional[PatentExtraction] = Field(None, description="Extracted patent data")
    idf_extraction: Optional[IDFExtraction] = Field(None, description="IDF-specific extraction")
    claims_extraction: Optional[ClaimsExtraction] = Field(None, description="Claims-specific extraction")
    error: Optional[str] = Field(None, description="Error message if extraction failed")
    processing_time_ms: Optional[int] = Field(None, description="Processing time in milliseconds")
