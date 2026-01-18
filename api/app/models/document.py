"""Document model for uploaded files."""
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, BigInteger, Text
from sqlalchemy.orm import relationship
from ..database import Base


class Document(Base):
    """Uploaded document model."""

    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    document_type = Column(String(50), nullable=False)  # idf_pdf, transcription_docx, claims_doc
    original_filename = Column(String(255), nullable=True)
    storage_path = Column(String(500), nullable=False)
    file_size = Column(BigInteger, nullable=True)
    mime_type = Column(String(100), nullable=True)
    extracted_text = Column(Text, nullable=True)
    doc_metadata = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    project = relationship("Project", back_populates="documents")

    def __repr__(self):
        return f"<Document {self.original_filename}>"
