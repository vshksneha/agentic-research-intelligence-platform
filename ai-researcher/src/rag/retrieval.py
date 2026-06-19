"""
Vector database integration and semantic retrieval using ChromaDB.
"""

import os
from typing import List, Optional
from src.core import (
    ChunkedDocument,
    RetrievalResult,
    DocumentMetadata,
    RetrievalError,
    get_settings,
)
from src.observability.logging import get_logger
from src.rag.embeddings import get_embedding_service

logger = get_logger(__name__)


class VectorStore:
    """Abstract base class for vector store implementations."""

    def add_documents(self, documents: List[ChunkedDocument]) -> None:
        """Add documents to vector store."""
        raise NotImplementedError

    def search(self, query: str, top_k: int = 5) -> List[RetrievalResult]:
        """Search for similar documents."""
        raise NotImplementedError

    def delete(self, ids: List[str]) -> None:
        """Delete documents by ID."""
        raise NotImplementedError

    def clear(self) -> None:
        """Clear all documents."""
        raise NotImplementedError


class ChromaDBStore(VectorStore):
    """ChromaDB vector store implementation."""

    def __init__(self, collection_name: str = "research_papers", persist_path: str = "./data/chromadb"):
        self.collection_name = collection_name
        self.persist_path = persist_path
        self.logger = get_logger(__name__)
        self.embedding_service = get_embedding_service()

        try:
            import chromadb

            # Create persistent client
            os.makedirs(persist_path, exist_ok=True)
            self.client = chromadb.PersistentClient(path=persist_path)

            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"},
            )

            self.logger.info(
                f"ChromaDB collection initialized: {collection_name}")

        except ImportError:
            raise RetrievalError(
                "chromadb package not installed. Install with: pip install chromadb"
            )
        except Exception as e:
            raise RetrievalError(f"Failed to initialize ChromaDB: {str(e)}")

    def add_documents(self, documents: List[ChunkedDocument]) -> None:
        """
        Add documents to ChromaDB.

        Args:
            documents: List of chunked documents with embeddings

        Raises:
            RetrievalError: If adding documents fails
        """
        try:
            if not documents:
                self.logger.warning("No documents to add")
                return

            # Prepare data for ChromaDB
            ids = []
            embeddings = []
            documents_list = []
            metadatas = []

            for doc in documents:
                ids.append(doc.chunk_id)
                documents_list.append(doc.content)

                # Get embedding from cache or generate
                embedding = self.embedding_service.get_cached_embedding(
                    doc.chunk_id)
                if embedding:
                    embeddings.append(embedding)
                else:
                    # Generate embedding if not cached
                    embedding = self.embedding_service.embed_text(doc.content)
                    embeddings.append(embedding)

                # Prepare metadata
                metadata = {
                    "title": doc.metadata.title,
                    "source_url": doc.metadata.source_url,
                    "arxiv_id": doc.metadata.arxiv_id or "unknown",
                    "chunk_index": doc.chunk_index,
                    "total_chunks": doc.total_chunks,
                }
                if doc.metadata.publication_date:
                    metadata["publication_date"] = doc.metadata.publication_date.isoformat()

                metadatas.append(metadata)

            # Add to ChromaDB
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents_list,
                metadatas=metadatas,
            )

            self.logger.info(f"Added {len(documents)} documents to ChromaDB")

        except Exception as e:
            self.logger.error(
                f"Failed to add documents to ChromaDB", exception=e)
            raise RetrievalError(
                f"Failed to add documents to ChromaDB: {str(e)}")

    def search(self, query: str, top_k: int = 5, score_threshold: float = 0.5) -> List[RetrievalResult]:
        """
        Search for similar documents using semantic similarity.

        Args:
            query: Query text
            top_k: Number of top results to return
            score_threshold: Minimum similarity score threshold

        Returns:
            List of retrieval results

        Raises:
            RetrievalError: If search fails
        """
        try:
            self.logger.info(f"Searching for: {query[:100]}...")

            # Generate query embedding
            query_embedding = self.embedding_service.embed_text(query)

            # Search in ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=["embeddings", "documents", "metadatas", "distances"],
            )

            retrieval_results = []

            if results and results["ids"] and results["ids"][0]:
                for i, (chunk_id, content, metadata, distance) in enumerate(
                    zip(
                        results["ids"][0],
                        results["documents"][0],
                        results["metadatas"][0],
                        results["distances"][0],
                    )
                ):
                    # Convert distance to similarity score (ChromaDB uses cosine distance)
                    # Distance 0 = identical, distance 2 = opposite
                    similarity_score = 1 - (distance / 2) if distance else 0

                    # Filter by threshold
                    if similarity_score < score_threshold:
                        self.logger.debug(
                            f"Skipping result below threshold: {similarity_score}"
                        )
                        continue

                    # Reconstruct metadata
                    doc_metadata = DocumentMetadata(
                        source_url=metadata.get("source_url", ""),
                        title=metadata.get("title", "Unknown"),
                        arxiv_id=metadata.get("arxiv_id"),
                    )

                    result = RetrievalResult(
                        chunk_id=chunk_id,
                        content=content,
                        metadata=doc_metadata,
                        relevance_score=similarity_score,
                        distance=distance,
                    )
                    retrieval_results.append(result)

            self.logger.info(
                f"Found {len(retrieval_results)} relevant results")
            return retrieval_results

        except Exception as e:
            self.logger.error(f"Search failed", exception=e)
            raise RetrievalError(f"Search failed: {str(e)}")

    def delete(self, ids: List[str]) -> None:
        """Delete documents by ID."""
        try:
            self.collection.delete(ids=ids)
            self.logger.info(f"Deleted {len(ids)} documents from ChromaDB")
        except Exception as e:
            self.logger.error(f"Failed to delete documents", exception=e)
            raise RetrievalError(f"Failed to delete documents: {str(e)}")

    def clear(self) -> None:
        """Clear all documents from collection."""
        try:
            self.collection.delete(where={})  # Delete all
            self.logger.info("Cleared ChromaDB collection")
        except Exception as e:
            self.logger.error(f"Failed to clear collection", exception=e)
            raise RetrievalError(f"Failed to clear collection: {str(e)}")

    def get_collection_size(self) -> int:
        """Get number of documents in collection."""
        try:
            return self.collection.count()
        except Exception as e:
            self.logger.error(f"Failed to get collection size", exception=e)
            return 0


class RetrievalService:
    """Service for document retrieval from vector store."""

    def __init__(self, vector_store: Optional[VectorStore] = None):
        self.settings = get_settings()
        self.vector_store = vector_store or ChromaDBStore(
            collection_name=self.settings.CHROMADB_COLLECTION,
            persist_path=self.settings.CHROMADB_PATH,
        )
        self.logger = get_logger(__name__)

    def add_documents(self, documents: List[ChunkedDocument]) -> None:
        """Add documents to retrieval service."""
        self.vector_store.add_documents(documents)

    def retrieve_context(
        self, query: str, top_k: Optional[int] = None, max_tokens: Optional[int] = None
    ) -> List[RetrievalResult]:
        """
        Retrieve relevant context for a query.

        Args:
            query: Query text
            top_k: Number of results to return
            max_tokens: Maximum tokens in context (for LLM constraints)

        Returns:
            List of retrieval results
        """
        if top_k is None:
            top_k = self.settings.RETRIEVAL_TOP_K
        if max_tokens is None:
            max_tokens = self.settings.RETRIEVAL_MAX_TOKENS

        results = self.vector_store.search(
            query=query,
            top_k=top_k,
            score_threshold=self.settings.RETRIEVAL_SCORE_THRESHOLD,
        )

        # Enforce token limit
        total_tokens = 0
        filtered_results = []

        for result in results:
            # Rough estimate: 1 token ≈ 4 characters
            result_tokens = len(result.content) // 4
            if total_tokens + result_tokens <= max_tokens:
                total_tokens += result_tokens
                filtered_results.append(result)
            else:
                self.logger.debug(
                    f"Skipping result due to token limit",
                    total_tokens=total_tokens,
                    max_tokens=max_tokens,
                )

        self.logger.info(
            f"Retrieved {len(filtered_results)} relevant documents",
            total_tokens=total_tokens,
        )

        return filtered_results


# Global instance
_retrieval_service = RetrievalService()


def get_retrieval_service() -> RetrievalService:
    """Get the global retrieval service."""
    return _retrieval_service
