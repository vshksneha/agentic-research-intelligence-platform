"""Evaluation framework for RAG-based research."""
from .metrics import (
    EvaluationMetric,
    FaithfulnessScorer,
    ContextRelevanceScorer,
    HallucinationDetector,
    SourceAttributionChecker,
    ResearchQualityScorer,
    get_quality_scorer,
)

__all__ = [
    "EvaluationMetric",
    "FaithfulnessScorer",
    "ContextRelevanceScorer",
    "HallucinationDetector",
    "SourceAttributionChecker",
    "ResearchQualityScorer",
    "get_quality_scorer",
]
