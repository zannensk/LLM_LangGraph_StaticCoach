"""
Operational resilience utilities: retry logic, timeouts, circuit breakers
"""
import asyncio
import time
from typing import Callable, Any, Type, Tuple
from functools import wraps
from exceptions import AgentTimeoutError, OllamaConnectionError
from utils.logger import get_logger

logger = get_logger("resilience")


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
):
    """
    Decorator for retrying async functions with exponential backoff
    
    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay in seconds
        max_delay: Maximum delay in seconds
        exponential_base: Base for exponential backoff
        exceptions: Tuple of exception types to catch and retry
        
    Example:
        @retry_with_backoff(max_retries=3, base_delay=1.0)
        async def my_function():
            # function that might fail
            pass
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_retries:
                        logger.error(
                            f"Max retries ({max_retries}) exceeded for {func.__name__}",
                            function=func.__name__,
                            attempts=attempt + 1,
                            error=str(e)
                        )
                        raise
                    
                    # Calculate delay with exponential backoff
                    delay = min(base_delay * (exponential_base ** attempt), max_delay)
                    
                    logger.warning(
                        f"Retry {attempt + 1}/{max_retries} for {func.__name__} after {delay:.2f}s",
                        function=func.__name__,
                        attempt=attempt + 1,
                        delay=delay,
                        error=str(e)
                    )
                    
                    await asyncio.sleep(delay)
            
            # Should not reach here, but just in case
            if last_exception:
                raise last_exception
        
        return wrapper
    return decorator


def timeout_handler(timeout_seconds: float = 30.0):
    """
    Decorator for adding timeout to async functions
    
    Args:
        timeout_seconds: Timeout in seconds
        
    Example:
        @timeout_handler(timeout_seconds=30.0)
        async def my_function():
            # function that might take too long
            pass
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await asyncio.wait_for(
                    func(*args, **kwargs),
                    timeout=timeout_seconds
                )
            except asyncio.TimeoutError:
                logger.error(
                    f"Timeout ({timeout_seconds}s) exceeded for {func.__name__}",
                    function=func.__name__,
                    timeout=timeout_seconds
                )
                raise AgentTimeoutError(
                    f"Operation timed out after {timeout_seconds} seconds",
                    {"function": func.__name__, "timeout": timeout_seconds}
                )
        
        return wrapper
    return decorator


class CircuitBreaker:
    """
    Circuit breaker to prevent cascading failures
    
    States:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Failures exceeded threshold, requests fail immediately
    - HALF_OPEN: Testing if service recovered
    
    Example:
        circuit_breaker = CircuitBreaker(failure_threshold=5, timeout=60.0)
        
        @circuit_breaker.call
        async def risky_operation():
            # operation that might fail
            pass
    """
    
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"
    
    def __init__(
        self,
        failure_threshold: int = 5,
        timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception
    ):
        """
        Initialize circuit breaker
        
        Args:
            failure_threshold: Number of failures before opening circuit
            timeout: Time in seconds before attempting to close circuit
            expected_exception: Exception type that triggers the circuit breaker
        """
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.expected_exception = expected_exception
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = self.CLOSED
    
    def call(self, func: Callable):
        """Decorator to wrap function with circuit breaker"""
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if self.state == self.OPEN:
                if self._should_attempt_reset():
                    self.state = self.HALF_OPEN
                    logger.info(
                        f"Circuit breaker HALF_OPEN for {func.__name__}",
                        function=func.__name__,
                        state=self.state
                    )
                else:
                    logger.warning(
                        f"Circuit breaker OPEN for {func.__name__}, request rejected",
                        function=func.__name__,
                        state=self.state
                    )
                    raise OllamaConnectionError(
                        "Circuit breaker is OPEN, service unavailable",
                        {"function": func.__name__, "state": self.state}
                    )
            
            try:
                result = await func(*args, **kwargs)
                self._on_success()
                return result
            except self.expected_exception as e:
                self._on_failure()
                raise
        
        return wrapper
    
    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset"""
        if self.last_failure_time is None:
            return True
        return (time.time() - self.last_failure_time) >= self.timeout
    
    def _on_success(self):
        """Handle successful call"""
        if self.state == self.HALF_OPEN:
            logger.info("Circuit breaker CLOSED after successful attempt")
            self.state = self.CLOSED
            self.failure_count = 0
    
    def _on_failure(self):
        """Handle failed call"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.state == self.HALF_OPEN:
            logger.warning("Circuit breaker OPEN after failed attempt in HALF_OPEN state")
            self.state = self.OPEN
        elif self.failure_count >= self.failure_threshold:
            logger.warning(
                f"Circuit breaker OPEN after {self.failure_count} failures",
                failure_count=self.failure_count,
                threshold=self.failure_threshold
            )
            self.state = self.OPEN
    
    def reset(self):
        """Manually reset the circuit breaker"""
        logger.info("Circuit breaker manually reset")
        self.state = self.CLOSED
        self.failure_count = 0
        self.last_failure_time = None


# Global circuit breaker instance for Ollama
ollama_circuit_breaker = CircuitBreaker(
    failure_threshold=5,
    timeout=60.0,
    expected_exception=OllamaConnectionError
)


async def safe_ollama_call(ollama_func: Callable, *args, **kwargs) -> Any:
    """
    Safely call Ollama with retry and circuit breaker
    
    Args:
        ollama_func: Async function to call
        *args, **kwargs: Arguments to pass to function
        
    Returns:
        Result from ollama_func
        
    Raises:
        OllamaConnectionError: If connection fails after retries
        AgentTimeoutError: If operation times out
    """
    @retry_with_backoff(
        max_retries=3,
        base_delay=1.0,
        exceptions=(OllamaConnectionError, ConnectionError, TimeoutError)
    )
    @timeout_handler(timeout_seconds=30.0)
    @ollama_circuit_breaker.call
    async def _wrapped_call():
        return await ollama_func(*args, **kwargs)
    
    return await _wrapped_call()
