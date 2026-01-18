"""Cloudinary storage service for document management."""
import os
from typing import Optional, Dict, Any
import cloudinary
import cloudinary.uploader
import cloudinary.api

from ..config import get_settings

settings = get_settings()


class CloudinaryService:
    """Service for managing documents in Cloudinary."""

    def __init__(self):
        """Initialize Cloudinary configuration."""
        self._initialized = False

    def _ensure_initialized(self):
        """Lazy initialization of Cloudinary."""
        if self._initialized:
            return

        if not settings.use_cloudinary:
            raise ValueError("Cloudinary not configured")

        cloudinary.config(
            cloud_name=settings.cloudinary_cloud_name,
            api_key=settings.cloudinary_api_key,
            api_secret=settings.cloudinary_api_secret,
            secure=True
        )
        self._initialized = True

    def upload_document(
        self,
        file_path: str,
        tenant_id: str,
        project_id: str,
        document_id: str,
        document_type: str,
        original_filename: str
    ) -> Dict[str, Any]:
        """
        Upload a document to Cloudinary.

        Args:
            file_path: Local path to the file
            tenant_id: Tenant ID for folder organization
            project_id: Project ID for folder organization
            document_id: Unique document ID
            document_type: Type of document (idf_pdf, transcription_docx, etc.)
            original_filename: Original filename

        Returns:
            Cloudinary upload response with url, public_id, etc.
        """
        self._ensure_initialized()

        # Organize by tenant/project in Cloudinary
        folder = f"patent-drafting/{tenant_id}/{project_id}"

        # Determine resource type based on file extension
        ext = os.path.splitext(original_filename)[1].lower()
        resource_type = "raw"  # Use raw for PDFs, DOCX, etc.

        result = cloudinary.uploader.upload(
            file_path,
            public_id=document_id,
            folder=folder,
            resource_type=resource_type,
            context={
                "document_type": document_type,
                "original_filename": original_filename,
                "tenant_id": tenant_id,
                "project_id": project_id
            },
            tags=[tenant_id, project_id, document_type]
        )

        return {
            "url": result.get("secure_url"),
            "public_id": result.get("public_id"),
            "resource_type": result.get("resource_type"),
            "format": result.get("format"),
            "bytes": result.get("bytes"),
            "created_at": result.get("created_at")
        }

    def upload_from_bytes(
        self,
        file_bytes: bytes,
        tenant_id: str,
        project_id: str,
        document_id: str,
        document_type: str,
        original_filename: str
    ) -> Dict[str, Any]:
        """
        Upload a document from bytes to Cloudinary.

        Args:
            file_bytes: File content as bytes
            tenant_id: Tenant ID for folder organization
            project_id: Project ID for folder organization
            document_id: Unique document ID
            document_type: Type of document
            original_filename: Original filename

        Returns:
            Cloudinary upload response
        """
        self._ensure_initialized()

        folder = f"patent-drafting/{tenant_id}/{project_id}"

        result = cloudinary.uploader.upload(
            file_bytes,
            public_id=document_id,
            folder=folder,
            resource_type="raw",
            context={
                "document_type": document_type,
                "original_filename": original_filename,
                "tenant_id": tenant_id,
                "project_id": project_id
            },
            tags=[tenant_id, project_id, document_type]
        )

        return {
            "url": result.get("secure_url"),
            "public_id": result.get("public_id"),
            "resource_type": result.get("resource_type"),
            "format": result.get("format"),
            "bytes": result.get("bytes"),
            "created_at": result.get("created_at")
        }

    def delete_document(self, public_id: str) -> bool:
        """
        Delete a document from Cloudinary.

        Args:
            public_id: Cloudinary public ID of the document

        Returns:
            True if deleted successfully
        """
        self._ensure_initialized()

        try:
            result = cloudinary.uploader.destroy(public_id, resource_type="raw")
            return result.get("result") == "ok"
        except Exception as e:
            print(f"Warning: Failed to delete from Cloudinary: {e}")
            return False

    def get_document_url(self, public_id: str) -> Optional[str]:
        """
        Get the URL for a document.

        Args:
            public_id: Cloudinary public ID

        Returns:
            Secure URL for the document
        """
        self._ensure_initialized()

        try:
            result = cloudinary.api.resource(public_id, resource_type="raw")
            return result.get("secure_url")
        except Exception:
            return None

    def delete_project_documents(self, tenant_id: str, project_id: str) -> int:
        """
        Delete all documents for a project.

        Args:
            tenant_id: Tenant ID
            project_id: Project ID

        Returns:
            Number of documents deleted
        """
        self._ensure_initialized()

        prefix = f"patent-drafting/{tenant_id}/{project_id}"

        try:
            result = cloudinary.api.delete_resources_by_prefix(
                prefix,
                resource_type="raw"
            )
            return len(result.get("deleted", {}))
        except Exception as e:
            print(f"Warning: Failed to delete project documents: {e}")
            return 0


# Singleton instance
_cloudinary_service: Optional[CloudinaryService] = None


def get_cloudinary_service() -> CloudinaryService:
    """Get or create Cloudinary service singleton."""
    global _cloudinary_service
    if _cloudinary_service is None:
        _cloudinary_service = CloudinaryService()
    return _cloudinary_service
