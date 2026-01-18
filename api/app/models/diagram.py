"""Diagram model for generated diagrams."""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Integer, Text
from sqlalchemy.orm import relationship
from ..database import Base


class Diagram(Base):
    """Generated diagram model."""

    __tablename__ = "diagrams"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    diagram_type = Column(String(100), nullable=False)  # figure_1, figure_2, scenario_N, flowchart_N
    figure_number = Column(Integer, nullable=False)
    title = Column(String(500), nullable=True)
    storage_path = Column(String(500), nullable=True)
    mermaid_code = Column(Text, nullable=True)
    svg_content = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    diagram_metadata = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="diagrams")

    def __repr__(self):
        return f"<Diagram Figure {self.figure_number}>"
