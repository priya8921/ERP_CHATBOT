"""API middleware module."""
from .error_handler import ErrorHandler, setup_error_handlers

__all__ = ["ErrorHandler", "setup_error_handlers"]

