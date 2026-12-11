"""
Comprehensive error handling taxonomy for the procurement chatbot.
"""
from typing import Optional, Dict, Any
import traceback


class ProcurementChatbotException(Exception):
    """Base exception for all procurement chatbot errors."""
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        original_error: Optional[Exception] = None
    ):
        """
        Initialize base exception.
        
        Args:
            message: Human-readable error message
            error_code: Unique error code for error type
            details: Additional error details
            original_error: Original exception that caused this error
        """
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
        self.original_error = original_error
        self.traceback = traceback.format_exc() if original_error else None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for API responses."""
        return {
            "error": self.error_code,
            "message": self.message,
            "details": self.details
        }


class DatabaseError(ProcurementChatbotException):
    """Database-related errors."""
    
    def __init__(
        self,
        message: str,
        operation: Optional[str] = None,
        query: Optional[str] = None,
        **kwargs
    ):
        """
        Initialize database error.
        
        Args:
            message: Error message
            operation: Database operation that failed
            query: SQL query that failed (if applicable)
        """
        details = kwargs.pop("details", {})
        details.update({
            "operation": operation,
            "query": query[:200] if query else None  # Truncate for safety
        })
        super().__init__(message, error_code="DATABASE_ERROR", details=details, **kwargs)


class DatabaseConnectionError(DatabaseError):
    """Database connection errors."""
    
    def __init__(self, message: str, host: Optional[str] = None, port: Optional[int] = None, **kwargs):
        details = kwargs.pop("details", {})
        details.update({"host": host, "port": port})
        super().__init__(
            message or "Failed to connect to database",
            operation="connect",
            error_code="DATABASE_CONNECTION_ERROR",
            details=details,
            **kwargs
        )


class DatabaseQueryError(DatabaseError):
    """Database query execution errors."""
    
    def __init__(self, message: str, query: Optional[str] = None, **kwargs):
        super().__init__(
            message,
            operation="query",
            query=query,
            error_code="DATABASE_QUERY_ERROR",
            **kwargs
        )


class DatabaseTimeoutError(DatabaseError):
    """Database query timeout errors."""
    
    def __init__(self, message: str, timeout_seconds: Optional[int] = None, **kwargs):
        details = kwargs.pop("details", {})
        details.update({"timeout_seconds": timeout_seconds})
        super().__init__(
            message or "Database query timed out",
            operation="query",
            error_code="DATABASE_TIMEOUT_ERROR",
            details=details,
            **kwargs
        )


class LLMError(ProcurementChatbotException):
    """LLM API-related errors."""
    
    def __init__(
        self,
        message: str,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        **kwargs
    ):
        """
        Initialize LLM error.
        
        Args:
            message: Error message
            provider: LLM provider (e.g., 'openai', 'anthropic')
            model: Model name that failed
        """
        details = kwargs.pop("details", {})
        details.update({"provider": provider, "model": model})
        super().__init__(message, error_code="LLM_ERROR", details=details, **kwargs)


class LLMAPIError(LLMError):
    """LLM API call failures."""
    
    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        response_body: Optional[str] = None,
        **kwargs
    ):
        details = kwargs.pop("details", {})
        details.update({
            "status_code": status_code,
            "response_body": response_body[:500] if response_body else None
        })
        super().__init__(
            message or "LLM API call failed",
            error_code="LLM_API_ERROR",
            details=details,
            **kwargs
        )


class LLMRateLimitError(LLMError):
    """LLM API rate limit errors."""
    
    def __init__(
        self,
        message: str,
        retry_after: Optional[int] = None,
        **kwargs
    ):
        details = kwargs.pop("details", {})
        details.update({"retry_after": retry_after})
        super().__init__(
            message or "LLM API rate limit exceeded",
            error_code="LLM_RATE_LIMIT_ERROR",
            details=details,
            **kwargs
        )


class LLMInvalidResponseError(LLMError):
    """LLM returned invalid or malformed response."""
    
    def __init__(self, message: str, response: Optional[str] = None, **kwargs):
        details = kwargs.pop("details", {})
        details.update({"response": response[:500] if response else None})
        super().__init__(
            message or "LLM returned invalid response",
            error_code="LLM_INVALID_RESPONSE_ERROR",
            details=details,
            **kwargs
        )


class LLMTokenLimitError(LLMError):
    """LLM token limit exceeded."""
    
    def __init__(
        self,
        message: str,
        token_count: Optional[int] = None,
        max_tokens: Optional[int] = None,
        **kwargs
    ):
        details = kwargs.pop("details", {})
        details.update({"token_count": token_count, "max_tokens": max_tokens})
        super().__init__(
            message or "Token limit exceeded",
            error_code="LLM_TOKEN_LIMIT_ERROR",
            details=details,
            **kwargs
        )


class CalculationError(ProcurementChatbotException):
    """Calculation-related errors."""
    
    def __init__(
        self,
        message: str,
        calculation_type: Optional[str] = None,
        formula: Optional[str] = None,
        **kwargs
    ):
        """
        Initialize calculation error.
        
        Args:
            message: Error message
            calculation_type: Type of calculation (e.g., 'sql', 'python', 'formula')
            formula: Formula or expression that failed
        """
        details = kwargs.pop("details", {})
        details.update({"calculation_type": calculation_type, "formula": formula})
        super().__init__(message, error_code="CALCULATION_ERROR", details=details, **kwargs)


class InvalidFormulaError(CalculationError):
    """Invalid formula syntax or structure."""
    
    def __init__(self, message: str, formula: Optional[str] = None, **kwargs):
        super().__init__(
            message or "Invalid formula syntax",
            calculation_type="formula",
            formula=formula,
            error_code="INVALID_FORMULA_ERROR",
            **kwargs
        )


class DivisionByZeroError(CalculationError):
    """Division by zero error."""
    
    def __init__(self, message: str, formula: Optional[str] = None, **kwargs):
        super().__init__(
            message or "Division by zero",
            calculation_type="arithmetic",
            formula=formula,
            error_code="DIVISION_BY_ZERO_ERROR",
            **kwargs
        )


class CalculationOverflowError(CalculationError):
    """Numerical overflow error."""
    
    def __init__(self, message: str, value: Optional[float] = None, **kwargs):
        details = kwargs.pop("details", {})
        details.update({"value": value})
        super().__init__(
            message or "Calculation result overflow",
            calculation_type="arithmetic",
            error_code="CALCULATION_OVERFLOW_ERROR",
            details=details,
            **kwargs
        )


class NaNResultError(CalculationError):
    """Calculation resulted in NaN (Not a Number)."""
    
    def __init__(self, message: str, formula: Optional[str] = None, **kwargs):
        super().__init__(
            message or "Calculation resulted in NaN",
            calculation_type="arithmetic",
            formula=formula,
            error_code="NAN_RESULT_ERROR",
            **kwargs
        )


class ValidationError(ProcurementChatbotException):
    """Input validation errors."""
    
    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        value: Optional[Any] = None,
        error_code: Optional[str] = None,
        **kwargs
    ):
        """
        Initialize validation error.
        
        Args:
            message: Error message
            field: Field that failed validation
            value: Invalid value
            error_code: Optional error code (defaults to "VALIDATION_ERROR")
        """
        details = kwargs.pop("details", {})
        details.update({"field": field, "value": str(value)[:200] if value else None})
        super().__init__(message, error_code=error_code or "VALIDATION_ERROR", details=details, **kwargs)


class MalformedQueryError(ValidationError):
    """Malformed user query."""
    
    def __init__(self, message: str, query: Optional[str] = None, **kwargs):
        super().__init__(
            message or "Malformed query",
            field="query",
            value=query,
            error_code="MALFORMED_QUERY_ERROR",
            **kwargs
        )


class UnauthorizedAccessError(ValidationError):
    """Unauthorized access attempt."""
    
    def __init__(self, message: str, resource: Optional[str] = None, **kwargs):
        details = kwargs.pop("details", {})
        details.update({"resource": resource})
        super().__init__(
            message or "Unauthorized access",
            error_code="UNAUTHORIZED_ACCESS_ERROR",
            details=details,
            **kwargs
        )


class InvalidParameterError(ValidationError):
    """Invalid parameter value."""
    
    def __init__(self, message: str, parameter: Optional[str] = None, **kwargs):
        super().__init__(
            message or "Invalid parameter",
            field=parameter,
            error_code="INVALID_PARAMETER_ERROR",
            **kwargs
        )


class MCPError(ProcurementChatbotException):
    """mCP server-related errors."""
    
    def __init__(
        self,
        message: str,
        server_name: Optional[str] = None,
        operation: Optional[str] = None,
        **kwargs
    ):
        """
        Initialize mCP error.
        
        Args:
            message: Error message
            server_name: Name of mCP server
            operation: Operation that failed
        """
        details = kwargs.pop("details", {})
        details.update({"server_name": server_name, "operation": operation})
        super().__init__(message, error_code="MCP_ERROR", details=details, **kwargs)


class MCPConnectionError(MCPError):
    """mCP server connection errors."""
    
    def __init__(self, message: str, server_name: Optional[str] = None, **kwargs):
        super().__init__(
            message or "Failed to connect to mCP server",
            server_name=server_name,
            operation="connect",
            error_code="MCP_CONNECTION_ERROR",
            **kwargs
        )


class MCPProtocolError(MCPError):
    """mCP protocol errors."""
    
    def __init__(self, message: str, server_name: Optional[str] = None, **kwargs):
        super().__init__(
            message or "mCP protocol error",
            server_name=server_name,
            operation="protocol",
            error_code="MCP_PROTOCOL_ERROR",
            **kwargs
        )


class MCPServerError(MCPError):
    """mCP server errors."""
    
    def __init__(self, message: str, server_name: Optional[str] = None, **kwargs):
        super().__init__(
            message or "mCP server error",
            server_name=server_name,
            operation="server",
            error_code="MCP_SERVER_ERROR",
            **kwargs
        )


class DataQualityError(ProcurementChatbotException):
    """Data quality-related errors."""
    
    def __init__(
        self,
        message: str,
        data_source: Optional[str] = None,
        issue_type: Optional[str] = None,
        **kwargs
    ):
        """
        Initialize data quality error.
        
        Args:
            message: Error message
            data_source: Source of problematic data
            issue_type: Type of data quality issue
        """
        details = kwargs.pop("details", {})
        details.update({"data_source": data_source, "issue_type": issue_type})
        super().__init__(message, error_code="DATA_QUALITY_ERROR", details=details, **kwargs)


class MissingDataError(DataQualityError):
    """Required data is missing."""
    
    def __init__(self, message: str, data_source: Optional[str] = None, **kwargs):
        super().__init__(
            message or "Required data is missing",
            data_source=data_source,
            issue_type="missing_data",
            error_code="MISSING_DATA_ERROR",
            **kwargs
        )


class InconsistentDataError(DataQualityError):
    """Data inconsistency detected."""
    
    def __init__(self, message: str, data_source: Optional[str] = None, **kwargs):
        super().__init__(
            message or "Data inconsistency detected",
            data_source=data_source,
            issue_type="inconsistent_data",
            error_code="INCONSISTENT_DATA_ERROR",
            **kwargs
        )


class SchemaMismatchError(DataQualityError):
    """Schema mismatch error."""
    
    def __init__(self, message: str, expected_schema: Optional[str] = None, actual_schema: Optional[str] = None, **kwargs):
        details = kwargs.pop("details", {})
        details.update({"expected_schema": expected_schema, "actual_schema": actual_schema})
        super().__init__(
            message or "Schema mismatch",
            issue_type="schema_mismatch",
            error_code="SCHEMA_MISMATCH_ERROR",
            details=details,
            **kwargs
        )


class SQLGenerationError(ProcurementChatbotException):
    """SQL generation errors."""
    
    def __init__(self, message: str, query: Optional[str] = None, **kwargs):
        details = kwargs.pop("details", {})
        details.update({"query": query[:200] if query else None})
        super().__init__(
            message or "Failed to generate SQL query",
            error_code="SQL_GENERATION_ERROR",
            details=details,
            **kwargs
        )


class SQLValidationError(ProcurementChatbotException):
    """SQL validation errors."""
    
    def __init__(self, message: str, sql: Optional[str] = None, **kwargs):
        details = kwargs.pop("details", {})
        details.update({"sql": sql[:200] if sql else None})
        super().__init__(
            message or "SQL validation failed",
            error_code="SQL_VALIDATION_ERROR",
            details=details,
            **kwargs
        )

