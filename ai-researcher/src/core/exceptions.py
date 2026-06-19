"""
Core exception types for the AI Research Platform.
"""


class AIResearchException(Exception):
    """Base exception for AI Research Platform."""
    pass


class ConfigurationError(AIResearchException):
    """Raised when configuration is invalid."""
    pass


class RAGException(AIResearchException):
    """Base exception for RAG operations."""
    pass


class DocumentIngestionError(RAGException):
    """Raised when document ingestion fails."""
    pass


class ChunkingError(RAGException):
    """Raised when document chunking fails."""
    pass


class EmbeddingError(RAGException):
    """Raised when embedding generation fails."""
    pass


class RetrievalError(RAGException):
    """Raised when semantic retrieval fails."""
    pass


class AgentException(AIResearchException):
    """Base exception for agent operations."""
    pass


class AgentExecutionError(AgentException):
    """Raised when agent execution fails."""
    pass


class PlanningError(AgentException):
    """Raised when planning fails."""
    pass


class ResearchError(AgentException):
    """Raised when research execution fails."""
    pass


class EvaluationException(AIResearchException):
    """Base exception for evaluation operations."""
    pass


class FaithfulnessCheckError(EvaluationException):
    """Raised when faithfulness check fails."""
    pass


class HallucinationDetectionError(EvaluationException):
    """Raised when hallucination detection fails."""
    pass


class ReliabilityException(AIResearchException):
    """Base exception for reliability features."""
    pass


class RetryExhaustedError(ReliabilityException):
    """Raised when all retry attempts are exhausted."""
    pass


class FallbackError(ReliabilityException):
    """Raised when fallback mechanisms fail."""
    pass


class LLMException(AIResearchException):
    """Base exception for LLM operations."""
    pass


class LLMNotAvailableError(LLMException):
    """Raised when LLM is not available."""
    pass


class LLMRateLimitError(LLMException):
    """Raised when LLM rate limit is exceeded."""
    pass


class ObservabilityException(AIResearchException):
    """Base exception for observability operations."""
    pass


class TracingError(ObservabilityException):
    """Raised when tracing fails."""
    pass
