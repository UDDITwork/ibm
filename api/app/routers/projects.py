"""Project API routes."""
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.tenant import Tenant
from ..models.project import Project
from ..models.section import Section, SECTION_TYPES
from ..schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate, ProjectList, SectionStatusSummary

router = APIRouter(prefix="/projects", tags=["projects"])


def get_tenant_id(x_tenant_id: str = Header(..., description="Tenant ID")) -> str:
    """Extract tenant ID from header."""
    return x_tenant_id


def verify_tenant(tenant_id: str, db: Session) -> Tenant:
    """Verify tenant exists."""
    tenant = db.query(Tenant).filter(Tenant.id == tenant_id).first()
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found"
        )
    return tenant


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    project_data: ProjectCreate,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Create a new patent project."""
    verify_tenant(tenant_id, db)

    # Generate unique vector namespace
    vector_namespace = f"tenant_{tenant_id}_project_{uuid.uuid4().hex[:8]}"

    project = Project(
        tenant_id=tenant_id,
        title=project_data.title,
        invention_title=project_data.invention_title,
        technology_domain=project_data.technology_domain,
        vector_namespace=vector_namespace,
        project_metadata=project_data.metadata or {},
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    # Initialize all section records
    for order, section_type in enumerate(SECTION_TYPES):
        section = Section(
            project_id=project.id,
            tenant_id=tenant_id,
            section_type=section_type,
            section_order=order,
        )
        db.add(section)

    db.commit()
    db.refresh(project)

    return _project_to_response(project)


@router.get("", response_model=ProjectList)
def list_projects(
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """List all projects for the tenant."""
    verify_tenant(tenant_id, db)

    query = db.query(Project).filter(Project.tenant_id == tenant_id)

    if status_filter:
        query = query.filter(Project.status == status_filter)

    projects = query.order_by(Project.created_at.desc()).all()

    return ProjectList(
        projects=[_project_to_response(p) for p in projects],
        total=len(projects)
    )


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Get a project by ID."""
    project = _get_project(project_id, tenant_id, db)
    return _project_to_response(project)


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: str,
    project_data: ProjectUpdate,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Update a project."""
    project = _get_project(project_id, tenant_id, db)

    if project_data.title is not None:
        project.title = project_data.title
    if project_data.invention_title is not None:
        project.invention_title = project_data.invention_title
    if project_data.technology_domain is not None:
        project.technology_domain = project_data.technology_domain
    if project_data.status is not None:
        project.status = project_data.status
    if project_data.metadata is not None:
        project.project_metadata = project_data.metadata

    db.commit()
    db.refresh(project)
    return _project_to_response(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """Delete a project and all associated data."""
    project = _get_project(project_id, tenant_id, db)
    db.delete(project)
    db.commit()
    return None


def _get_project(project_id: str, tenant_id: str, db: Session) -> Project:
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


def _project_to_response(project: Project) -> ProjectResponse:
    """Convert project to response with section status."""
    sections = [
        SectionStatusSummary(
            section_type=s.section_type,
            status=s.status,
            current_version=s.current_version
        )
        for s in sorted(project.sections, key=lambda x: x.section_order)
    ]

    return ProjectResponse(
        id=project.id,
        tenant_id=project.tenant_id,
        user_id=project.user_id,
        title=project.title,
        invention_title=project.invention_title,
        technology_domain=project.technology_domain,
        status=project.status,
        vector_namespace=project.vector_namespace,
        metadata=project.project_metadata if isinstance(project.project_metadata, dict) else {},
        created_at=project.created_at,
        updated_at=project.updated_at,
        sections=sections,
    )
