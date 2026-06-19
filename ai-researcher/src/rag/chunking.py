"""
Intelligent document chunking strategies for RAG.
"""

import re
from typing import List, Optional
from src.core import ChunkedDocument, DocumentMetadata, ChunkingError
from src.observability.logging import get_logger
from src.core import get_settings

logger = get_logger(__name__)


class ChunkingStrategy:
    """Base class for chunking strategies."""

    def chunk(self, text: str, metadata: DocumentMetadata) -> List[ChunkedDocument]:
        """
        Chunk text into documents.

        Args:
            text: Input text to chunk
            metadata: Document metadata

        Returns:
            List of chunked documents
        """
        raise NotImplementedError


class SlidingWindowChunker(ChunkingStrategy):
    """
    Chunks text using sliding window with overlap.
    Best for general-purpose document chunking.
    """

    def __init__(self, chunk_size: int = 1000, overlap: int = 200, min_length: int = 100):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.min_length = min_length
        self.logger = get_logger(__name__)

    def chunk(self, text: str, metadata: DocumentMetadata) -> List[ChunkedDocument]:
        """
        Create chunks using sliding window.

        Args:
            text: Input text
            metadata: Document metadata

        Returns:
            List of chunked documents
        """
        if len(text) < self.min_length:
            self.logger.warning(
                f"Text too short ({len(text)} chars), creating single chunk"
            )
            return [
                ChunkedDocument(
                    chunk_id=f"{metadata.arxiv_id or 'doc'}:0",
                    document_id=metadata.arxiv_id or "unknown",
                    content=text,
                    metadata=metadata,
                    chunk_index=0,
                    total_chunks=1,
                )
            ]

        chunks = []
        text_length = len(text)
        step = self.chunk_size - self.overlap

        chunk_index = 0
        for start in range(0, text_length, step):
            end = min(start + self.chunk_size, text_length)
            chunk_content = text[start:end].strip()

            if len(chunk_content) >= self.min_length:
                chunk_id = f"{metadata.arxiv_id or 'doc'}:{chunk_index}"
                chunks.append(
                    ChunkedDocument(
                        chunk_id=chunk_id,
                        document_id=metadata.arxiv_id or "unknown",
                        content=chunk_content,
                        metadata=metadata,
                        chunk_index=chunk_index,
                        total_chunks=0,  # Will be set after all chunks are created
                    )
                )
                chunk_index += 1

            # Don't create tiny chunks at the end
            if end >= text_length:
                break

        # Update total_chunks
        total = len(chunks)
        for chunk in chunks:
            chunk.total_chunks = total

        self.logger.info(
            f"Created {total} chunks from document",
            document_id=metadata.arxiv_id,
            total_chars=text_length,
            avg_chunk_size=text_length // max(total, 1),
        )

        return chunks


class SemanticChunker(ChunkingStrategy):
    """
    Chunks text based on semantic boundaries (paragraphs, sections).
    Better for preserving document structure.
    """

    def __init__(self, target_chunk_size: int = 1000, min_length: int = 100):
        self.target_chunk_size = target_chunk_size
        self.min_length = min_length
        self.logger = get_logger(__name__)

    def chunk(self, text: str, metadata: DocumentMetadata) -> List[ChunkedDocument]:
        """
        Create chunks based on semantic boundaries.

        Args:
            text: Input text
            metadata: Document metadata

        Returns:
            List of chunked documents
        """
        # Split by double newlines (paragraphs) or section headers
        section_pattern = r"\n\s*\n"
        sections = re.split(section_pattern, text)

        chunks = []
        current_chunk = ""
        chunk_index = 0

        for section in sections:
            section = section.strip()
            if not section:
                continue

            # If adding this section doesn't exceed target size, add it
            if len(current_chunk) + len(section) <= self.target_chunk_size:
                if current_chunk:
                    current_chunk += "\n\n"
                current_chunk += section
            else:
                # Save current chunk if it's large enough
                if len(current_chunk) >= self.min_length:
                    chunk_id = f"{metadata.arxiv_id or 'doc'}:{chunk_index}"
                    chunks.append(
                        ChunkedDocument(
                            chunk_id=chunk_id,
                            document_id=metadata.arxiv_id or "unknown",
                            content=current_chunk,
                            metadata=metadata,
                            chunk_index=chunk_index,
                            total_chunks=0,
                        )
                    )
                    chunk_index += 1

                current_chunk = section

        # Add final chunk
        if len(current_chunk) >= self.min_length:
            chunk_id = f"{metadata.arxiv_id or 'doc'}:{chunk_index}"
            chunks.append(
                ChunkedDocument(
                    chunk_id=chunk_id,
                    document_id=metadata.arxiv_id or "unknown",
                    content=current_chunk,
                    metadata=metadata,
                    chunk_index=chunk_index,
                    total_chunks=0,
                )
            )
            chunk_index += 1

        # Update total_chunks
        total = len(chunks)
        for chunk in chunks:
            chunk.total_chunks = total

        self.logger.info(
            f"Created {total} semantic chunks from document",
            document_id=metadata.arxiv_id,
        )

        return chunks


class ChunkingService:
    """Service for document chunking with configurable strategies."""

    def __init__(self, strategy: Optional[ChunkingStrategy] = None):
        self.settings = get_settings()
        self.strategy = strategy or SlidingWindowChunker(
            chunk_size=self.settings.RAG_CHUNK_SIZE,
            overlap=self.settings.RAG_CHUNK_OVERLAP,
            min_length=self.settings.RAG_MIN_CHUNK_LENGTH,
        )
        self.logger = get_logger(__name__)

    def chunk_document(
        self, text: str, metadata: DocumentMetadata
    ) -> List[ChunkedDocument]:
        """
        Chunk a document using the configured strategy.

        Args:
            text: Document text
            metadata: Document metadata

        Returns:
            List of chunked documents

        Raises:
            ChunkingError: If chunking fails
        """
        try:
            if not text or len(text.strip()) == 0:
                raise ChunkingError("Cannot chunk empty document")

            chunks = self.strategy.chunk(text, metadata)

            if not chunks:
                raise ChunkingError("No chunks generated from document")

            self.logger.info(
                f"Successfully chunked document into {len(chunks)} chunks",
                document_id=metadata.arxiv_id,
            )

            return chunks

        except Exception as e:
            self.logger.error(
                "Document chunking failed",
                exception=e,
                document_id=metadata.arxiv_id,
            )
            raise ChunkingError(f"Failed to chunk document: {str(e)}")

    def set_strategy(self, strategy: ChunkingStrategy) -> None:
        """Set a new chunking strategy."""
        self.strategy = strategy
        self.logger.info(
            f"Chunking strategy changed to {strategy.__class__.__name__}")


# Global instance
_chunking_service = ChunkingService()


def get_chunking_service() -> ChunkingService:
    """Get the global chunking service."""
    return _chunking_service
