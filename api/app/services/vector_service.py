"""Vector database service using Pinecone."""
from typing import List, Dict, Any, Optional
from pinecone import Pinecone, ServerlessSpec
from sentence_transformers import SentenceTransformer

from ..config import get_settings

settings = get_settings()


class VectorService:
    """Service for managing vector embeddings with Pinecone."""

    def __init__(self):
        """Initialize Pinecone client and embedding model."""
        self.pc = None
        self.index = None
        self.model = None
        self._initialized = False

    def _ensure_initialized(self):
        """Lazy initialization of Pinecone and model."""
        if self._initialized:
            return

        if not settings.pinecone_api_key:
            raise ValueError("PINECONE_API_KEY not configured")

        # Initialize Pinecone
        self.pc = Pinecone(api_key=settings.pinecone_api_key)

        # Create index if it doesn't exist
        existing_indexes = [idx.name for idx in self.pc.list_indexes()]

        if settings.pinecone_index_name not in existing_indexes:
            self.pc.create_index(
                name=settings.pinecone_index_name,
                dimension=384,  # all-MiniLM-L6-v2 dimension
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region="us-east-1"
                )
            )

        self.index = self.pc.Index(settings.pinecone_index_name)

        # Initialize embedding model
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

        self._initialized = True

    def get_namespace(self, tenant_id: str, project_id: str) -> str:
        """Generate isolated namespace for tenant/project combination."""
        return f"tenant_{tenant_id}_project_{project_id}"

    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for text."""
        self._ensure_initialized()
        embedding = self.model.encode(text)
        return embedding.tolist()

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        self._ensure_initialized()
        embeddings = self.model.encode(texts)
        return embeddings.tolist()

    def upsert_document(
        self,
        tenant_id: str,
        project_id: str,
        document_id: str,
        chunks: List[str],
        metadata: Optional[Dict[str, Any]] = None
    ) -> int:
        """
        Upsert document chunks to Pinecone.

        Args:
            tenant_id: Tenant ID for namespace isolation
            project_id: Project ID for namespace isolation
            document_id: Document ID
            chunks: List of text chunks to embed
            metadata: Additional metadata for each chunk

        Returns:
            Number of vectors upserted
        """
        self._ensure_initialized()

        namespace = self.get_namespace(tenant_id, project_id)
        embeddings = self.embed_texts(chunks)

        vectors = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            vector_id = f"{document_id}_chunk_{i}"
            vector_metadata = {
                "document_id": document_id,
                "chunk_index": i,
                "text": chunk[:1000],  # Store truncated text in metadata
                **(metadata or {})
            }
            vectors.append({
                "id": vector_id,
                "values": embedding,
                "metadata": vector_metadata
            })

        # Upsert in batches of 100
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            self.index.upsert(vectors=batch, namespace=namespace)

        return len(vectors)

    def query(
        self,
        tenant_id: str,
        project_id: str,
        query_text: str,
        top_k: int = 10,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Query similar documents.

        Args:
            tenant_id: Tenant ID for namespace isolation
            project_id: Project ID for namespace isolation
            query_text: Text to search for
            top_k: Number of results to return
            filter_dict: Optional metadata filter

        Returns:
            List of matching results with scores and metadata
        """
        self._ensure_initialized()

        namespace = self.get_namespace(tenant_id, project_id)
        query_embedding = self.embed_text(query_text)

        results = self.index.query(
            vector=query_embedding,
            top_k=top_k,
            namespace=namespace,
            filter=filter_dict,
            include_metadata=True
        )

        return [
            {
                "id": match.id,
                "score": match.score,
                "metadata": match.metadata
            }
            for match in results.matches
        ]

    def delete_document(
        self,
        tenant_id: str,
        project_id: str,
        document_id: str
    ):
        """Delete all vectors for a document."""
        self._ensure_initialized()

        namespace = self.get_namespace(tenant_id, project_id)

        # Delete by metadata filter
        self.index.delete(
            namespace=namespace,
            filter={"document_id": document_id}
        )

    def delete_namespace(self, tenant_id: str, project_id: str):
        """Delete entire namespace (all vectors for a project)."""
        self._ensure_initialized()

        namespace = self.get_namespace(tenant_id, project_id)
        self.index.delete(namespace=namespace, delete_all=True)


# Singleton instance
_vector_service: Optional[VectorService] = None


def get_vector_service() -> VectorService:
    """Get or create vector service singleton."""
    global _vector_service
    if _vector_service is None:
        _vector_service = VectorService()
    return _vector_service
