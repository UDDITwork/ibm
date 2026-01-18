"""Section models for patent sections and drafts."""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Integer, Text, Float
from sqlalchemy.orm import relationship
from ..database import Base


# Section types enum
SECTION_TYPES = [
    "background",
    "summary",
    "brief_description_drawings",
    "technical_problems",
    "technical_advantages",
    "summary_paraphrasing",
    "figure_2_diagram",
    "figure_2_introduction",
    "figure_2_enablement",
    "scenario_diagram_generation",
    "scenario_diagram_introduction",
    "scenario_diagram_enablement",
    "flowchart_generation",
    "abstract",
]


class Section(Base):
    """Patent section model."""

    __tablename__ = "sections"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    section_type = Column(String(100), nullable=False)
    section_order = Column(Integer, nullable=False)
    status = Column(String(50), default="pending")  # pending, generating, review, approved, rejected
    current_version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="sections")
    drafts = relationship("SectionDraft", back_populates="section", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Section {self.section_type}>"


class SectionDraft(Base):
    """Versioned section draft model."""

    __tablename__ = "section_drafts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    section_id = Column(String(36), ForeignKey("sections.id", ondelete="CASCADE"), nullable=False)
    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    version = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    word_count = Column(Integer, nullable=True)
    paragraph_count = Column(Integer, nullable=True)
    review_status = Column(String(50), default="pending")  # pending, passed, failed
    review_feedback = Column(JSON, default=list)
    compliance_score = Column(Float, nullable=True)
    generated_by = Column(String(50), default="writer_agent")
    reviewed_by = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    section = relationship("Section", back_populates="drafts")
    review_results = relationship("ReviewResult", back_populates="draft", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<SectionDraft v{self.version}>"


class ReviewResult(Base):
    """Review result model for compliance checking."""

    __tablename__ = "review_results"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    draft_id = Column(String(36), ForeignKey("section_drafts.id", ondelete="CASCADE"), nullable=False)
    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    rule_category = Column(String(100), nullable=False)  # banned_words, sentence_length, structure
    rule_name = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False)  # passed, failed, warning
    details = Column(JSON, default=dict)
    location_start = Column(Integer, nullable=True)
    location_end = Column(Integer, nullable=True)
    suggestion = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    draft = relationship("SectionDraft", back_populates="review_results")

    def __repr__(self):
        return f"<ReviewResult {self.rule_name}: {self.status}>"
