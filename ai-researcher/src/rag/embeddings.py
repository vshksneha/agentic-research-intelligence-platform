"""
Embeddings generation and management for RAG.
"""

from typing import List, Optional
import numpy as np
from src.core import ChunkedDocument, EmbeddingError, get_settings
from src.observability.logging import get_logger
from src.reliability import retry_with_backoff

logger = get_logger(__name__)


class EmbeddingProvider:
    """
    Interface for embedding providers.
    Supports different embedding models (sentence-transformers, OpenAI, etc.)
    """

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts."""
        raise NotImplementedError

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        embeddings = self.generate_embeddings([text])
        return embeddings[0] if embeddings else []


class SentenceTransformerProvider(EmbeddingProvider):
    """Embedding provider using Sentence Transformers."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """
        Initialize Sentence Transformer provider.

        Args:
            model_name: Name of the model to use
        """
        self.model_name = model_name
        self.logger = get_logger(__name__)

        try:
            from sentence_transformers import SentenceTransformer

            self.logger.info(f"Loading embedding model: {model_name}")
            self.model = SentenceTransformer(model_name)
            self.logger.info(f"Embedding model loaded successfully")
        except ImportError:
            raise EmbeddingError(
                "sentence-transformers package not installed. Install with: pip install sentence-transformers"
            )
        except Exception as e:
            raise EmbeddingError(f"Failed to load embedding model: {str(e)}")

    @retry_with_backoff(max_attempts=3, initial_delay=1.0)
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for texts.

        Args:
            texts: List of texts to embed

        Returns:
            List of embeddings (each as a list of floats)

        Raises:
            EmbeddingError: If embedding generation fails
        """
        try:
            if not texts:
                return []

            self.logger.info(f"Generating embeddings for {len(texts)} texts")

            embeddings = self.model.encode(
                texts,
                batch_size=32,
                show_progress_bar=False,
                convert_to_numpy=False,
            )

            # Ensure embeddings are lists of floats
            embeddings_list = [
                embedding.tolist() if hasattr(embedding, "tolist") else list(embedding)
                for embedding in embeddings
            ]

            self.logger.info(
                f"Successfully generated {len(embeddings_list)} embeddings")
            return embeddings_list

        except Exception as e:
            self.logger.error(f"Failed to generate embeddings", exception=e)
            raise EmbeddingError(f"Failed to generate embeddings: {str(e)}")


class EmbeddingService:
    """Service for managing embeddings."""

    def __init__(self, provider: Optional[EmbeddingProvider] = None):
        self.settings = get_settings()
        self.provider = provider or SentenceTransformerProvider(
            self.settings.EMBEDDING_MODEL
        )
        self.logger = get_logger(__name__)
        self.embedding_cache: dict = {}

    def embed_chunks(self, chunks: List[ChunkedDocument]) -> List[ChunkedDocument]:
        """
        Generate embeddings for document chunks.

        Args:
            chunks: List of chunks to embed

        Returns:
            List of chunks with embedding IDs set

        Raises:
            EmbeddingError: If embedding generation fails
        """
        try:
            if not chunks:
                return []

            # Extract texts to embed
            texts = [chunk.content for chunk in chunks]

            self.logger.info(f"Embedding {len(chunks)} chunks")

            # Generate embeddings
            embeddings = self.provider.generate_embeddings(texts)

            if len(embeddings) != len(chunks):
                raise EmbeddingError(
                    f"Embedding count mismatch: expected {len(chunks)}, got {len(embeddings)}"
                )

            # Attach embeddings to chunks
            for chunk, embedding in zip(chunks, embeddings):
                # Store embedding in cache
                chunk.embedding_id = chunk.chunk_id
                self.embedding_cache[chunk.chunk_id] = embedding

            self.logger.info(f"Successfully embedded {len(chunks)} chunks")
            return chunks

        except Exception as e:
            self.logger.error(f"Failed to embed chunks", exception=e)
            raise

    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed

        Returns:
            Embedding vector

        Raises:
            EmbeddingError: If embedding generation fails
        """
        try:
            embedding = self.provider.generate_embedding(text)
            self.logger.debug(
                f"Generated embedding for text of length {len(text)}")
            return embedding
        except Exception as e:
            self.logger.error(f"Failed to embed text", exception=e)
            raise

    def get_cached_embedding(self, chunk_id: str) -> Optional[List[float]]:
        """Get a cached embedding."""
        return self.embedding_cache.get(chunk_id)

    def clear_cache(self) -> None:
        """Clear the embedding cache."""
        self.embedding_cache.clear()
        self.logger.info("Embedding cache cleared")

    def similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embeddings.

        Args:
            embedding1: First embedding
            embedding2: Second embedding

        Returns:
            Similarity score (0-1)
        """
        try:
            # Convert to numpy arrays
            v1 = np.array(embedding1)
            v2 = np.array(embedding2)

            # Calculate cosine similarity
            dot_product = np.dot(v1, v2)
            norm1 = np.linalg.norm(v1)
            norm2 = np.linalg.norm(v2)

            if norm1 == 0 or norm2 == 0:
                return 0.0

            similarity = dot_product / (norm1 * norm2)
            # Ensure result is in [0, 1] range
            return max(0.0, min(1.0, float(similarity)))

        except Exception as e:
            self.logger.error("Failed to calculate similarity", exception=e)
            return 0.0


# Global instance
_embedding_service = EmbeddingService()


def get_embedding_service() -> EmbeddingService:
    """Get the global embedding service."""
    return _embedding_service
