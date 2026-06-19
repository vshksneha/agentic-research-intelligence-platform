"""
Observability framework for structured logging, tracing, and metrics.
"""

import logging
import json
import time
from typing import Any, Dict, Optional
from datetime import datetime
from contextvars import ContextVar
from pythonjsonlogger import jsonlogger
from src.core import get_settings

# Context variables for distributed tracing
trace_id_var: ContextVar[str] = ContextVar("trace_id", default="")
span_id_var: ContextVar[str] = ContextVar("span_id", default="")
user_id_var: ContextVar[str] = ContextVar("user_id", default="")


class StructuredLogger:
    """Structured logging with contextual information."""

    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self._configure_logger()

    def _configure_logger(self) -> None:
        """Configure structured JSON logging."""
        settings = get_settings()

        if settings.STRUCTURED_LOGGING:
            # JSON logging formatter
            handler = logging.StreamHandler()
            formatter = jsonlogger.JsonFormatter(
                "%(timestamp)s %(level)s %(name)s %(message)s %(trace_id)s %(span_id)s %(user_id)s"
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

        self.logger.setLevel(settings.LOG_LEVEL)

    def _get_context(self) -> Dict[str, Any]:
        """Get current context information."""
        return {
            "trace_id": trace_id_var.get(),
            "span_id": span_id_var.get(),
            "user_id": user_id_var.get(),
            "timestamp": datetime.utcnow().isoformat(),
        }

    def info(self, message: str, **kwargs) -> None:
        """Log info level message with context."""
        context = self._get_context()
        context.update(kwargs)
        self.logger.info(message, extra=context)

    def error(self, message: str, exception: Optional[Exception] = None, **kwargs) -> None:
        """Log error level message with context."""
        context = self._get_context()
        context.update(kwargs)
        if exception:
            context["exception"] = str(exception)
            context["exception_type"] = type(exception).__name__
        self.logger.error(message, extra=context, exc_info=exception)

    def warning(self, message: str, **kwargs) -> None:
        """Log warning level message with context."""
        context = self._get_context()
        context.update(kwargs)
        self.logger.warning(message, extra=context)

    def debug(self, message: str, **kwargs) -> None:
        """Log debug level message with context."""
        context = self._get_context()
        context.update(kwargs)
        self.logger.debug(message, extra=context)


class ExecutionTracer:
    """Tracer for agent execution spans."""

    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.logger = StructuredLogger(f"{__name__}.{agent_name}")
        self.spans: Dict[str, Dict[str, Any]] = {}

    def start_span(self, span_name: str) -> str:
        """Start a new execution span."""
        span_id = f"{self.agent_name}:{span_name}:{int(time.time() * 1000)}"
        self.spans[span_id] = {
            "name": span_name,
            "start_time": time.time(),
            "attributes": {},
        }
        self.logger.debug(f"Span started: {span_name}", span_id=span_id)
        return span_id

    def end_span(self, span_id: str, attributes: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """End an execution span."""
        if span_id not in self.spans:
            self.logger.warning(f"Span not found: {span_id}")
            return {}

        span = self.spans[span_id]
        span["end_time"] = time.time()
        span["duration_ms"] = (span["end_time"] - span["start_time"]) * 1000

        if attributes:
            span["attributes"] = attributes

        self.logger.debug(
            f"Span ended: {span['name']}",
            span_id=span_id,
            duration_ms=span["duration_ms"],
        )

        return span

    def get_all_spans(self) -> Dict[str, Dict[str, Any]]:
        """Get all recorded spans."""
        return self.spans.copy()


class MetricsCollector:
    """Collects metrics for monitoring and observability."""

    def __init__(self):
        self.logger = StructuredLogger(__name__)
        self.metrics: Dict[str, Any] = {
            "request_count": 0,
            "error_count": 0,
            "total_tokens": 0,
            "total_cost": 0.0,
            "latencies": [],
        }

    def record_request(self, execution_id: str, **metadata) -> None:
        """Record API request."""
        self.metrics["request_count"] += 1
        self.logger.info(
            "Request recorded",
            execution_id=execution_id,
            request_count=self.metrics["request_count"],
            **metadata,
        )

    def record_error(self, execution_id: str, error: str, **metadata) -> None:
        """Record error occurrence."""
        self.metrics["error_count"] += 1
        self.logger.error(
            "Error recorded",
            execution_id=execution_id,
            error=error,
            error_count=self.metrics["error_count"],
            **metadata,
        )

    def record_tokens(self, execution_id: str, tokens: int, cost: float, **metadata) -> None:
        """Record token usage and cost."""
        self.metrics["total_tokens"] += tokens
        self.metrics["total_cost"] += cost
        self.logger.info(
            "Tokens recorded",
            execution_id=execution_id,
            tokens=tokens,
            cost=cost,
            total_tokens=self.metrics["total_tokens"],
            total_cost=self.metrics["total_cost"],
            **metadata,
        )

    def record_latency(self, execution_id: str, latency_ms: float, phase: str, **metadata) -> None:
        """Record execution latency."""
        self.metrics["latencies"].append(
            {"latency_ms": latency_ms, "phase": phase})
        self.logger.info(
            "Latency recorded",
            execution_id=execution_id,
            latency_ms=latency_ms,
            phase=phase,
            **metadata,
        )

    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics snapshot."""
        return {
            **self.metrics,
            "average_latency_ms": (
                sum(m["latency_ms"] for m in self.metrics["latencies"]) /
                len(self.metrics["latencies"])
                if self.metrics["latencies"]
                else 0
            ),
            "error_rate": (
                self.metrics["error_count"] / self.metrics["request_count"]
                if self.metrics["request_count"] > 0
                else 0
            ),
        }


# Global instances
_metrics_collector = MetricsCollector()


def get_logger(name: str) -> StructuredLogger:
    """Get a structured logger instance."""
    return StructuredLogger(name)


def get_tracer(agent_name: str) -> ExecutionTracer:
    """Get an execution tracer instance."""
    return ExecutionTracer(agent_name)


def get_metrics_collector() -> MetricsCollector:
    """Get the global metrics collector."""
    return _metrics_collector


def set_trace_context(trace_id: str, span_id: str, user_id: str = "") -> None:
    """Set the distributed tracing context."""
    trace_id_var.set(trace_id)
    span_id_var.set(span_id)
    user_id_var.set(user_id)


def get_trace_context() -> Dict[str, str]:
    """Get the current distributed tracing context."""
    return {
        "trace_id": trace_id_var.get(),
        "span_id": span_id_var.get(),
        "user_id": user_id_var.get(),
    }
