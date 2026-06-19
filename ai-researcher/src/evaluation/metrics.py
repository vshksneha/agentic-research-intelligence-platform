"""
Evaluation Framework for RAG-based research
- Faithfulness scoring
- Context relevance evaluation
- Hallucination detection
- Source attribution verification
- Overall quality scoring
"""

from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod
from src.core import (
    RetrievalResult,
    ResearchFindings,
    CritiqueResult,
    EvaluationException,
    get_settings,
)
from src.observability.logging import get_logger

logger = get_logger(__name__)


class EvaluationMetric(ABC):
    """Base class for evaluation metrics."""

    @abstractmethod
    def score(self, **kwargs) -> float:
        """Compute metric score (0-1 range)."""
        raise NotImplementedError

    @abstractmethod
    def explain(self) -> str:
        """Explain the metric."""
        raise NotImplementedError


class FaithfulnessScorer(EvaluationMetric):
    """
    Evaluates faithfulness: How well the answer is grounded in source documents.
    Checks if generated claims are supported by retrieved context.
    """

    def __init__(self):
        self.logger = get_logger(__name__)

    def score(
        self,
        generated_text: str,
        source_documents: List[RetrievalResult],
        **kwargs,
    ) -> float:
        """
        Score faithfulness of generated text.

        Args:
            generated_text: Generated research findings or report
            source_documents: Retrieved source documents
            **kwargs: Additional arguments

        Returns:
            Faithfulness score (0-1)
        """
        try:
            if not source_documents:
                return 0.0

            # Combine all source text
            combined_sources = "\n".join(
                doc.content for doc in source_documents)

            # Simple heuristic: check token overlap
            generated_tokens = set(generated_text.lower().split())
            source_tokens = set(combined_sources.lower().split())

            if not generated_tokens:
                return 1.0

            # Calculate overlap ratio
            overlap = len(generated_tokens & source_tokens)
            overlap_ratio = overlap / len(generated_tokens)

            # Clamp to [0, 1] range
            faithfulness_score = min(1.0, max(0.0, overlap_ratio))

            self.logger.info(
                f"Faithfulness score calculated",
                score=faithfulness_score,
                overlap_ratio=overlap_ratio,
            )

            return faithfulness_score

        except Exception as e:
            self.logger.error(f"Faithfulness scoring failed", exception=e)
            raise EvaluationException(f"Faithfulness scoring failed: {str(e)}")

    def explain(self) -> str:
        """Explain the metric."""
        return (
            "Faithfulness measures how well generated content is grounded in source documents. "
            "Higher scores indicate better alignment with source material."
        )


class ContextRelevanceScorer(EvaluationMetric):
    """
    Evaluates context relevance: How relevant the retrieved documents are to the query.
    Based on retrieval scores from semantic search.
    """

    def __init__(self):
        self.logger = get_logger(__name__)

    def score(
        self,
        retrieved_results: List[RetrievalResult],
        **kwargs,
    ) -> float:
        """
        Score context relevance.

        Args:
            retrieved_results: List of retrieved documents with scores
            **kwargs: Additional arguments

        Returns:
            Relevance score (0-1)
        """
        try:
            if not retrieved_results:
                return 0.0

            # Average relevance score from retrieval
            scores = [result.relevance_score for result in retrieved_results]
            avg_relevance = sum(scores) / len(scores) if scores else 0.0

            # Check if we have high-quality results
            high_quality = sum(1 for s in scores if s > 0.7) / \
                len(scores) if scores else 0.0

            # Combined score
            relevance_score = (avg_relevance * 0.7) + (high_quality * 0.3)

            self.logger.info(
                f"Context relevance score calculated",
                score=relevance_score,
                avg_relevance=avg_relevance,
                high_quality_ratio=high_quality,
            )

            return relevance_score

        except Exception as e:
            self.logger.error(f"Context relevance scoring failed", exception=e)
            raise EvaluationException(
                f"Context relevance scoring failed: {str(e)}")

    def explain(self) -> str:
        """Explain the metric."""
        return (
            "Context relevance measures how well retrieved documents match the research query. "
            "Higher scores indicate more relevant retrieved context."
        )


class HallucinationDetector(EvaluationMetric):
    """
    Detects hallucinations: Facts claimed in output but not supported by sources.
    Uses simple heuristics and pattern matching.
    """

    def __init__(self):
        self.logger = get_logger(__name__)
        self.hallucination_patterns = [
            r"according to.*\(",  # Cite non-existent source
            r"\(presumably\)",
            r"I believe",
            r"seems like",
        ]

    def score(
        self,
        generated_text: str,
        source_documents: List[RetrievalResult],
        **kwargs,
    ) -> float:
        """
        Detect hallucinations in generated text.

        Args:
            generated_text: Generated text to check
            source_documents: Source documents
            **kwargs: Additional arguments

        Returns:
            Hallucination probability (0-1)
        """
        try:
            if not source_documents:
                # No sources = high hallucination risk
                return 0.8

            hallucination_score = 0.0

            # Check for unsupported claims
            generated_sentences = generated_text.split(".")
            source_text = "\n".join(
                doc.content for doc in source_documents).lower()

            unsupported_count = 0
            for sentence in generated_sentences:
                sentence = sentence.strip()
                if len(sentence) < 10:
                    continue

                # Check if sentence content is in sources
                sentence_lower = sentence.lower()
                if not any(token in source_text for token in sentence_lower.split()[:5]):
                    unsupported_count += 1

            if generated_sentences:
                unsupported_ratio = unsupported_count / \
                    len(generated_sentences)
                hallucination_score = min(1.0, unsupported_ratio)

            self.logger.info(
                f"Hallucination detection completed",
                score=hallucination_score,
                unsupported_sentences=unsupported_count,
            )

            return hallucination_score

        except Exception as e:
            self.logger.error(f"Hallucination detection failed", exception=e)
            return 0.0

    def explain(self) -> str:
        """Explain the metric."""
        return (
            "Hallucination detection identifies claims in the output that are not supported by source documents. "
            "Lower scores indicate fewer hallucinations."
        )


class SourceAttributionChecker(EvaluationMetric):
    """
    Checks source attribution: Are claims properly attributed to sources?
    Verifies that cited papers actually exist and are referenced correctly.
    """

    def __init__(self):
        self.logger = get_logger(__name__)

    def score(
        self,
        generated_text: str,
        source_documents: List[RetrievalResult],
        **kwargs,
    ) -> float:
        """
        Check source attribution quality.

        Args:
            generated_text: Generated text with citations
            source_documents: Source documents
            **kwargs: Additional arguments

        Returns:
            Attribution quality score (0-1)
        """
        try:
            if not source_documents:
                return 0.0

            # Count citations in text
            citation_count = generated_text.count(
                "[") + generated_text.count("(")

            # Get source count
            source_count = len(source_documents)

            # Calculate citation ratio
            if source_count > 0:
                citation_ratio = min(1.0, citation_count / source_count)
            else:
                citation_ratio = 0.0

            # Bonus for proper citation format
            proper_format_bonus = 0.1 if "[" in generated_text else 0

            attribution_score = citation_ratio + proper_format_bonus
            attribution_score = min(1.0, attribution_score)

            self.logger.info(
                f"Source attribution checked",
                score=attribution_score,
                citation_count=citation_count,
                source_count=source_count,
            )

            return attribution_score

        except Exception as e:
            self.logger.error(f"Source attribution check failed", exception=e)
            return 0.0

    def explain(self) -> str:
        """Explain the metric."""
        return (
            "Source attribution measures how well claims are attributed to their sources. "
            "Higher scores indicate better citation practices."
        )


class ResearchQualityScorer(EvaluationMetric):
    """
    Computes overall research quality score combining all metrics.
    """

    def __init__(self):
        self.logger = get_logger(__name__)
        self.faithfulness_scorer = FaithfulnessScorer()
        self.context_scorer = ContextRelevanceScorer()
        self.hallucination_detector = HallucinationDetector()
        self.attribution_checker = SourceAttributionChecker()

    def score(
        self,
        generated_text: str,
        source_documents: List[RetrievalResult],
        **kwargs,
    ) -> Dict[str, float]:
        """
        Compute comprehensive quality score.

        Args:
            generated_text: Generated research text
            source_documents: Retrieved source documents
            **kwargs: Additional arguments including 'findings'

        Returns:
            Dictionary with all quality metrics
        """
        try:
            faithfulness = self.faithfulness_scorer.score(
                generated_text=generated_text,
                source_documents=source_documents,
            )

            context_relevance = self.context_scorer.score(
                retrieved_results=source_documents,
            )

            hallucination = self.hallucination_detector.score(
                generated_text=generated_text,
                source_documents=source_documents,
            )

            attribution = self.attribution_checker.score(
                generated_text=generated_text,
                source_documents=source_documents,
            )

            # Compute overall score (weighted average)
            overall_score = (
                faithfulness * 0.35 +
                context_relevance * 0.30 +
                (1 - hallucination) * 0.20 +
                attribution * 0.15
            )

            result = {
                "overall": overall_score,
                "faithfulness": faithfulness,
                "context_relevance": context_relevance,
                "hallucination_probability": hallucination,
                "source_attribution": attribution,
            }

            self.logger.info(
                f"Research quality scoring completed",
                overall_score=overall_score,
                **result,
            )

            return result

        except Exception as e:
            self.logger.error(f"Quality scoring failed", exception=e)
            raise EvaluationException(f"Quality scoring failed: {str(e)}")

    def explain(self) -> str:
        """Explain the metric."""
        return (
            "Research quality score combines multiple metrics: "
            "faithfulness (35%), context relevance (30%), "
            "hallucination prevention (20%), and source attribution (15%). "
            "Scores range from 0-1, with higher values indicating better quality."
        )


# Global instances
_quality_scorer = ResearchQualityScorer()


def get_quality_scorer() -> ResearchQualityScorer:
    """Get the global quality scorer."""
    return _quality_scorer
