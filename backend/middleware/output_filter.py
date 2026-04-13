"""
Output filtering and safety checks
"""
import re
from typing import Any, Dict, List
from exceptions import OutputFilterError


class OutputFilter:
    """Filters LLM outputs for sensitive content and safety"""
    
    # Patterns that might indicate sensitive data leakage
    SENSITIVE_PATTERNS = [
        (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', 'email'),
        (r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', 'phone'),
        (r'\b\d{3}-\d{2}-\d{4}\b', 'ssn'),
        (r'\b(?:\d{4}[-\s]?){3}\d{4}\b', 'credit_card'),
        (r'api[_-]?key\s*[:=]\s*[\'"]?[\w\-]+[\'"]?', 'api_key'),
        (r'password\s*[:=]\s*[\'"]?[\w\-]+[\'"]?', 'password'),
        (r'token\s*[:=]\s*[\'"]?[\w\-\.]+[\'"]?', 'token'),
    ]
    
    # Maximum output size (10MB)
    MAX_OUTPUT_SIZE = 10 * 1024 * 1024
    
    @classmethod
    def filter_output(cls, output: Any, strict_mode: bool = False) -> Any:
        """
        Filter output for sensitive content
        
        Args:
            output: Output to filter (can be string, dict, list)
            strict_mode: If True, raises exception on sensitive content detection
            
        Returns:
            Filtered output
            
        Raises:
            OutputFilterError: If strict_mode=True and sensitive content detected
        """
        if isinstance(output, str):
            return cls._filter_string(output, strict_mode)
        elif isinstance(output, dict):
            return {k: cls.filter_output(v, strict_mode) for k, v in output.items()}
        elif isinstance(output, list):
            return [cls.filter_output(item, strict_mode) for item in output]
        else:
            return output
    
    @classmethod
    def _filter_string(cls, text: str, strict_mode: bool) -> str:
        """Filter string content"""
        if not isinstance(text, str):
            return text
        
        # Check size
        if len(text) > cls.MAX_OUTPUT_SIZE:
            raise OutputFilterError(
                "Output exceeds maximum size",
                {"size": len(text), "max_size": cls.MAX_OUTPUT_SIZE}
            )
        
        filtered_text = text
        detected_patterns = []
        
        # Check for sensitive patterns
        for pattern, pattern_type in cls.SENSITIVE_PATTERNS:
            matches = re.finditer(pattern, filtered_text, re.IGNORECASE)
            for match in matches:
                detected_patterns.append(pattern_type)
                # Redact the match
                matched_text = match.group()
                redacted = f"[REDACTED_{pattern_type.upper()}]"
                filtered_text = filtered_text.replace(matched_text, redacted)
        
        # If strict mode and sensitive content detected, raise error
        if strict_mode and detected_patterns:
            raise OutputFilterError(
                "Sensitive content detected in output",
                {"detected_patterns": list(set(detected_patterns))}
            )
        
        return filtered_text
    
    @classmethod
    def validate_json_output(cls, output: Dict[str, Any], required_keys: List[str] = None) -> Dict[str, Any]:
        """
        Validate JSON output structure
        
        Args:
            output: Output dictionary to validate
            required_keys: List of required keys
            
        Returns:
            Validated output
            
        Raises:
            OutputFilterError: If validation fails
        """
        if not isinstance(output, dict):
            raise OutputFilterError(
                "Output must be a dictionary",
                {"received_type": type(output).__name__}
            )
        
        # Check required keys
        if required_keys:
            missing_keys = [k for k in required_keys if k not in output]
            if missing_keys:
                raise OutputFilterError(
                    "Output missing required keys",
                    {"missing_keys": missing_keys}
                )
        
        # Filter the output
        return cls.filter_output(output, strict_mode=False)
    
    @classmethod
    def sanitize_error_message(cls, error_message: str) -> str:
        """
        Sanitize error messages to prevent information leakage
        
        Args:
            error_message: Raw error message
            
        Returns:
            Sanitized error message safe for display
        """
        # Remove file paths
        sanitized = re.sub(r'[A-Za-z]:\\[^"\s]+', '[PATH]', error_message)
        sanitized = re.sub(r'/[^"\s]+', '[PATH]', sanitized)
        
        # Remove IP addresses
        sanitized = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[IP]', sanitized)
        
        # Filter for other sensitive content
        sanitized = cls._filter_string(sanitized, strict_mode=False)
        
        return sanitized
