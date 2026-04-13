"""
Input validation and sanitization middleware
"""
import re
from typing import Any, Dict
from exceptions import InputValidationError


class InputValidator:
    """Validates and sanitizes user inputs"""
    
    # Maximum input length to prevent DoS
    MAX_INPUT_LENGTH = 5000
    
    # Patterns to detect potentially malicious input
    # Note: Null bytes (\x00) are removed by sanitization, not blocked here
    MALICIOUS_PATTERNS = [
        r'<script',
        r'javascript:',
        r'onerror=',
        r'onclick=',
        r'onload=',
        r'eval\s*\(',
        r'exec\s*\(',
        r'DROP\s+TABLE',
        r'DELETE\s+FROM',
        r'INSERT\s+INTO',
        r'UPDATE\s+.*\s+SET',
        r'UNION\s+SELECT',
        r'\.\./',  # Path traversal
    ]
    
    @classmethod
    def validate_user_input(cls, user_input: str) -> str:
        """
        Validate and sanitize user input
        
        Args:
            user_input: Raw user input string
            
        Returns:
            Sanitized input string
            
        Raises:
            InputValidationError: If input is invalid or malicious
        """
        if not isinstance(user_input, str):
            raise InputValidationError(
                "Input must be a string",
                {"received_type": type(user_input).__name__}
            )
        
        # Check length
        if len(user_input) > cls.MAX_INPUT_LENGTH:
            raise InputValidationError(
                f"Input too long. Maximum {cls.MAX_INPUT_LENGTH} characters allowed",
                {"length": len(user_input), "max_length": cls.MAX_INPUT_LENGTH}
            )
        
        # Check for empty input
        if not user_input.strip():
            raise InputValidationError(
                "Input cannot be empty",
                {}
            )
        
        # Check for malicious patterns
        for pattern in cls.MALICIOUS_PATTERNS:
            if re.search(pattern, user_input, re.IGNORECASE):
                raise InputValidationError(
                    "Input contains potentially malicious content",
                    {"pattern": pattern}
                )
        
        # Sanitize: remove null bytes and control characters (except newlines, tabs)
        sanitized = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]', '', user_input)
        
        # Limit consecutive newlines
        sanitized = re.sub(r'\n{4,}', '\n\n\n', sanitized)
        
        return sanitized.strip()
    
    @classmethod
    def validate_dict_input(cls, data: Dict[str, Any], required_fields: list = None) -> Dict[str, Any]:
        """
        Validate dictionary input
        
        Args:
            data: Input dictionary
            required_fields: List of required field names
            
        Returns:
            Validated dictionary
            
        Raises:
            InputValidationError: If validation fails
        """
        if not isinstance(data, dict):
            raise InputValidationError(
                "Input must be a dictionary",
                {"received_type": type(data).__name__}
            )
        
        # Check required fields
        if required_fields:
            missing_fields = [f for f in required_fields if f not in data]
            if missing_fields:
                raise InputValidationError(
                    "Missing required fields",
                    {"missing_fields": missing_fields}
                )
        
        # Validate string values recursively
        validated_data = {}
        for key, value in data.items():
            if isinstance(value, str):
                validated_data[key] = cls.validate_user_input(value)
            elif isinstance(value, dict):
                validated_data[key] = cls.validate_dict_input(value)
            elif isinstance(value, list):
                validated_data[key] = [
                    cls.validate_user_input(item) if isinstance(item, str) else item
                    for item in value
                ]
            else:
                validated_data[key] = value
        
        return validated_data


def validate_request_input(user_input: str = None, **kwargs) -> Dict[str, Any]:
    """
    Convenience function to validate request inputs
    
    Args:
        user_input: Optional user input string
        **kwargs: Additional fields to validate
        
    Returns:
        Dictionary of validated inputs
    """
    result = {}
    
    if user_input is not None:
        result["user_input"] = InputValidator.validate_user_input(user_input)
    
    for key, value in kwargs.items():
        if isinstance(value, str):
            result[key] = InputValidator.validate_user_input(value)
        elif isinstance(value, dict):
            result[key] = InputValidator.validate_dict_input(value)
        else:
            result[key] = value
    
    return result
