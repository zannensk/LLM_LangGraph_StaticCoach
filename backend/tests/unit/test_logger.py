"""
Unit tests for Logger utility
"""
import pytest
import os
from pathlib import Path
from utils.logger import StructuredLogger, get_logger


@pytest.mark.unit
class TestStructuredLogger:
    """Test suite for StructuredLogger"""
    
    def test_logger_initialization(self, tmp_path):
        """Test logger initialization"""
        logger = StructuredLogger("test_logger", log_dir=str(tmp_path))
        
        assert logger.logger.name == "test_logger"
        # Check log file was created
        assert (tmp_path / "test_logger.json").exists()
    
    def test_log_request(self, tmp_path):
        """Test request logging"""
        logger = StructuredLogger("test", log_dir=str(tmp_path))
        
        logger.log_request(
            request_id="test-123",
            method="POST",
            path="/api/test",
            client_ip="127.0.0.1"
        )
        
        # Verify log file exists
        assert (tmp_path / "test.json").exists()
    
    def test_log_response(self, tmp_path):
        """Test response logging"""
        logger = StructuredLogger("test", log_dir=str(tmp_path))
        
        logger.log_response(
            request_id="test-123",
            status_code=200,
            duration_ms=150.5
        )
        
        assert (tmp_path / "test.json").exists()
    
    def test_log_agent_call(self, tmp_path):
        """Test agent call logging"""
        logger = StructuredLogger("test", log_dir=str(tmp_path))
        
        logger.log_agent_call(
            agent_name="Agent1",
            action="generate",
            user_input="test input"
        )
        
        assert (tmp_path / "test.json").exists()
    
    def test_log_llm_interaction(self, tmp_path):
        """Test LLM interaction logging"""
        logger = StructuredLogger("test", log_dir=str(tmp_path))
        
        logger.log_llm_interaction(
            model="qwen2.5",
            prompt_preview="test prompt",
            response_preview="test response",
            tokens=100,
            duration_ms=500.0
        )
        
        assert (tmp_path / "test.json").exists()
    
    def test_log_exception(self, tmp_path):
        """Test exception logging with traceback"""
        logger = StructuredLogger("test", log_dir=str(tmp_path))
        
        try:
            raise ValueError("Test exception")
        except Exception as e:
            logger.log_exception(e, context="test_context")
        
        assert (tmp_path / "test.json").exists()
    
    def test_info_logging(self, tmp_path):
        """Test info level logging"""
        logger = StructuredLogger("test", log_dir=str(tmp_path))
        logger.info("Test info message", extra_field="value")
        assert (tmp_path / "test.json").exists()
    
    def test_error_logging(self, tmp_path):
        """Test error level logging"""
        logger = StructuredLogger("test", log_dir=str(tmp_path))
        logger.error("Test error message")
        assert (tmp_path / "test.json").exists()
    
    def test_get_logger_singleton(self):
        """Test that get_logger returns same instance for same name"""
        logger1 = get_logger("test_singleton")
        logger2 = get_logger("test_singleton")
        
        # Should be the same instance
        assert logger1 is logger2
    
    def test_get_logger_different_names(self):
        """Test that different names create different loggers"""
        logger1 = get_logger("logger1")
        logger2 = get_logger("logger2")
        
        # Should be different instances
        assert logger1 is not logger2
        assert logger1.logger.name == "logger1"
        assert logger2.logger.name == "logger2"


@pytest.mark.unit
def test_logger_handles_unicode(tmp_path):
    """Test that logger handles unicode characters"""
    logger = StructuredLogger("test", log_dir=str(tmp_path))
    
    logger.log_agent_call(
        agent_name="Agent1",
        action="generate",
        user_input="测试中文输入 🎉"
    )
    
    assert (tmp_path / "test.json").exists()


@pytest.mark.unit
def test_logger_creates_directory(tmp_path):
    """Test that logger creates log directory if it doesn't exist"""
    log_dir = tmp_path / "new_logs"
    
    logger = StructuredLogger("test", log_dir=str(log_dir))
    logger.info("test message")
    
    assert log_dir.exists()
    assert (log_dir / "test.json").exists()
