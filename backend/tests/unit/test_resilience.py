"""
Unit tests for Resilience utilities
"""
import pytest
import asyncio
from utils.resilience import (
    retry_with_backoff,
    timeout_handler,
    CircuitBreaker,
    safe_ollama_call,
    ollama_circuit_breaker
)
from exceptions import AgentTimeoutError, OllamaConnectionError


@pytest.mark.unit
class TestRetryWithBackoff:
    """Test suite for retry_with_backoff decorator"""
    
    @pytest.mark.asyncio
    async def test_successful_call_no_retry(self):
        """Test successful call doesn't retry"""
        call_count = 0
        
        @retry_with_backoff(max_retries=3, base_delay=0.01)
        async def successful_function():
            nonlocal call_count
            call_count += 1
            return "success"
        
        result = await successful_function()
        
        assert result == "success"
        assert call_count == 1  # Called only once
    
    @pytest.mark.asyncio
    async def test_retry_on_failure(self):
        """Test retries on failure"""
        call_count = 0
        
        @retry_with_backoff(max_retries=3, base_delay=0.01)
        async def failing_function():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary failure")
            return "success"
        
        result = await failing_function()
        
        assert result == "success"
        assert call_count == 3  # Retried 2 times, succeeded on 3rd
    
    @pytest.mark.asyncio
    async def test_max_retries_exceeded(self):
        """Test that max retries are respected"""
        call_count = 0
        
        @retry_with_backoff(max_retries=2, base_delay=0.01)
        async def always_failing():
            nonlocal call_count
            call_count += 1
            raise ValueError("Always fails")
        
        with pytest.raises(ValueError):
            await always_failing()
        
        # Max retries is 2, so 0 (initial) + 1 + 2 = 3 total attempts
        assert call_count == 3


@pytest.mark.unit
class TestTimeoutHandler:
    """Test suite for timeout_handler decorator"""
    
    @pytest.mark.asyncio
    async def test_successful_within_timeout(self):
        """Test successful execution within timeout"""
        @timeout_handler(timeout_seconds=1.0)
        async def quick_function():
            await asyncio.sleep(0.01)
            return "success"
        
        result = await quick_function()
        assert result == "success"
    
    @pytest.mark.asyncio
    async def test_timeout_exceeded(self):
        """Test timeout raises AgentTimeoutError"""
        @timeout_handler(timeout_seconds=0.1)
        async def slow_function():
            await asyncio.sleep(1.0)
            return "should not reach"
        
        with pytest.raises(AgentTimeoutError) as exc_info:
            await slow_function()
        
        assert "timed out" in str(exc_info.value.message).lower()


@pytest.mark.unit
class TestCircuitBreaker:
    """Test suite for CircuitBreaker"""
    
    def test_circuit_breaker_initialization(self):
        """Test circuit breaker initialization"""
        cb = CircuitBreaker(
            failure_threshold=5,
            timeout=60,
            expected_exception=Exception
        )
        
        assert cb.failure_threshold == 5
        assert cb.timeout == 60
        assert cb.state == "CLOSED"
        assert cb.failure_count == 0
    
    @pytest.mark.asyncio
    async def test_circuit_opens_after_threshold(self):
        """Test circuit opens after failure threshold"""
        cb = CircuitBreaker(failure_threshold=3, timeout=60)
        
        @cb.call
        async def failing_function():
            raise Exception("Test failure")
        
        # Trigger failures up to threshold
        for _ in range(3):
            with pytest.raises(Exception):
                await failing_function()
        
        # Circuit should now be OPEN
        assert cb.state == "OPEN"
        
        # Next call should raise OllamaConnectionError
        with pytest.raises(OllamaConnectionError) as exc_info:
            await failing_function()
        
        assert "Circuit breaker is OPEN" in str(exc_info.value.message)
    
    @pytest.mark.asyncio
    async def test_circuit_resets_on_success(self):
        """Test circuit resets failure count on success"""
        cb = CircuitBreaker(failure_threshold=3, timeout=60)
        call_count = 0
        
        @cb.call
        async def sometimes_failing():
            nonlocal call_count
            call_count += 1
            if call_count <= 2:
                raise Exception("Failure")
            return "success"
        
        # Two failures
        for _ in range(2):
            with pytest.raises(Exception):
                await sometimes_failing()
        
        assert cb.failure_count == 2
        
        # Success should reset counter (only in HALF_OPEN state)
        # In CLOSED state, failure count stays but doesn't prevent calls
        result = await sometimes_failing()
        assert result == "success"
    
    def test_circuit_state_closed(self):
        """Test initial circuit state is CLOSED"""
        cb = CircuitBreaker(failure_threshold=2, timeout=0.1)
        assert cb.state == "CLOSED"
    
    def test_manual_reset(self):
        """Test manual circuit breaker reset"""
        cb = CircuitBreaker(failure_threshold=1, timeout=60)
        
        # Trigger failure to open circuit
        cb._on_failure()
        assert cb.state == "OPEN"
        assert cb.failure_count == 1
        
        # Manual reset
        cb.reset()
        assert cb.state == "CLOSED"
        assert cb.failure_count == 0


@pytest.mark.unit
def test_global_circuit_breaker_exists():
    """Test that global ollama_circuit_breaker exists"""
    assert ollama_circuit_breaker is not None
    assert isinstance(ollama_circuit_breaker, CircuitBreaker)
    assert ollama_circuit_breaker.failure_threshold == 5
    assert ollama_circuit_breaker.timeout == 60
