"""
Reliability features: retry logic, fallback mechanisms, and error handling.
"""

import asyncio
import time
from typing import Any, Callable, Optional, TypeVar, Union
from functools import wraps
from src.core import (
    RetryExhaustedError,
    FallbackError,
    LLMRateLimitError,
    LLMNotAvailableError,
)
from src.observability.logging import get_logger

T = TypeVar("T")
logger = get_logger(__name__)


class RetryConfig:
    """Configuration for retry behavior."""

    def __init__(
        self,
        max_attempts: int = 3,
        backoff_factor: float = 2.0,
        initial_delay: float = 1.0,
        max_delay: float = 60.0,
        retryable_exceptions: tuple = (Exception,),
    ):
        self.max_attempts = max_attempts
        self.backoff_factor = backoff_factor
        self.initial_delay = initial_delay
        self.max_delay = max_delay
        self.retryable_exceptions = retryable_exceptions

    def get_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number."""
        delay = self.initial_delay * (self.backoff_factor ** attempt)
        return min(delay, self.max_delay)


def retry_with_backoff(
    max_attempts: int = 3,
    backoff_factor: float = 2.0,
    initial_delay: float = 1.0,
    retryable_exceptions: tuple = (Exception,),
) -> Callable:
    """
    Decorator for retry logic with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts
        backoff_factor: Exponential backoff multiplier
        initial_delay: Initial delay in seconds
        retryable_exceptions: Tuple of exception types to retry on

    Returns:
        Decorated function with retry logic
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> T:
            config = RetryConfig(
                max_attempts=max_attempts,
                backoff_factor=backoff_factor,
                initial_delay=initial_delay,
                retryable_exceptions=retryable_exceptions,
            )

            last_exception: Optional[Exception] = None

            for attempt in range(config.max_attempts):
                try:
                    logger.info(
                        f"Executing {func.__name__}",
                        attempt=attempt + 1,
                        max_attempts=config.max_attempts,
                    )
                    return func(*args, **kwargs)
                except config.retryable_exceptions as e:
                    last_exception = e

                    if attempt < config.max_attempts - 1:
                        delay = config.get_delay(attempt)
                        logger.warning(
                            f"Attempt {attempt + 1} failed, retrying in {delay}s",
                            error=str(e),
                            attempt=attempt + 1,
                        )
                        time.sleep(delay)
                    else:
                        logger.error(
                            f"All {config.max_attempts} attempts exhausted",
                            error=str(e),
                        )

            raise RetryExhaustedError(
                f"Function {func.__name__} failed after {config.max_attempts} attempts: {str(last_exception)}"
            )

        return wrapper

    return decorator


async def async_retry_with_backoff(
    max_attempts: int = 3,
    backoff_factor: float = 2.0,
    initial_delay: float = 1.0,
    retryable_exceptions: tuple = (Exception,),
) -> Callable:
    """
    Decorator for async retry logic with exponential backoff.

    Args:
        max_attempts: Maximum number of retry attempts
        backoff_factor: Exponential backoff multiplier
        initial_delay: Initial delay in seconds
        retryable_exceptions: Tuple of exception types to retry on

    Returns:
        Decorated async function with retry logic
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            config = RetryConfig(
                max_attempts=max_attempts,
                backoff_factor=backoff_factor,
                initial_delay=initial_delay,
                retryable_exceptions=retryable_exceptions,
            )

            last_exception: Optional[Exception] = None

            for attempt in range(config.max_attempts):
                try:
                    logger.info(
                        f"Executing async {func.__name__}",
                        attempt=attempt + 1,
                        max_attempts=config.max_attempts,
                    )
                    return await func(*args, **kwargs)
                except config.retryable_exceptions as e:
                    last_exception = e

                    if attempt < config.max_attempts - 1:
                        delay = config.get_delay(attempt)
                        logger.warning(
                            f"Async attempt {attempt + 1} failed, retrying in {delay}s",
                            error=str(e),
                            attempt=attempt + 1,
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(
                            f"All {config.max_attempts} async attempts exhausted",
                            error=str(e),
                        )

            raise RetryExhaustedError(
                f"Async function {func.__name__} failed after {config.max_attempts} attempts: {str(last_exception)}"
            )

        return wrapper

    return decorator


class FallbackHandler:
    """Handles fallback mechanisms for critical operations."""

    def __init__(self):
        self.logger = get_logger(__name__)
        self.fallback_strategies: dict = {}

    def register_fallback(
        self,
        key: str,
        strategy: Callable[..., Any],
        condition: Optional[Callable[[Exception], bool]] = None,
    ) -> None:
        """
        Register a fallback strategy.

        Args:
            key: Unique key for the fallback
            strategy: Callable to execute as fallback
            condition: Optional condition to check if fallback should execute
        """
        self.fallback_strategies[key] = {
            "strategy": strategy,
            "condition": condition or (lambda e: True),
        }
        self.logger.info(f"Fallback strategy registered: {key}")

    def execute_with_fallback(
        self,
        key: str,
        primary: Callable[..., T],
        *args: Any,
        **kwargs: Any,
    ) -> T:
        """
        Execute function with fallback mechanism.

        Args:
            key: Key of registered fallback strategy
            primary: Primary function to execute
            *args: Arguments for primary function
            **kwargs: Keyword arguments for primary function

        Returns:
            Result from primary or fallback function

        Raises:
            FallbackError: If both primary and fallback fail
        """
        try:
            self.logger.info(f"Executing primary function for {key}")
            return primary(*args, **kwargs)
        except Exception as primary_error:
            self.logger.warning(
                f"Primary function failed for {key}, attempting fallback",
                error=str(primary_error),
            )

            if key not in self.fallback_strategies:
                raise FallbackError(
                    f"No fallback strategy registered for {key}")

            strategy_info = self.fallback_strategies[key]
            if not strategy_info["condition"](primary_error):
                self.logger.error(
                    f"Fallback condition not met for {key}",
                    error=str(primary_error),
                )
                raise

            try:
                self.logger.info(f"Executing fallback strategy for {key}")
                return strategy_info["strategy"](*args, **kwargs)
            except Exception as fallback_error:
                self.logger.error(
                    f"Fallback strategy failed for {key}",
                    primary_error=str(primary_error),
                    fallback_error=str(fallback_error),
                )
                raise FallbackError(
                    f"Both primary and fallback failed for {key}: {str(fallback_error)}"
                )


class CircuitBreaker:
    """Circuit breaker pattern for fault tolerance."""

    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time: Optional[float] = None
        self.state = "closed"  # closed, open, half-open
        self.logger = get_logger(__name__)

    def call(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """
        Execute function through circuit breaker.

        Args:
            func: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Function result

        Raises:
            Exception: If circuit is open or function fails
        """
        if self.state == "open":
            if self._should_attempt_reset():
                self.state = "half-open"
                self.logger.info("Circuit breaker entering half-open state")
            else:
                raise Exception("Circuit breaker is open")

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise

    def _on_success(self) -> None:
        """Handle successful execution."""
        self.failure_count = 0
        self.state = "closed"
        self.logger.info("Circuit breaker reset to closed state")

    def _on_failure(self) -> None:
        """Handle failed execution."""
        self.failure_count += 1
        self.last_failure_time = time.time()

        if self.failure_count >= self.failure_threshold:
            self.state = "open"
            self.logger.warning(
                f"Circuit breaker opened after {self.failure_count} failures"
            )

    def _should_attempt_reset(self) -> bool:
        """Check if circuit should attempt reset."""
        if self.last_failure_time is None:
            return False

        time_since_failure = time.time() - self.last_failure_time
        return time_since_failure >= self.recovery_timeout


# Global fallback handler
_fallback_handler = FallbackHandler()


def get_fallback_handler() -> FallbackHandler:
    """Get the global fallback handler."""
    return _fallback_handler
