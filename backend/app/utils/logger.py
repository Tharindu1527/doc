# utils/logger.py
import logging
import logging.handlers
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

from ..config.settings import settings

class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors for console output"""
    
    # Color codes
    grey = "\x1b[38;21m"
    blue = "\x1b[38;5;39m"
    yellow = "\x1b[38;5;226m"
    red = "\x1b[38;5;196m"
    bold_red = "\x1b[31;1m"
    reset = "\x1b[0m"
    
    # Format template
    format_template = "%(asctime)s - %(name)s - %(levelname)s - %(message)s (%(filename)s:%(lineno)d)"
    
    FORMATS = {
        logging.DEBUG: grey + format_template + reset,
        logging.INFO: blue + format_template + reset,
        logging.WARNING: yellow + format_template + reset,
        logging.ERROR: red + format_template + reset,
        logging.CRITICAL: bold_red + format_template + reset
    }
    
    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)

class RequestIDFilter(logging.Filter):
    """Add request ID to log records"""
    
    def filter(self, record):
        # Add request ID if available (would be set by middleware)
        record.request_id = getattr(record, 'request_id', 'N/A')
        return True

class DocTalkLogger:
    """DocTalk AI logging configuration"""
    
    def __init__(self):
        self.log_dir = settings.log_dir
        self.log_level = getattr(logging, settings.log_level.upper(), logging.INFO)
        self.loggers = {}
        
        # Ensure log directory exists
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure root logger
        self._configure_root_logger()
    
    def _configure_root_logger(self):
        """Configure the root logger"""
        root_logger = logging.getLogger()
        root_logger.setLevel(self.log_level)
        
        # Remove existing handlers
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # Console handler with colors
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.log_level)
        console_handler.setFormatter(ColoredFormatter())
        console_handler.addFilter(RequestIDFilter())
        root_logger.addHandler(console_handler)
        
        # File handler with rotation
        file_handler = logging.handlers.RotatingFileHandler(
            filename=self.log_dir / "app.log",
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(self.log_level)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(request_id)s - %(message)s (%(filename)s:%(lineno)d)',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        file_handler.addFilter(RequestIDFilter())
        root_logger.addHandler(file_handler)
        
        # Error file handler
        error_handler = logging.handlers.RotatingFileHandler(
            filename=self.log_dir / "error.log",
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=3,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(file_formatter)
        error_handler.addFilter(RequestIDFilter())
        root_logger.addHandler(error_handler)
    
    def get_logger(self, name: str) -> logging.Logger:
        """Get or create a logger with the specified name"""
        if name not in self.loggers:
            logger = logging.getLogger(name)
            logger.setLevel(self.log_level)
            self.loggers[name] = logger
            
            # Add specific handlers for certain loggers
            if name == "voice":
                self._add_voice_logger_handlers(logger)
            elif name == "appointments":
                self._add_appointments_logger_handlers(logger)
            elif name == "database":
                self._add_database_logger_handlers(logger)
        
        return self.loggers[name]
    
    def _add_voice_logger_handlers(self, logger):
        """Add specific handlers for voice processing logs"""
        voice_handler = logging.handlers.RotatingFileHandler(
            filename=self.log_dir / "voice.log",
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding='utf-8'
        )
        voice_handler.setLevel(logging.DEBUG)
        voice_formatter = logging.Formatter(
            '%(asctime)s - VOICE - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        voice_handler.setFormatter(voice_formatter)
        logger.addHandler(voice_handler)
    
    def _add_appointments_logger_handlers(self, logger):
        """Add specific handlers for appointment logs"""
        apt_handler = logging.handlers.RotatingFileHandler(
            filename=self.log_dir / "appointments.log",
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding='utf-8'
        )
        apt_handler.setLevel(logging.INFO)
        apt_formatter = logging.Formatter(
            '%(asctime)s - APPOINTMENTS - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        apt_handler.setFormatter(apt_formatter)
        logger.addHandler(apt_handler)
    
    def _add_database_logger_handlers(self, logger):
        """Add specific handlers for database logs"""
        db_handler = logging.handlers.RotatingFileHandler(
            filename=self.log_dir / "database.log",
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding='utf-8'
        )
        db_handler.setLevel(logging.DEBUG)
        db_formatter = logging.Formatter(
            '%(asctime)s - DATABASE - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        db_handler.setFormatter(db_formatter)
        logger.addHandler(db_handler)
    
    def configure_uvicorn_logging(self):
        """Configure uvicorn logging"""
        # Configure uvicorn loggers
        uvicorn_logger = logging.getLogger("uvicorn")
        uvicorn_access_logger = logging.getLogger("uvicorn.access")
        
        # Set levels
        uvicorn_logger.setLevel(self.log_level)
        uvicorn_access_logger.setLevel(logging.INFO)
        
        # Add file handlers
        uvicorn_handler = logging.handlers.RotatingFileHandler(
            filename=self.log_dir / "uvicorn.log",
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding='utf-8'
        )
        uvicorn_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        uvicorn_handler.setFormatter(uvicorn_formatter)
        
        uvicorn_logger.addHandler(uvicorn_handler)
        uvicorn_access_logger.addHandler(uvicorn_handler)

# Global logger instance
logger_instance = DocTalkLogger()

# Convenience functions
def get_logger(name: str) -> logging.Logger:
    """Get a logger instance"""
    return logger_instance.get_logger(name)

def setup_logging():
    """Setup logging configuration"""
    logger_instance.configure_uvicorn_logging()
    
    # Log startup message
    app_logger = get_logger("app")
    app_logger.info("DocTalk AI logging system initialized")
    app_logger.info(f"Log level: {settings.log_level}")
    app_logger.info(f"Log directory: {settings.log_dir}")

# Specialized loggers
voice_logger = get_logger("voice")
appointment_logger = get_logger("appointments")
database_logger = get_logger("database")
api_logger = get_logger("api")

# Log decorators
def log_function_call(logger: Optional[logging.Logger] = None):
    """Decorator to log function calls"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            func_logger = logger or get_logger("function_calls")
            func_logger.debug(f"Calling {func.__name__} with args={args}, kwargs={kwargs}")
            
            try:
                result = func(*args, **kwargs)
                func_logger.debug(f"{func.__name__} completed successfully")
                return result
            except Exception as e:
                func_logger.error(f"{func.__name__} failed with error: {str(e)}")
                raise
        
        return wrapper
    return decorator

def log_async_function_call(logger: Optional[logging.Logger] = None):
    """Decorator to log async function calls"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            func_logger = logger or get_logger("async_function_calls")
            func_logger.debug(f"Calling async {func.__name__} with args={args}, kwargs={kwargs}")
            
            try:
                result = await func(*args, **kwargs)
                func_logger.debug(f"Async {func.__name__} completed successfully")
                return result
            except Exception as e:
                func_logger.error(f"Async {func.__name__} failed with error: {str(e)}")
                raise
        
        return wrapper
    return decorator

# Context managers for logging
class LogContext:
    """Context manager for structured logging"""
    
    def __init__(self, logger: logging.Logger, operation: str, **kwargs):
        self.logger = logger
        self.operation = operation
        self.context = kwargs
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.utcnow()
        self.logger.info(f"Starting {self.operation}", extra=self.context)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = (datetime.utcnow() - self.start_time).total_seconds()
        
        if exc_type is None:
            self.logger.info(
                f"Completed {self.operation} in {duration:.2f}s", 
                extra={**self.context, "duration": duration}
            )
        else:
            self.logger.error(
                f"Failed {self.operation} after {duration:.2f}s: {exc_val}",
                extra={**self.context, "duration": duration, "error": str(exc_val)}
            )

# Performance logging
class PerformanceLogger:
    """Logger for performance metrics"""
    
    def __init__(self):
        self.logger = get_logger("performance")
    
    def log_api_call(self, endpoint: str, method: str, duration: float, status_code: int):
        """Log API call performance"""
        self.logger.info(
            f"API {method} {endpoint} - {status_code} - {duration:.3f}s",
            extra={
                "endpoint": endpoint,
                "method": method,
                "duration": duration,
                "status_code": status_code,
                "type": "api_call"
            }
        )
    
    def log_voice_processing(self, operation: str, duration: float, success: bool):
        """Log voice processing performance"""
        level = logging.INFO if success else logging.WARNING
        self.logger.log(
            level,
            f"Voice {operation} - {'SUCCESS' if success else 'FAILED'} - {duration:.3f}s",
            extra={
                "operation": operation,
                "duration": duration,
                "success": success,
                "type": "voice_processing"
            }
        )
    
    def log_database_query(self, collection: str, operation: str, duration: float, result_count: int = None):
        """Log database query performance"""
        message = f"DB {operation} on {collection} - {duration:.3f}s"
        if result_count is not None:
            message += f" - {result_count} results"
        
        self.logger.info(
            message,
            extra={
                "collection": collection,
                "operation": operation,
                "duration": duration,
                "result_count": result_count,
                "type": "database_query"
            }
        )

# Global performance logger
perf_logger = PerformanceLogger()

# Error tracking
class ErrorTracker:
    """Track and log errors with context"""
    
    def __init__(self):
        self.logger = get_logger("errors")
        self.error_counts = {}
    
    def track_error(self, error: Exception, context: dict = None):
        """Track an error occurrence"""
        error_type = type(error).__name__
        error_message = str(error)
        
        # Count occurrences
        self.error_counts[error_type] = self.error_counts.get(error_type, 0) + 1
        
        # Log with context
        self.logger.error(
            f"Error: {error_type} - {error_message}",
            extra={
                "error_type": error_type,
                "error_message": error_message,
                "error_count": self.error_counts[error_type],
                "context": context or {},
                "type": "error_tracking"
            },
            exc_info=True
        )
    
    def get_error_summary(self) -> dict:
        """Get summary of tracked errors"""
        return dict(self.error_counts)

# Global error tracker
error_tracker = ErrorTracker()

# Health check logging
def log_health_check(service: str, status: str, response_time: float = None, details: dict = None):
    """Log health check results"""
    health_logger = get_logger("health")
    
    message = f"Health check: {service} - {status}"
    if response_time:
        message += f" - {response_time:.3f}s"
    
    level = logging.INFO if status == "healthy" else logging.WARNING
    
    health_logger.log(
        level,
        message,
        extra={
            "service": service,
            "status": status,
            "response_time": response_time,
            "details": details or {},
            "type": "health_check"
        }
    )