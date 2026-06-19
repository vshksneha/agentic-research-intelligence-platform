"""
Configuration management for the AI Research Platform.
Handles environment variables, settings, and configuration validation.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "AI Research Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_WORKERS: int = 4

    # LLM Configuration
    GOOGLE_API_KEY: str = ""
    ANTHROPIC_API_KEY: Optional[str] = None
    LLM_MODEL_PRIMARY: str = "gemini-2.5-pro"
    LLM_MODEL_FALLBACK: Optional[str] = None
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 2000
    LLM_REQUEST_TIMEOUT: int = 30

    # RAG Configuration
    RAG_CHUNK_SIZE: int = 1000
    RAG_CHUNK_OVERLAP: int = 200
    RAG_MIN_CHUNK_LENGTH: int = 100
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_BATCH_SIZE: int = 32
    CHROMADB_PATH: str = "./data/chromadb"
    CHROMADB_COLLECTION: str = "research_papers"

    # Retrieval Configuration
    RETRIEVAL_TOP_K: int = 5
    RETRIEVAL_SCORE_THRESHOLD: float = 0.5
    RETRIEVAL_MAX_TOKENS: int = 4000

    # Database Configuration
    DATABASE_URL: str = "sqlite:///./data/research.db"
    MONGODB_URL: Optional[str] = None
    MONGODB_DB_NAME: str = "ai_research"

    # AWS Configuration
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_S3_BUCKET: str = "ai-research-papers"
    AWS_S3_PREFIX: str = "papers/"

    # Azure Configuration
    AZURE_SUBSCRIPTION_ID: Optional[str] = None
    AZURE_RESOURCE_GROUP: str = "ai-research"
    AZURE_STORAGE_ACCOUNT: Optional[str] = None
    AZURE_STORAGE_KEY: Optional[str] = None
    AZURE_COSMOS_ENDPOINT: Optional[str] = None
    AZURE_COSMOS_KEY: Optional[str] = None

    # Observability Configuration
    ENABLE_TRACING: bool = True
    JAEGER_ENDPOINT: str = "http://localhost:6831"
    ENABLE_METRICS: bool = True
    PROMETHEUS_ENABLED: bool = False
    STRUCTURED_LOGGING: bool = True

    # Reliability Configuration
    RETRY_MAX_ATTEMPTS: int = 3
    RETRY_BACKOFF_FACTOR: float = 2.0
    RETRY_INITIAL_DELAY: int = 1
    ENABLE_FALLBACK: bool = True
    FALLBACK_TIMEOUT: int = 30

    # Evaluation Configuration
    ENABLE_EVALUATION: bool = True
    FAITHFULNESS_THRESHOLD: float = 0.7
    RELEVANCE_THRESHOLD: float = 0.6
    HALLUCINATION_DETECTION: bool = True

    # Research Configuration
    DEFAULT_DOMAIN: str = "computer_science"
    MAX_PAPERS_PER_QUERY: int = 20
    ARXIV_MAX_RESULTS: int = 50
    PDF_EXTRACTION_TIMEOUT: int = 60
    MAX_PDF_SIZE_MB: int = 50

    # Feature Flags
    ENABLE_HUMAN_REVIEW: bool = False
    ENABLE_ASYNC_PROCESSING: bool = True
    ENABLE_CACHING: bool = True
    CACHE_TTL_HOURS: int = 24

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Implements lazy loading and caching of settings.
    """
    return Settings()


def validate_settings(settings: Optional[Settings] = None) -> bool:
    """
    Validate critical settings are properly configured.

    Args:
        settings: Settings instance to validate

    Returns:
        True if settings are valid

    Raises:
        ValueError: If critical settings are missing
    """
    if settings is None:
        settings = get_settings()

    # Validate critical API keys
    if not settings.GOOGLE_API_KEY:
        raise ValueError("GOOGLE_API_KEY environment variable is not set")

    # Validate paths
    if not os.path.exists(os.path.dirname(settings.CHROMADB_PATH) or "."):
        os.makedirs(os.path.dirname(settings.CHROMADB_PATH)
                    or ".", exist_ok=True)

    return True
