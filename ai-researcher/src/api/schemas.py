"""
Pydantic models and schemas for FastAPI
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from src.core import (
    ResearchDomain,
    ResearchReport,
    CritiqueResult,
    ExecutionMetrics,
    AgentTrace,
)


class ResearchRequestSchema(BaseModel):
    """Research request schema for API."""
    research_topic: str = Field(..., min_length=3, max_length=500)
    domain: Optional[str] = Field(default="computer_science")
    num_papers: int = Field(default=10, ge=1, le=50)
    max_iterations: int = Field(default=5, ge=1, le=20)
    enable_critique: bool = Field(default=True)
    enable_async: bool = Field(default=False)


class ResearchResponseSchema(BaseModel):
    """Research response schema for API."""
    execution_id: str
    status: str
    research_report: Optional[Dict[str, Any]] = None
    metrics: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class HealthCheckSchema(BaseModel):
    """Health check response schema."""
    status: str
    version: str
    components: Dict[str, bool]


class ExecutionStatusSchema(BaseModel):
    """Execution status schema."""
    execution_id: str
    status: str
    progress: int = Field(ge=0, le=100)
    current_phase: Optional[str] = None


class ErrorResponseSchema(BaseModel):
    """Error response schema."""
    error: str
    detail: Optional[str] = None
    timestamp: str
