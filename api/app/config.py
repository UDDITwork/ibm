"""Application configuration for production deployment."""
import os
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "USPTO Patent Drafting API"
    debug: bool = False
    port: int = 8080

    # Database - Turso (libsql) - REQUIRED for production
    turso_database_url: str = ""  # libsql://your-db.turso.io
    turso_auth_token: str = ""

    # Database connection settings
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_timeout: int = 30
    db_pool_recycle: int = 1800  # 30 minutes
    db_connect_retries: int = 3
    db_retry_delay: float = 1.0  # seconds

    # Anthropic - REQUIRED
    anthropic_api_key: str = ""

    # Gemini (for VLM diagram understanding)
    gemini_api_key: str = ""

    # LlamaParse (cloud document parsing)
    llamaparse_api_key: str = ""
    llamaparse_tier: str = "agentic_plus"  # fast, cost_effective, agentic, agentic_plus

    # Document Parsing Configuration
    parser_backend: str = "hybrid"  # basic, docling, llamaparse, hybrid
    vlm_provider: str = "gemini"  # gemini, claude
    use_advanced_parser: bool = True

    # Pinecone - REQUIRED for vector search
    pinecone_api_key: str = ""
    pinecone_index_name: str = "patent-drafting"

    # Cloudinary - Document Storage - REQUIRED for production
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""

    # CORS - comma-separated string for env var compatibility
    cors_origins_str: str = "*"

    @property
    def cors_origins(self) -> List[str]:
        """Get CORS origins as a list."""
        return [origin.strip() for origin in self.cors_origins_str.split(",") if origin.strip()]

    def validate_required_settings(self) -> dict:
        """
        Validate all required settings are configured.
        Returns dict of missing settings.
        """
        missing = {}

        # Database is required
        if not self.turso_database_url:
            missing["TURSO_DATABASE_URL"] = "Turso database URL is required"
        if not self.turso_auth_token:
            missing["TURSO_AUTH_TOKEN"] = "Turso auth token is required"

        # Anthropic is required for AI generation
        if not self.anthropic_api_key:
            missing["ANTHROPIC_API_KEY"] = "Anthropic API key is required for patent generation"

        # Cloudinary is required for document storage
        if not self.cloudinary_cloud_name:
            missing["CLOUDINARY_CLOUD_NAME"] = "Cloudinary cloud name is required"
        if not self.cloudinary_api_key:
            missing["CLOUDINARY_API_KEY"] = "Cloudinary API key is required"
        if not self.cloudinary_api_secret:
            missing["CLOUDINARY_API_SECRET"] = "Cloudinary API secret is required"

        # Pinecone is required for semantic search
        if not self.pinecone_api_key:
            missing["PINECONE_API_KEY"] = "Pinecone API key is required for semantic search"

        return missing

    @property
    def is_fully_configured(self) -> bool:
        """Check if all required settings are configured."""
        return len(self.validate_required_settings()) == 0

    @property
    def database_url(self) -> str:
        """Get the Turso database URL with auth token."""
        if not self.turso_database_url or not self.turso_auth_token:
            raise ValueError(
                "Database not configured. Set TURSO_DATABASE_URL and TURSO_AUTH_TOKEN environment variables."
            )
        return f"{self.turso_database_url}?authToken={self.turso_auth_token}"

    @property
    def is_cloud_run(self) -> bool:
        """Check if running on Cloud Run."""
        return os.getenv("K_SERVICE") is not None

    class Config:
        env_file = ".env"
        extra = "allow"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
