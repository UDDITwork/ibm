"""Section API routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.project import Project
from ..models.section import Section, SectionDraft, ReviewResult, SECTION_TYPES
from ..schemas.section import (
    SectionResponse, SectionDraftResponse, SectionGenerateRequest,
    SectionGenerateResponse, ReviewResultResponse
)
from ..services.orchestrator import WorkflowOrchestrator

router = APIRouter(prefix="/projects/{project_id}/sections", tags=["sections"])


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


@router.get("", response_model=List[SectionResponse])
def list_sections(
    project_id: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """List all sections for a project."""
    get_project(project_id, tenant_id, db)

    sections = db.query(Section).filter(
        Section.project_id == project_id,
        Section.tenant_id == tenant_id
    ).order_by(Section.section_order).all()

    return [_section_to_response(s, db) for s in sections]


@router.get("/{section_type}", response_model=SectionResponse)
def get_section(
    project_id: str,
    section_type: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Get a specific section."""
    if section_type not in SECTION_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid section type. Must be one of: {SECTION_TYPES}"
        )

    get_project(project_id, tenant_id, db)

    section = db.query(Section).filter(
        Section.project_id == project_id,
        Section.tenant_id == tenant_id,
        Section.section_type == section_type
    ).first()

    if not section:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Section not found"
        )

    return _section_to_response(section, db)


@router.post("/{section_type}/generate", response_model=SectionGenerateResponse)
async def generate_section(
    project_id: str,
    section_type: str,
    request: SectionGenerateRequest = None,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Generate a section using the Writer and Review agents."""
    if section_type not in SECTION_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid section type. Must be one of: {SECTION_TYPES}"
        )

    project = get_project(project_id, tenant_id, db)

    section = db.query(Section).filter(
        Section.project_id == project_id,
        Section.tenant_id == tenant_id,
        Section.section_type == section_type
    ).first()

    if not section:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Section not found"
        )

    # Check if section already has approved content
    if section.status == "approved" and not (request and request.force_regenerate):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Section already approved. Use force_regenerate=true to regenerate."
        )

    # Use orchestrator to generate section
    orchestrator = WorkflowOrchestrator(db)
    result = await orchestrator.process_section(
        project_id=project_id,
        section_type=section_type,
        tenant_id=tenant_id,
        custom_instructions=request.custom_instructions if request else None
    )

    return SectionGenerateResponse(
        section_id=result["section_id"],
        section_type=section_type,
        status=result["status"],
        content=result["content"],
        review_status=result["review_status"],
        compliance_score=result.get("compliance_score"),
        violations=[
            ReviewResultResponse(
                id=v.id,
                rule_category=v.rule_category,
                rule_name=v.rule_name,
                status=v.status,
                details=v.details or {},
                location_start=v.location_start,
                location_end=v.location_end,
                suggestion=v.suggestion,
                created_at=v.created_at,
            )
            for v in result.get("violations", [])
        ],
        attempts=result["attempts"],
        message=result["message"],
    )


@router.post("/{section_type}/approve")
def approve_section(
    project_id: str,
    section_type: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Approve a section after review."""
    get_project(project_id, tenant_id, db)

    section = db.query(Section).filter(
        Section.project_id == project_id,
        Section.tenant_id == tenant_id,
        Section.section_type == section_type
    ).first()

    if not section:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Section not found"
        )

    if section.status == "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Section has not been generated yet"
        )

    section.status = "approved"
    db.commit()
    db.refresh(section)

    return {"message": f"Section {section_type} approved", "status": section.status}


@router.post("/{section_type}/reject")
def reject_section(
    project_id: str,
    section_type: str,
    feedback: Optional[str] = None,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Reject a section for regeneration."""
    get_project(project_id, tenant_id, db)

    section = db.query(Section).filter(
        Section.project_id == project_id,
        Section.tenant_id == tenant_id,
        Section.section_type == section_type
    ).first()

    if not section:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Section not found"
        )

    section.status = "rejected"
    db.commit()
    db.refresh(section)

    return {
        "message": f"Section {section_type} rejected",
        "status": section.status,
        "feedback": feedback
    }


@router.get("/{section_type}/drafts", response_model=List[SectionDraftResponse])
def get_section_drafts(
    project_id: str,
    section_type: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Get all drafts for a section."""
    get_project(project_id, tenant_id, db)

    section = db.query(Section).filter(
        Section.project_id == project_id,
        Section.tenant_id == tenant_id,
        Section.section_type == section_type
    ).first()

    if not section:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Section not found"
        )

    drafts = db.query(SectionDraft).filter(
        SectionDraft.section_id == section.id
    ).order_by(SectionDraft.version.desc()).all()

    return [_draft_to_response(d, db) for d in drafts]


def _section_to_response(section: Section, db: Session) -> SectionResponse:
    """Convert section to response with current draft."""
    current_draft = None

    if section.current_version > 0:
        draft = db.query(SectionDraft).filter(
            SectionDraft.section_id == section.id,
            SectionDraft.version == section.current_version
        ).first()

        if draft:
            current_draft = _draft_to_response(draft, db)

    return SectionResponse(
        id=section.id,
        project_id=section.project_id,
        section_type=section.section_type,
        section_order=section.section_order,
        status=section.status,
        current_version=section.current_version,
        created_at=section.created_at,
        updated_at=section.updated_at,
        current_draft=current_draft,
    )


def _draft_to_response(draft: SectionDraft, db: Session) -> SectionDraftResponse:
    """Convert draft to response with review results."""
    review_results = db.query(ReviewResult).filter(
        ReviewResult.draft_id == draft.id
    ).all()

    return SectionDraftResponse(
        id=draft.id,
        version=draft.version,
        content=draft.content,
        word_count=draft.word_count,
        paragraph_count=draft.paragraph_count,
        review_status=draft.review_status,
        review_feedback=draft.review_feedback or [],
        compliance_score=draft.compliance_score,
        generated_by=draft.generated_by,
        reviewed_by=draft.reviewed_by,
        created_at=draft.created_at,
        review_results=[
            ReviewResultResponse(
                id=r.id,
                rule_category=r.rule_category,
                rule_name=r.rule_name,
                status=r.status,
                details=r.details or {},
                location_start=r.location_start,
                location_end=r.location_end,
                suggestion=r.suggestion,
                created_at=r.created_at,
            )
            for r in review_results
        ],
    )
