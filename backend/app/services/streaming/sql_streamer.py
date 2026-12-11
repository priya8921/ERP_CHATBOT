"""
SQL query streaming with row-by-row async generators.
"""
from typing import AsyncGenerator, Dict, Any, List, Optional
import asyncio
import structlog

logger = structlog.get_logger(__name__)


class SQLStreamer:
    """
    Streams SQL query results row-by-row for memory-efficient processing.
    """
    
    def __init__(self, chunk_size: int = 100):
        """
        Initialize SQL streamer.
        
        Args:
            chunk_size: Number of rows to fetch per chunk
        """
        self.chunk_size = chunk_size
    
    async def stream_query(
        self,
        connection,
        query: str,
        params: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[callable] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream query results row-by-row.
        
        Args:
            connection: Database connection
            query: SQL query to execute
            params: Query parameters
            progress_callback: Optional callback for progress updates
            
        Yields:
            Dictionary representing a row
        """
        try:
            # Execute query and get cursor
            cursor = await connection.cursor(query, params or {})
            
            total_rows = 0
            chunk_count = 0
            
            # Stream rows in chunks
            while True:
                rows = await cursor.fetch(self.chunk_size)
                
                if not rows:
                    break
                
                chunk_count += 1
                rows_in_chunk = len(rows)
                total_rows += rows_in_chunk
                
                # Yield each row
                for row in rows:
                    yield self._row_to_dict(row, cursor.description)
                
                # Progress callback
                if progress_callback:
                    await progress_callback(
                        total_rows=total_rows,
                        chunk_count=chunk_count,
                        rows_in_chunk=rows_in_chunk
                    )
                
                # Small delay to prevent overwhelming the system
                await asyncio.sleep(0.001)
            
            logger.info(
                "sql_stream_complete",
                query=query[:100],
                total_rows=total_rows,
                chunks=chunk_count
            )
            
        except Exception as e:
            logger.error("sql_stream_error", query=query[:100], error=str(e), exc_info=True)
            raise
    
    async def stream_query_with_metadata(
        self,
        connection,
        query: str,
        params: Optional[Dict[str, Any]] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream query results with metadata (row count, column info, etc.).
        
        Args:
            connection: Database connection
            query: SQL query to execute
            params: Query parameters
            
        Yields:
            Dictionary with 'type' field indicating data or metadata
        """
        try:
            # First, yield metadata about the query
            yield {
                "type": "metadata",
                "query": query[:200],
                "status": "started"
            }
            
            cursor = await connection.cursor(query, params or {})
            
            # Yield column information
            if cursor.description:
                columns = [desc[0] for desc in cursor.description]
                yield {
                    "type": "columns",
                    "columns": columns
                }
            
            total_rows = 0
            
            # Stream rows
            async for row in self.stream_query(connection, query, params):
                total_rows += 1
                yield {
                    "type": "row",
                    "data": row,
                    "row_number": total_rows
                }
            
            # Yield completion metadata
            yield {
                "type": "metadata",
                "status": "completed",
                "total_rows": total_rows
            }
            
        except Exception as e:
            logger.error("sql_stream_with_metadata_error", query=query[:100], error=str(e))
            yield {
                "type": "error",
                "error": str(e),
                "status": "failed"
            }
            raise
    
    def _row_to_dict(self, row: tuple, description: Optional[List]) -> Dict[str, Any]:
        """
        Convert database row tuple to dictionary.
        
        Args:
            row: Row tuple from database
            description: Cursor description with column information
            
        Returns:
            Dictionary with column names as keys
        """
        if not description:
            return {"data": row}
        
        return {
            desc[0]: value
            for desc, value in zip(description, row)
        }
    
    async def stream_aggregated_results(
        self,
        connection,
        query: str,
        params: Optional[Dict[str, Any]] = None,
        aggregation_func: Optional[callable] = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Stream aggregated results (useful for large result sets that need aggregation).
        
        Args:
            connection: Database connection
            query: SQL query to execute
            params: Query parameters
            aggregation_func: Optional function to aggregate rows
            
        Yields:
            Aggregated results
        """
        aggregated_data = {}
        
        async for row in self.stream_query(connection, query, params):
            if aggregation_func:
                aggregated_data = aggregation_func(aggregated_data, row)
            else:
                # Default: yield as-is
                yield row
        
        # Yield final aggregated result if aggregation function was provided
        if aggregation_func and aggregated_data:
            yield {
                "type": "aggregated",
                "data": aggregated_data
            }

