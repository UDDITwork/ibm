"""Document API routes for production (Cloudinary storage)."""
import os
import uuid
import time
import tempfile
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header, UploadFile, File, Form, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..config import get_settings
from ..models.project import Project
from ..models.document import Document
from ..schemas.document import DocumentResponse
from ..schemas.patent_extraction import PatentExtraction, ExtractionResult, ClaimsExtraction
from ..services.document_processor import DocumentProcessor
from ..services.vector_service import get_vector_service
from ..services.cloudinary_service import get_cloudinary_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/projects/{project_id}/documents", tags=["documents"])
settings = get_settings()


def get_advanced_processor_if_enabled():
    """Get advanced processor if enabled in settings."""
    if settings.use_advanced_parser:
        try:
            from ..services.advanced_document_processor import get_advanced_processor
            return get_advanced_processor(
                backend=settings.parser_backend,
                vlm_provider=settings.vlm_provider,
            )
        except ImportError:
            return None
    return None


def get_tenant_id(x_tenant_id: str = Header(...)) -> str:
    """Extract tenant ID from header."""
    return x_tenant_id


def get_project(project_id: str, tenant_id: str, db: Session) -> Project:
    """Get project with tenant isolation."""
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.tenant_id == tenant_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    return project


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    project_id: str,
    document_type: str = Form(..., pattern=r"^(idf_pdf|transcription_docx|claims_doc)$"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Upload and process a document to Cloudinary storage."""
    project = get_project(project_id, tenant_id, db)

    # Validate file type
    allowed_extensions = {
        "idf_pdf": [".pdf"],
        "transcription_docx": [".docx", ".doc"],
        "claims_doc": [".docx", ".doc", ".txt"],
    }

    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in allowed_extensions.get(document_type, []):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type for {document_type}. Allowed: {allowed_extensions[document_type]}"
        )

    # Generate document ID
    document_id = uuid.uuid4().hex
    content = await file.read()

    # Determine mime type
    mime_types = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".doc": "application/msword",
        ".txt": "text/plain",
    }

    # Get Cloudinary service (required for production)
    try:
        cloudinary_service = get_cloudinary_service()
    except Exception as e:
        logger.error(f"Cloudinary not configured: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Document storage service not available. Please configure Cloudinary."
        )

    # Save temporarily for text extraction
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as tmp_file:
            tmp_file.write(content)
            tmp_path = tmp_file.name

        # Extract text from temp file
        processor = DocumentProcessor()
        extracted_text = processor.extract_text(tmp_path, document_type)

        # Upload to Cloudinary
        upload_result = cloudinary_service.upload_document(
            file_path=tmp_path,
            tenant_id=tenant_id,
            project_id=project_id,
            document_id=document_id,
            document_type=document_type,
            original_filename=file.filename
        )

        cloudinary_url = upload_result.get("url")
        cloudinary_public_id = upload_result.get("public_id")

        if not cloudinary_url:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to upload document to storage"
            )

        storage_path = cloudinary_url

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Document upload failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document upload failed: {str(e)}"
        )
    finally:
        # Clean up temp file
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)

    # Create document record
    document = Document(
        id=document_id,
        project_id=project_id,
        tenant_id=tenant_id,
        document_type=document_type,
        original_filename=file.filename,
        storage_path=storage_path,
        file_size=len(content),
        mime_type=mime_types.get(file_ext, "application/octet-stream"),
        extracted_text=extracted_text,
        doc_metadata={
            "text_length": len(extracted_text) if extracted_text else 0,
            "cloudinary_url": cloudinary_url,
            "cloudinary_public_id": cloudinary_public_id,
        },
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    logger.info(f"Document {document_id} uploaded successfully for tenant {tenant_id}")

    # Index document in vector store for semantic search
    if extracted_text:
        try:
            vector_service = get_vector_service()
            chunks = processor.chunk_text(extracted_text)
            if chunks:
                vector_service.upsert_document(
                    tenant_id=tenant_id,
                    project_id=project_id,
                    document_id=document.id,
                    chunks=chunks,
                    metadata={
                        "document_type": document_type,
                        "filename": file.filename,
                    }
                )
                logger.info(f"Document {document_id} indexed with {len(chunks)} chunks")
        except Exception as e:
            logger.warning(f"Vector indexing failed for document {document.id}: {e}")

    return DocumentResponse.from_orm_with_text_flag(document)


@router.get("", response_model=List[DocumentResponse])
def list_documents(
    project_id: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """List all documents for a project."""
    get_project(project_id, tenant_id, db)

    documents = db.query(Document).filter(
        Document.project_id == project_id,
        Document.tenant_id == tenant_id
    ).all()

    return [DocumentResponse.from_orm_with_text_flag(d) for d in documents]


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    project_id: str,
    document_id: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Get a document by ID."""
    get_project(project_id, tenant_id, db)

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.project_id == project_id,
        Document.tenant_id == tenant_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    return DocumentResponse.from_orm_with_text_flag(document)


@router.get("/{document_id}/text")
def get_document_text(
    project_id: str,
    document_id: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Get extracted text from a document."""
    get_project(project_id, tenant_id, db)

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.project_id == project_id,
        Document.tenant_id == tenant_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    return {
        "document_id": document.id,
        "document_type": document.document_type,
        "text": document.extracted_text or "",
        "text_length": len(document.extracted_text) if document.extracted_text else 0,
    }


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    project_id: str,
    document_id: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Delete a document from Cloudinary and database."""
    get_project(project_id, tenant_id, db)

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.project_id == project_id,
        Document.tenant_id == tenant_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Delete file from Cloudinary
    doc_metadata = document.doc_metadata or {}
    cloudinary_public_id = doc_metadata.get("cloudinary_public_id")

    if cloudinary_public_id:
        try:
            cloudinary_service = get_cloudinary_service()
            cloudinary_service.delete_document(cloudinary_public_id)
            logger.info(f"Deleted document {document_id} from Cloudinary")
        except Exception as e:
            logger.warning(f"Cloudinary deletion failed for document {document_id}: {e}")

    # Remove vectors from vector store
    try:
        vector_service = get_vector_service()
        vector_service.delete_document(tenant_id, project_id, document_id)
        logger.info(f"Deleted vectors for document {document_id}")
    except Exception as e:
        logger.warning(f"Vector deletion failed for document {document_id}: {e}")

    db.delete(document)
    db.commit()
    logger.info(f"Document {document_id} deleted from database")
    return None


@router.post("/{document_id}/extract", response_model=ExtractionResult)
async def extract_document_advanced(
    project_id: str,
    document_id: str,
    backend: Optional[str] = Query(None, description="Parser backend: basic, docling, llamaparse, hybrid"),
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """
    Extract structured patent data from a document using advanced parsing.

    This endpoint uses the advanced document processor (Docling + VLM or LlamaParse)
    to extract structured data including:
    - Title extraction
    - Claims parsing (independent vs dependent)
    - Figure descriptions with VLM understanding
    - Table extraction
    - Section identification
    """
    start_time = time.time()

    # Get project and document
    project = get_project(project_id, tenant_id, db)

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.project_id == project_id,
        Document.tenant_id == tenant_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    # Check if file exists
    storage_path = document.storage_path
    if not storage_path:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document has no storage path"
        )

    # Download from Cloudinary for processing
    tmp_path = None
    if storage_path.startswith("http"):
        import httpx
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.get(storage_path)
                response.raise_for_status()

                # Save to temp file
                suffix = os.path.splitext(document.original_filename)[1]
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
                    tmp_file.write(response.content)
                    tmp_path = tmp_file.name
                    storage_path = tmp_path
        except Exception as e:
            logger.error(f"Failed to download document from Cloudinary: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to download document: {str(e)}"
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid storage path - expected Cloudinary URL"
        )

    try:
        # Get processor
        if backend:
            from ..services.advanced_document_processor import get_advanced_processor
            processor = get_advanced_processor(
                backend=backend,
                vlm_provider=settings.vlm_provider,
            )
        else:
            processor = get_advanced_processor_if_enabled()

        if not processor:
            # Fallback to basic extraction
            return ExtractionResult(
                success=True,
                backend="basic",
                document_type=document.document_type,
                extraction=PatentExtraction(
                    raw_text=document.extracted_text,
                    extraction_backend="basic",
                ),
                processing_time_ms=int((time.time() - start_time) * 1000),
            )

        # Process document
        context = project.invention_title or project.title
        result = await processor.extract_patent_data(
            file_path=storage_path,
            document_type=document.document_type,
        )

        processing_time = int((time.time() - start_time) * 1000)

        if not result.get("success", False):
            return ExtractionResult(
                success=False,
                backend=result.get("backend", "unknown"),
                document_type=document.document_type,
                error=result.get("error", "Extraction failed"),
                processing_time_ms=processing_time,
            )

        # Build patent extraction
        patent_extraction = PatentExtraction(
            title=result.get("title"),
            raw_text=result.get("raw_text", ""),
            markdown=result.get("markdown", ""),
            extraction_backend=result.get("backend"),
            page_count=result.get("structure", {}).get("pages"),
        )

        # Add claims if available
        claims = result.get("claims", {})
        if claims.get("independent"):
            from ..schemas.patent_extraction import Claim
            patent_extraction.claims = [
                Claim(**c) for c in claims.get("independent", [])
            ] + [
                Claim(**c, is_independent=False) for c in claims.get("dependent", [])
            ]
            if claims.get("independent"):
                patent_extraction.independent_claim = Claim(**claims["independent"][0])
            patent_extraction.dependent_claims = [
                Claim(**c, is_independent=False) for c in claims.get("dependent", [])
            ]
            patent_extraction.total_claims = len(patent_extraction.claims)

        # Add figures if available
        if result.get("figures"):
            from ..schemas.patent_extraction import FigureDescription
            patent_extraction.figures = [
                FigureDescription(**f) if isinstance(f, dict) else FigureDescription(number=str(f))
                for f in result.get("figures", [])
            ]
            patent_extraction.total_figures = len(patent_extraction.figures)

        # Add tables if available
        if result.get("tables"):
            from ..schemas.patent_extraction import TableExtraction
            patent_extraction.tables = [
                TableExtraction(index=i, **t) if isinstance(t, dict) else TableExtraction(index=i, markdown=str(t))
                for i, t in enumerate(result.get("tables", []))
            ]

        # Update document metadata with extraction info
        doc_metadata = document.doc_metadata or {}
        doc_metadata["advanced_extraction"] = {
            "backend": result.get("backend"),
            "extracted_at": time.time(),
            "title": result.get("title"),
            "claims_count": patent_extraction.total_claims,
            "figures_count": patent_extraction.total_figures,
        }
        document.doc_metadata = doc_metadata
        db.commit()

        logger.info(f"Document {document_id} extracted with {backend or 'default'} backend in {processing_time}ms")

        return ExtractionResult(
            success=True,
            backend=result.get("backend", "unknown"),
            document_type=document.document_type,
            extraction=patent_extraction,
            processing_time_ms=processing_time,
        )

    finally:
        # Clean up temp file if we created one
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@router.get("/{document_id}/extraction")
def get_document_extraction(
    project_id: str,
    document_id: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Get previously extracted patent data for a document."""
    get_project(project_id, tenant_id, db)

    document = db.query(Document).filter(
        Document.id == document_id,
        Document.project_id == project_id,
        Document.tenant_id == tenant_id
    ).first()

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    doc_metadata = document.doc_metadata or {}
    extraction_info = doc_metadata.get("advanced_extraction")

    return {
        "document_id": document.id,
        "document_type": document.document_type,
        "has_extraction": extraction_info is not None,
        "extraction_info": extraction_info,
        "text_length": len(document.extracted_text) if document.extracted_text else 0,
    }
