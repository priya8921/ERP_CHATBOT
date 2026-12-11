"""
Global error handler middleware for FastAPI.
Provides user-friendly error messages and structured error responses.
"""
from typing import Callable
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import structlog
import traceback

from app.core.exceptions import (
    ProcurementChatbotException,
    DatabaseError,
    LLMError,
    CalculationError,
    ValidationError,
    MCPError,
    DataQualityError,
)

logger = structlog.get_logger(__name__)


class ErrorHandler:
    """Global error handler for the application."""
    
    # Error code to HTTP status mapping
    ERROR_STATUS_MAP = {
        "VALIDATION_ERROR": status.HTTP_400_BAD_REQUEST,
        "MALFORMED_QUERY_ERROR": status.HTTP_400_BAD_REQUEST,
        "INVALID_PARAMETER_ERROR": status.HTTP_400_BAD_REQUEST,
        "UNAUTHORIZED_ACCESS_ERROR": status.HTTP_403_FORBIDDEN,
        "DATABASE_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "DATABASE_CONNECTION_ERROR": status.HTTP_503_SERVICE_UNAVAILABLE,
        "DATABASE_QUERY_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "DATABASE_TIMEOUT_ERROR": status.HTTP_504_GATEWAY_TIMEOUT,
        "LLM_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "LLM_API_ERROR": status.HTTP_502_BAD_GATEWAY,
        "LLM_RATE_LIMIT_ERROR": status.HTTP_429_TOO_MANY_REQUESTS,
        "LLM_INVALID_RESPONSE_ERROR": status.HTTP_502_BAD_GATEWAY,
        "LLM_TOKEN_LIMIT_ERROR": status.HTTP_400_BAD_REQUEST,
        "CALCULATION_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "INVALID_FORMULA_ERROR": status.HTTP_400_BAD_REQUEST,
        "DIVISION_BY_ZERO_ERROR": status.HTTP_400_BAD_REQUEST,
        "CALCULATION_OVERFLOW_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "NAN_RESULT_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "MCP_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "MCP_CONNECTION_ERROR": status.HTTP_503_SERVICE_UNAVAILABLE,
        "MCP_PROTOCOL_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        "MCP_SERVER_ERROR": status.HTTP_502_BAD_GATEWAY,
        "DATA_QUALITY_ERROR": status.HTTP_422_UNPROCESSABLE_ENTITY,
        "MISSING_DATA_ERROR": status.HTTP_404_NOT_FOUND,
        "INCONSISTENT_DATA_ERROR": status.HTTP_422_UNPROCESSABLE_ENTITY,
        "SCHEMA_MISMATCH_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
    }
    
    # User-friendly error messages
    USER_MESSAGES = {
        "DATABASE_CONNECTION_ERROR": "Unable to connect to the database. Please try again later.",
        "DATABASE_QUERY_ERROR": "An error occurred while processing your query. Please try rephrasing your question.",
        "DATABASE_TIMEOUT_ERROR": "Your query took too long to process. Please try a more specific question.",
        "LLM_API_ERROR": "The AI service is temporarily unavailable. Please try again in a moment.",
        "LLM_RATE_LIMIT_ERROR": "Too many requests. Please wait a moment before trying again.",
        "LLM_TOKEN_LIMIT_ERROR": "Your query is too long. Please try breaking it into smaller questions.",
        "CALCULATION_ERROR": "An error occurred during calculation. Please check your query and try again.",
        "DIVISION_BY_ZERO_ERROR": "Cannot divide by zero. Please check your calculation parameters.",
        "MCP_CONNECTION_ERROR": "Unable to connect to the data service. Please try again later.",
        "MISSING_DATA_ERROR": "The requested data is not available. Please try a different query.",
        "INCONSISTENT_DATA_ERROR": "Data inconsistency detected. Please contact support if this persists.",
    }
    
    @staticmethod
    async def handle_exception(request: Request, exc: Exception) -> JSONResponse:
        """
        Handle application exceptions.
        
        Args:
            request: FastAPI request object
            exc: Exception that was raised
            
        Returns:
            JSONResponse with error details
        """
        # Get correlation ID from request if available
        correlation_id = getattr(request.state, "correlation_id", None)
        
        # Handle custom exceptions
        if isinstance(exc, ProcurementChatbotException):
            return await ErrorHandler._handle_custom_exception(exc, correlation_id)
        
        # Handle validation errors
        if isinstance(exc, RequestValidationError):
            return await ErrorHandler._handle_validation_error(exc, correlation_id)
        
        # Handle unexpected errors
        return await ErrorHandler._handle_unexpected_error(exc, correlation_id)
    
    @staticmethod
    async def _handle_custom_exception(
        exc: ProcurementChatbotException,
        correlation_id: str = None
    ) -> JSONResponse:
        """Handle custom application exceptions."""
        error_code = exc.error_code
        http_status = ErrorHandler.ERROR_STATUS_MAP.get(
            error_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR
        )
        
        # Get user-friendly message
        user_message = ErrorHandler.USER_MESSAGES.get(
            error_code,
            exc.message
        )
        
        # Log error with context
        logger.error(
            "application_error",
            error_code=error_code,
            message=exc.message,
            details=exc.details,
            correlation_id=correlation_id,
            traceback=exc.traceback
        )
        
        # Build response
        response_data = {
            "error": error_code,
            "message": user_message,
            "correlation_id": correlation_id,
        }
        
        # Include details in development mode or for certain error types
        if exc.details:
            response_data["details"] = exc.details
        
        return JSONResponse(
            status_code=http_status,
            content=response_data
        )
    
    @staticmethod
    async def _handle_validation_error(
        exc: RequestValidationError,
        correlation_id: str = None
    ) -> JSONResponse:
        """Handle request validation errors."""
        errors = []
        for error in exc.errors():
            errors.append({
                "field": ".".join(str(loc) for loc in error["loc"]),
                "message": error["msg"],
                "type": error["type"]
            })
        
        logger.warning(
            "validation_error",
            errors=errors,
            correlation_id=correlation_id
        )
        
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "VALIDATION_ERROR",
                "message": "Invalid request parameters",
                "errors": errors,
                "correlation_id": correlation_id
            }
        )
    
    @staticmethod
    async def _handle_unexpected_error(
        exc: Exception,
        correlation_id: str = None
    ) -> JSONResponse:
        """Handle unexpected errors."""
        error_traceback = traceback.format_exc()
        
        logger.error(
            "unexpected_error",
            error_type=type(exc).__name__,
            error_message=str(exc),
            correlation_id=correlation_id,
            traceback=error_traceback
        )
        
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred. Please try again later.",
                "correlation_id": correlation_id
            }
        )


def setup_error_handlers(app):
    """
    Set up error handlers for FastAPI app.
    
    Args:
        app: FastAPI application instance
    """
    app.add_exception_handler(ProcurementChatbotException, ErrorHandler.handle_exception)
    app.add_exception_handler(RequestValidationError, ErrorHandler.handle_exception)
    app.add_exception_handler(Exception, ErrorHandler.handle_exception)
    
    logger.info("error_handlers_configured")

