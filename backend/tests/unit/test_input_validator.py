"""
Unit tests for Input Validator
"""
import pytest
from middleware.input_validator import InputValidator, validate_request_input
from exceptions import InputValidationError


@pytest.mark.unit
class TestInputValidator:
    """Test suite for InputValidator"""
    
    def test_valid_input(self):
        """Test validation of valid input"""
        result = InputValidator.validate_user_input("这是一个正常的输入")
        assert result == "这是一个正常的输入"
    
    def test_empty_input(self):
        """Test that empty input raises error"""
        with pytest.raises(InputValidationError) as exc_info:
            InputValidator.validate_user_input("")
        assert "cannot be empty" in str(exc_info.value.message)
    
    def test_whitespace_only_input(self):
        """Test that whitespace-only input raises error"""
        with pytest.raises(InputValidationError) as exc_info:
            InputValidator.validate_user_input("   \n\t  ")
        assert "cannot be empty" in str(exc_info.value.message)
    
    def test_input_too_long(self):
        """Test that over-length input raises error"""
        long_input = "a" * 10000
        with pytest.raises(InputValidationError) as exc_info:
            InputValidator.validate_user_input(long_input)
        assert "too long" in str(exc_info.value.message)
    
    def test_xss_prevention(self):
        """Test XSS attack prevention"""
        xss_input = "<script>alert('XSS')</script>"
        with pytest.raises(InputValidationError) as exc_info:
            InputValidator.validate_user_input(xss_input)
        assert "malicious content" in str(exc_info.value.message)
    
    def test_sql_injection_prevention(self):
        """Test SQL injection prevention"""
        sql_input = "'; DROP TABLE users; --"
        with pytest.raises(InputValidationError) as exc_info:
            InputValidator.validate_user_input(sql_input)
        assert "malicious content" in str(exc_info.value.message)
    
    def test_path_traversal_prevention(self):
        """Test path traversal prevention"""
        path_input = "../../etc/passwd"
        with pytest.raises(InputValidationError) as exc_info:
            InputValidator.validate_user_input(path_input)
        assert "malicious content" in str(exc_info.value.message)
    
    def test_null_byte_removal(self):
        """Test null byte removal"""
        input_with_null = "test\x00byte"
        result = InputValidator.validate_user_input(input_with_null)
        assert "\x00" not in result
    
    def test_excessive_newlines_limit(self):
        """Test limiting excessive newlines"""
        input_with_newlines = "line1\n\n\n\n\n\nline2"
        result = InputValidator.validate_user_input(input_with_newlines)
        # Should be limited to max 3 consecutive newlines
        assert "\n\n\n\n" not in result
    
    def test_dict_validation(self):
        """Test dictionary input validation"""
        valid_dict = {
            "problem": "VR教学是否有效？",
            "variables": {
                "y": "成绩",
                "x": ["教学方式"]
            }
        }
        result = InputValidator.validate_dict_input(valid_dict)
        assert result["problem"] == "VR教学是否有效？"
    
    def test_dict_missing_required_fields(self):
        """Test missing required fields in dictionary"""
        incomplete_dict = {"problem": "test"}
        with pytest.raises(InputValidationError) as exc_info:
            InputValidator.validate_dict_input(
                incomplete_dict,
                required_fields=["problem", "variables"]
            )
        assert "Missing required fields" in str(exc_info.value.message)
    
    def test_validate_request_input(self):
        """Test convenience function for request validation"""
        result = validate_request_input(
            user_input="测试输入",
            extra_field="额外字段"
        )
        assert result["user_input"] == "测试输入"
        assert result["extra_field"] == "额外字段"


@pytest.mark.unit
def test_non_string_input():
    """Test that non-string input raises error"""
    with pytest.raises(InputValidationError) as exc_info:
        InputValidator.validate_user_input(123)  # type: ignore
    assert "must be a string" in str(exc_info.value.message)
