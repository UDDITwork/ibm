"""
Request-scoped service factory to prevent data mixing between requests.

This module provides factories that create NEW service instances per request,
avoiding singleton state pollution issues.

IMPORTANT: Use these factories instead of the get_*_service() singleton functions
when processing documents to ensure complete isolation.
"""
import threading
from typing import Optional, Dict, Any
from contextlib import contextmanager

from ..config import get_settings


class RequestScopedServices:
    """
    Container for request-scoped service instances.

    Creates fresh instances for each request to prevent:
    - State pollution between requests
    - Memory leaks from accumulated data
    - Thread safety issues with shared mutable state
    """

    def __init__(
        self,
        tenant_id: str,
        project_id: str,
        vlm_provider: str = "gemini",
        parser_backend: str = "hybrid",
    ):
        """
        Initialize request-scoped services.

        Args:
            tenant_id: Tenant ID for namespace isolation
            project_id: Project ID for namespace isolation
            vlm_provider: VLM provider to use (gemini, claude)
            parser_backend: Parser backend (basic, docling, llamaparse, hybrid)
        """
        self.tenant_id = tenant_id
        self.project_id = project_id
        self.vlm_provider = vlm_provider
        self.parser_backend = parser_backend
        self.settings = get_settings()

        # Lazy-loaded service instances (per-request, not shared)
        self._vector_service = None
        self._vlm_service = None
        self._docling_processor = None
        self._llamaparse_processor = None
        self._advanced_processor = None

        # Track temp files for cleanup
        self._temp_files: list = []
        self._temp_dirs: list = []

    @property
    def namespace(self) -> str:
        """Get isolated namespace for this tenant/project."""
        return f"tenant_{self.tenant_id}_project_{self.project_id}"

    def get_vector_service(self):
        """Get or create vector service for this request."""
        if self._vector_service is None:
            from .vector_service import VectorService
            self._vector_service = VectorService()
        return self._vector_service

    def get_vlm_service(self):
        """Get or create VLM service for this request."""
        if self._vlm_service is None:
            from .vlm_service import VLMService
            self._vlm_service = VLMService(provider=self.vlm_provider)
        return self._vlm_service

    def get_docling_processor(self):
        """Get or create Docling processor for this request."""
        if self._docling_processor is None:
            from .docling_processor import DoclingProcessor
            self._docling_processor = DoclingProcessor(vlm_provider=self.vlm_provider)
        return self._docling_processor

    def get_llamaparse_processor(self):
        """Get or create LlamaParse processor for this request."""
        if self._llamaparse_processor is None:
            from .llamaparse_processor import LlamaParseProcessor
            self._llamaparse_processor = LlamaParseProcessor(
                tier=self.settings.llamaparse_tier
            )
        return self._llamaparse_processor

    def get_advanced_processor(self):
        """Get or create advanced document processor for this request."""
        if self._advanced_processor is None:
            from .advanced_document_processor import AdvancedDocumentProcessor, ParserBackend
            try:
                backend_enum = ParserBackend(self.parser_backend)
            except ValueError:
                backend_enum = ParserBackend.HYBRID

            self._advanced_processor = AdvancedDocumentProcessor(
                backend=backend_enum,
                vlm_provider=self.vlm_provider,
            )
        return self._advanced_processor

    def register_temp_file(self, path: str):
        """Register a temp file for cleanup."""
        self._temp_files.append(path)

    def register_temp_dir(self, path: str):
        """Register a temp directory for cleanup."""
        self._temp_dirs.append(path)

    def cleanup(self):
        """
        Clean up all resources created during this request.

        Call this at the end of request processing to prevent:
        - Memory leaks
        - Temp file accumulation
        - Orphaned resources
        """
        import os
        import shutil

        # Clean up temp files
        for path in self._temp_files:
            try:
                if os.path.exists(path):
                    os.unlink(path)
            except Exception:
                pass

        # Clean up temp directories
        for path in self._temp_dirs:
            try:
                if os.path.exists(path):
                    shutil.rmtree(path)
            except Exception:
                pass

        # Clear references
        self._temp_files.clear()
        self._temp_dirs.clear()
        self._vector_service = None
        self._vlm_service = None
        self._docling_processor = None
        self._llamaparse_processor = None
        self._advanced_processor = None

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - always cleanup."""
        self.cleanup()
        return False  # Don't suppress exceptions


@contextmanager
def request_scoped_services(
    tenant_id: str,
    project_id: str,
    vlm_provider: str = None,
    parser_backend: str = None,
):
    """
    Context manager for request-scoped services.

    Usage:
        with request_scoped_services(tenant_id, project_id) as services:
            processor = services.get_advanced_processor()
            result = await processor.process_document(file_path)
            # All temp files and state cleaned up automatically

    Args:
        tenant_id: Tenant ID for isolation
        project_id: Project ID for isolation
        vlm_provider: Optional VLM provider override
        parser_backend: Optional parser backend override

    Yields:
        RequestScopedServices instance
    """
    settings = get_settings()

    services = RequestScopedServices(
        tenant_id=tenant_id,
        project_id=project_id,
        vlm_provider=vlm_provider or settings.vlm_provider,
        parser_backend=parser_backend or settings.parser_backend,
    )

    try:
        yield services
    finally:
        services.cleanup()


# Thread-local storage for per-request context
_request_context = threading.local()


def set_request_context(tenant_id: str, project_id: str):
    """Set the current request context (thread-local)."""
    _request_context.tenant_id = tenant_id
    _request_context.project_id = project_id


def get_request_context() -> tuple:
    """Get the current request context."""
    return (
        getattr(_request_context, 'tenant_id', None),
        getattr(_request_context, 'project_id', None),
    )


def clear_request_context():
    """Clear the current request context."""
    _request_context.tenant_id = None
    _request_context.project_id = None


class IsolationValidator:
    """
    Validator to ensure data isolation is maintained.

    Use this to add extra safety checks in critical paths.
    """

    @staticmethod
    def validate_namespace_match(
        expected_tenant: str,
        expected_project: str,
        actual_namespace: str,
    ) -> bool:
        """Validate that namespace matches expected tenant/project."""
        expected_namespace = f"tenant_{expected_tenant}_project_{expected_project}"
        return expected_namespace == actual_namespace

    @staticmethod
    def validate_document_ownership(
        document_tenant: str,
        document_project: str,
        request_tenant: str,
        request_project: str,
    ) -> bool:
        """Validate document belongs to the requesting tenant/project."""
        return (
            document_tenant == request_tenant and
            document_project == request_project
        )

    @staticmethod
    def create_isolated_metadata(
        tenant_id: str,
        project_id: str,
        document_id: str,
        **extra_metadata,
    ) -> Dict[str, Any]:
        """Create metadata dict with isolation markers."""
        return {
            "tenant_id": tenant_id,
            "project_id": project_id,
            "document_id": document_id,
            "namespace": f"tenant_{tenant_id}_project_{project_id}",
            **extra_metadata,
        }
