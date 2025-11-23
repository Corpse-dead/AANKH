"""
Error handling and logging utilities for AANKH
"""

import logging
import os
import traceback
from datetime import datetime
from typing import Callable, Any
import functools


class AANKHLogger:
    """Centralized logging system for AANKH application."""
    
    def __init__(self, log_dir="logs", log_level=logging.INFO):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger("AANKH")
        self.logger.setLevel(log_level)
        
        # Prevent duplicate handlers
        if not self.logger.handlers:
            # File handler with rotation
            log_file = os.path.join(log_dir, f"aankh_{datetime.now().strftime('%Y%m%d')}.log")
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(log_level)
            
            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.WARNING)
            
            # Formatter
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            
            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)
    
    def info(self, message: str):
        """Log info message."""
        self.logger.info(message)
    
    def warning(self, message: str):
        """Log warning message."""
        self.logger.warning(message)
    
    def error(self, message: str, exc_info=False):
        """Log error message."""
        self.logger.error(message, exc_info=exc_info)
    
    def critical(self, message: str, exc_info=False):
        """Log critical message."""
        self.logger.critical(message, exc_info=exc_info)
    
    def debug(self, message: str):
        """Log debug message."""
        self.logger.debug(message)


# Global logger instance
_logger_instance = None

def get_logger():
    """Get global logger instance."""
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = AANKHLogger()
    return _logger_instance


def safe_execute(default_return=None, log_errors=True):
    """Decorator for safe function execution with error handling."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if log_errors:
                    logger = get_logger()
                    logger.error(
                        f"Error in {func.__name__}: {str(e)}",
                        exc_info=True
                    )
                    print(f"⚠️ Error in {func.__name__}: {str(e)}")
                return default_return
        return wrapper
    return decorator


def log_function_call(func: Callable) -> Callable:
    """Decorator to log function calls (for debugging)."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger = get_logger()
        logger.debug(f"Calling {func.__name__}")
        result = func(*args, **kwargs)
        logger.debug(f"Completed {func.__name__}")
        return result
    return wrapper


class ErrorRecovery:
    """Handle error recovery strategies."""
    
    @staticmethod
    def retry_on_failure(max_attempts=3, delay=1.0):
        """Retry decorator for functions that might fail temporarily."""
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                import time
                logger = get_logger()
                
                for attempt in range(max_attempts):
                    try:
                        return func(*args, **kwargs)
                    except Exception as e:
                        if attempt < max_attempts - 1:
                            logger.warning(
                                f"Attempt {attempt + 1}/{max_attempts} failed for {func.__name__}: {e}. Retrying..."
                            )
                            time.sleep(delay)
                        else:
                            logger.error(
                                f"All {max_attempts} attempts failed for {func.__name__}: {e}",
                                exc_info=True
                            )
                            raise
            return wrapper
        return decorator


def validate_input(validation_func: Callable, error_message: str = "Invalid input"):
    """Decorator to validate function inputs."""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not validation_func(*args, **kwargs):
                logger = get_logger()
                logger.error(f"Validation failed for {func.__name__}: {error_message}")
                raise ValueError(error_message)
            return func(*args, **kwargs)
        return wrapper
    return decorator
