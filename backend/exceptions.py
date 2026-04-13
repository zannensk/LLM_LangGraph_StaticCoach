"""
Custom exceptions for better error handling
"""


class StatsBuilderException(Exception):
    """Base exception for Stats Pipeline Builder"""
    def __init__(self, message: str, details: dict = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class InputValidationError(StatsBuilderException):
    """Raised when input validation fails"""
    pass


class OllamaConnectionError(StatsBuilderException):
    """Raised when connection to Ollama fails"""
    pass


class AgentTimeoutError(StatsBuilderException):
    """Raised when an agent operation times out"""
    pass


class DataGenerationError(StatsBuilderException):
    """Raised when data generation fails"""
    pass


class PipelineParsingError(StatsBuilderException):
    """Raised when pipeline parsing fails"""
    pass


class ModelingError(StatsBuilderException):
    """Raised when modeling/training fails"""
    pass


class OutputFilterError(StatsBuilderException):
    """Raised when output filtering detects unsafe content"""
    pass


class CacheError(StatsBuilderException):
    """Raised when cache operations fail"""
    pass


class RateLimitError(StatsBuilderException):
    """Raised when rate limit is exceeded"""
    pass
