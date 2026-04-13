"""
Unit tests for Output Filter
"""
import pytest
from middleware.output_filter import OutputFilter
from exceptions import OutputFilterError


@pytest.mark.unit
class TestOutputFilter:
    """Test suite for OutputFilter"""
    
    def test_basic_string_filtering(self):
        """Test basic string filtering"""
        result = OutputFilter.filter_output("Normal output text")
        assert result == "Normal output text"
    
    def test_email_redaction(self):
        """Test email address redaction"""
        output_with_email = "Contact us at user@example.com for help"
        result = OutputFilter.filter_output(output_with_email)
        assert "user@example.com" not in result
        assert "[REDACTED_EMAIL]" in result
    
    def test_phone_redaction(self):
        """Test phone number redaction"""
        output_with_phone = "Call 123-456-7890 for assistance"
        result = OutputFilter.filter_output(output_with_phone)
        assert "123-456-7890" not in result
        assert "[REDACTED_PHONE]" in result
    
    def test_api_key_redaction(self):
        """Test API key redaction"""
        output_with_key = "Your api_key: abc123def456"
        result = OutputFilter.filter_output(output_with_key)
        assert "abc123def456" not in result
        assert "[REDACTED_API_KEY]" in result
    
    def test_password_redaction(self):
        """Test password redaction"""
        output_with_password = 'Set password="mysecret123"'
        result = OutputFilter.filter_output(output_with_password)
        assert "mysecret123" not in result
        assert "[REDACTED_PASSWORD]" in result
    
    def test_dict_filtering(self):
        """Test filtering dictionary output"""
        data = {
            "message": "Success",
            "contact": "admin@example.com",
            "nested": {
                "phone": "123-456-7890"
            }
        }
        result = OutputFilter.filter_output(data)
        assert "[REDACTED_EMAIL]" in result["contact"]
        assert "[REDACTED_PHONE]" in result["nested"]["phone"]
    
    def test_list_filtering(self):
        """Test filtering list output"""
        data = [
            "normal text",
            "contact: user@example.com",
            "phone: 123-456-7890"
        ]
        result = OutputFilter.filter_output(data)
        assert "[REDACTED_EMAIL]" in result[1]
        assert "[REDACTED_PHONE]" in result[2]
    
    def test_strict_mode_raises_error(self):
        """Test strict mode raises error on sensitive content"""
        output_with_email = "Contact user@example.com"
        with pytest.raises(OutputFilterError) as exc_info:
            OutputFilter.filter_output(output_with_email, strict_mode=True)
        assert "Sensitive content detected" in str(exc_info.value.message)
    
    def test_output_size_limit(self):
        """Test output size limit"""
        huge_output = "x" * (11 * 1024 * 1024)  # 11MB
        with pytest.raises(OutputFilterError) as exc_info:
            OutputFilter.filter_output(huge_output)
        assert "exceeds maximum size" in str(exc_info.value.message)
    
    def test_json_validation(self):
        """Test JSON output validation"""
        valid_output = {
            "problem": "Test problem",
            "variables": {"y": "result"}
        }
        result = OutputFilter.validate_json_output(
            valid_output,
            required_keys=["problem", "variables"]
        )
        assert result["problem"] == "Test problem"
    
    def test_json_validation_missing_keys(self):
        """Test JSON validation with missing keys"""
        incomplete_output = {"problem": "Test"}
        with pytest.raises(OutputFilterError) as exc_info:
            OutputFilter.validate_json_output(
                incomplete_output,
                required_keys=["problem", "variables"]
            )
        assert "missing required keys" in str(exc_info.value.message)
    
    def test_sanitize_error_message(self):
        """Test error message sanitization"""
        error_with_path = "File not found: C:\\Users\\Admin\\secret.txt"
        result = OutputFilter.sanitize_error_message(error_with_path)
        assert "C:\\Users\\Admin\\secret.txt" not in result
        assert "[PATH]" in result
    
    def test_sanitize_ip_address(self):
        """Test IP address sanitization in error messages"""
        error_with_ip = "Connection failed to 192.168.1.1"
        result = OutputFilter.sanitize_error_message(error_with_ip)
        assert "192.168.1.1" not in result
        assert "[IP]" in result
