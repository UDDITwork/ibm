"""Chat API routes for interactive patent drafting."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session

from ..database import get_db
from ..models.project import Project
from ..models.section import Section, SECTION_TYPES
from ..models.document import Document
from ..schemas.chat import ChatMessage, ChatResponse, ChatAction
from ..services.orchestrator import WorkflowOrchestrator

router = APIRouter(prefix="/projects/{project_id}/chat", tags=["chat"])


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


@router.post("", response_model=ChatResponse)
async def chat(
    project_id: str,
    message: ChatMessage,
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_tenant_id)
):
    """
    Interactive chat endpoint for patent drafting.

    Supports commands like:
    - "generate background" - Generate background section
    - "generate technical problems" - Generate technical problems
    - "show sections" - Show section status
    - "approve <section>" - Approve a section
    """
    project = get_project(project_id, tenant_id, db)
    content = message.content.lower().strip()

    # Parse user intent
    if content.startswith("generate "):
        section_name = content.replace("generate ", "").strip()
        section_type = _parse_section_name(section_name)

        if not section_type:
            return ChatResponse(
                message=f"Unknown section: {section_name}. Available sections: {', '.join(SECTION_TYPES)}",
                message_type="error",
            )

        # Check dependencies
        dependencies = _check_dependencies(section_type, project_id, tenant_id, db)
        if dependencies:
            return ChatResponse(
                message=f"Cannot generate {section_type}. Missing dependencies: {', '.join(dependencies)}",
                message_type="error",
                actions=[
                    ChatAction(
                        action_type="generate_section",
                        label=f"Generate {dep}",
                        params={"section_type": dep}
                    )
                    for dep in dependencies
                ],
            )

        # Generate section
        orchestrator = WorkflowOrchestrator(db)
        result = await orchestrator.process_section(
            project_id=project_id,
            section_type=section_type,
            tenant_id=tenant_id,
        )

        actions = []
        if result["review_status"] == "passed":
            actions.append(ChatAction(
                action_type="approve_section",
                label="Approve Section",
                params={"section_type": section_type}
            ))
        actions.append(ChatAction(
            action_type="regenerate_section",
            label="Regenerate",
            params={"section_type": section_type}
        ))

        return ChatResponse(
            message=f"Generated {section_type} (Review: {result['review_status']})",
            message_type="assistant",
            section_content=result["content"],
            section_type=section_type,
            review_results=result.get("violations", []),
            actions=actions,
            metadata={
                "compliance_score": result.get("compliance_score"),
                "attempts": result["attempts"],
            },
        )

    elif content.startswith("approve "):
        section_name = content.replace("approve ", "").strip()
        section_type = _parse_section_name(section_name)

        if not section_type:
            return ChatResponse(
                message=f"Unknown section: {section_name}",
                message_type="error",
            )

        section = db.query(Section).filter(
            Section.project_id == project_id,
            Section.tenant_id == tenant_id,
            Section.section_type == section_type
        ).first()

        if not section or section.status == "pending":
            return ChatResponse(
                message=f"Section {section_type} has not been generated yet",
                message_type="error",
            )

        section.status = "approved"
        db.commit()

        # Suggest next section
        next_section = _get_next_section(section_type)

        actions = []
        if next_section:
            actions.append(ChatAction(
                action_type="generate_section",
                label=f"Generate {next_section}",
                params={"section_type": next_section}
            ))

        return ChatResponse(
            message=f"Section {section_type} approved!",
            message_type="assistant",
            actions=actions,
        )

    elif content in ["show sections", "status", "sections"]:
        sections = db.query(Section).filter(
            Section.project_id == project_id,
            Section.tenant_id == tenant_id
        ).order_by(Section.section_order).all()

        section_status = "\n".join([
            f"- {s.section_type}: {s.status} (v{s.current_version})"
            for s in sections
        ])

        # Find next pending section
        next_pending = next((s for s in sections if s.status == "pending"), None)

        actions = []
        if next_pending:
            actions.append(ChatAction(
                action_type="generate_section",
                label=f"Generate {next_pending.section_type}",
                params={"section_type": next_pending.section_type}
            ))

        return ChatResponse(
            message=f"Project sections:\n{section_status}",
            message_type="assistant",
            actions=actions,
        )

    elif content in ["help", "?"]:
        help_text = """
Available commands:
- **generate <section>** - Generate a patent section
- **approve <section>** - Approve a generated section
- **show sections** - Show all sections and their status
- **help** - Show this help message

Available sections:
""" + "\n".join([f"- {s}" for s in SECTION_TYPES])

        return ChatResponse(
            message=help_text,
            message_type="assistant",
        )

    else:
        # Default response with suggestions
        sections = db.query(Section).filter(
            Section.project_id == project_id,
            Section.tenant_id == tenant_id
        ).order_by(Section.section_order).all()

        next_pending = next((s for s in sections if s.status == "pending"), None)
        in_review = next((s for s in sections if s.status == "review"), None)

        actions = []
        if in_review:
            actions.append(ChatAction(
                action_type="approve_section",
                label=f"Approve {in_review.section_type}",
                params={"section_type": in_review.section_type}
            ))
        if next_pending:
            actions.append(ChatAction(
                action_type="generate_section",
                label=f"Generate {next_pending.section_type}",
                params={"section_type": next_pending.section_type}
            ))

        return ChatResponse(
            message="I can help you draft your patent. Try commands like 'generate background' or 'show sections'. Type 'help' for more options.",
            message_type="assistant",
            actions=actions,
        )


def _parse_section_name(name: str) -> Optional[str]:
    """Parse section name to section type."""
    name = name.lower().strip().replace(" ", "_").replace("-", "_")

    # Direct match
    if name in SECTION_TYPES:
        return name

    # Common aliases
    aliases = {
        "background": "background",
        "bg": "background",
        "summary": "summary",
        "brief_description": "brief_description_drawings",
        "brief": "brief_description_drawings",
        "drawings": "brief_description_drawings",
        "technical_problems": "technical_problems",
        "tech_problems": "technical_problems",
        "problems": "technical_problems",
        "technical_advantages": "technical_advantages",
        "tech_advantages": "technical_advantages",
        "advantages": "technical_advantages",
        "paraphrasing": "summary_paraphrasing",
        "figure_2": "figure_2_diagram",
        "fig_2": "figure_2_diagram",
        "abstract": "abstract",
    }

    return aliases.get(name)


def _check_dependencies(section_type: str, project_id: str, tenant_id: str, db: Session) -> List[str]:
    """Check if section dependencies are met."""
    dependencies = {
        "technical_advantages": ["technical_problems"],
        "figure_2_introduction": ["figure_2_diagram"],
        "figure_2_enablement": ["figure_2_introduction"],
        "scenario_diagram_introduction": ["scenario_diagram_generation"],
        "scenario_diagram_enablement": ["scenario_diagram_introduction"],
    }

    required = dependencies.get(section_type, [])
    if not required:
        return []

    missing = []
    for dep in required:
        section = db.query(Section).filter(
            Section.project_id == project_id,
            Section.tenant_id == tenant_id,
            Section.section_type == dep
        ).first()

        if not section or section.status not in ["review", "approved"]:
            missing.append(dep)

    return missing


def _get_next_section(current_section: str) -> Optional[str]:
    """Get the next section in sequence."""
    try:
        current_idx = SECTION_TYPES.index(current_section)
        if current_idx < len(SECTION_TYPES) - 1:
            return SECTION_TYPES[current_idx + 1]
    except ValueError:
        pass
    return None
