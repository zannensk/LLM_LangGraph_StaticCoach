"""
Structured logging for the application
"""
import logging
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict
import traceback


class StructuredLogger:
    """Structured logger with JSON formatting"""
    
    def __init__(self, name: str, log_dir: str = "logs", log_level: str = "INFO"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, log_level.upper()))
        
        # Create logs directory if it doesn't exist
        log_path = Path(log_dir)
        log_path.mkdir(exist_ok=True)
        
        # File handler for JSON logs
        log_file = log_path / f"{name}.json"
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(self._get_json_formatter())
        self.logger.addHandler(file_handler)
        
        # Console handler for human-readable logs
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(self._get_console_formatter())
        self.logger.addHandler(console_handler)
    
    def _get_json_formatter(self):
        """Get JSON formatter"""
        class JSONFormatter(logging.Formatter):
            def format(self, record):
                log_data = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "level": record.levelname,
                    "logger": record.name,
                    "message": record.getMessage(),
                    "module": record.module,
                    "function": record.funcName,
                    "line": record.lineno,
                }
                
                # Add extra fields if present
                if hasattr(record, 'extra_data'):
                    log_data.update(record.extra_data)
                
                # Add exception info if present
                if record.exc_info:
                    log_data['exception'] = {
                        'type': record.exc_info[0].__name__,
                        'message': str(record.exc_info[1]),
                        'traceback': traceback.format_exception(*record.exc_info)
                    }
                
                return json.dumps(log_data, ensure_ascii=False)
        
        return JSONFormatter()
    
    def _get_console_formatter(self):
        """Get console formatter"""
        return logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    def _log_with_data(self, level: int, message: str, extra_data: Dict[str, Any] = None):
        """Log with extra data"""
        if extra_data:
            # Create a new LogRecord with extra data
            record = self.logger.makeRecord(
                self.logger.name, level, "", 0, message, (), None
            )
            record.extra_data = extra_data
            self.logger.handle(record)
        else:
            self.logger.log(level, message)
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        self._log_with_data(logging.INFO, message, kwargs if kwargs else None)
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        self._log_with_data(logging.WARNING, message, kwargs if kwargs else None)
    
    def error(self, message: str, **kwargs):
        """Log error message"""
        self._log_with_data(logging.ERROR, message, kwargs if kwargs else None)
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self._log_with_data(logging.DEBUG, message, kwargs if kwargs else None)
    
    def critical(self, message: str, **kwargs):
        """Log critical message"""
        self._log_with_data(logging.CRITICAL, message, kwargs if kwargs else None)
    
    def log_request(self, request_id: str, method: str, path: str, **kwargs):
        """Log HTTP request"""
        self.info(
            f"Request: {method} {path}",
            request_id=request_id,
            method=method,
            path=path,
            **kwargs
        )
    
    def log_response(self, request_id: str, status_code: int, duration_ms: float, **kwargs):
        """Log HTTP response"""
        self.info(
            f"Response: {status_code}",
            request_id=request_id,
            status_code=status_code,
            duration_ms=duration_ms,
            **kwargs
        )
    
    def log_agent_call(self, agent_name: str, action: str, **kwargs):
        """Log agent action"""
        self.info(
            f"Agent {agent_name}: {action}",
            agent=agent_name,
            action=action,
            **kwargs
        )
    
    def log_llm_interaction(self, model: str, prompt_preview: str, response_preview: str, **kwargs):
        """Log LLM interaction"""
        self.info(
            f"LLM Interaction: {model}",
            model=model,
            prompt_preview=prompt_preview[:100] if prompt_preview else "",
            response_preview=response_preview[:100] if response_preview else "",
            **kwargs
        )
    
    def log_exception(self, exc: Exception, context: str = None, **kwargs):
        """Log exception with traceback"""
        self.error(
            f"Exception in {context or 'unknown context'}: {str(exc)}",
            exception_type=type(exc).__name__,
            exception_message=str(exc),
            context=context,
            **kwargs,
            exc_info=True
        )


# Global logger instances
_loggers = {}


def get_logger(name: str = "stats_builder", log_level: str = "INFO") -> StructuredLogger:
    """
    Get or create a logger instance
    
    Args:
        name: Logger name
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        
    Returns:
        StructuredLogger instance
    """
    if name not in _loggers:
        _loggers[name] = StructuredLogger(name, log_level=log_level)
    return _loggers[name]
