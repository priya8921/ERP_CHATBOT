"""
WebSocket streaming endpoints for real-time query results.
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from typing import Optional, Dict, Any
import json
import structlog
import uuid

from app.services.streaming.sql_streamer import SQLStreamer
from app.core.logging_config import set_correlation_id

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/api/stream", tags=["streaming"])


class ConnectionManager:
    """Manages WebSocket connections."""
    
    def __init__(self):
        """Initialize connection manager."""
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, connection_id: str):
        """
        Accept and store WebSocket connection.
        
        Args:
            websocket: WebSocket connection
            connection_id: Unique connection ID
        """
        await websocket.accept()
        self.active_connections[connection_id] = websocket
        logger.info("websocket_connected", connection_id=connection_id)
    
    def disconnect(self, connection_id: str):
        """
        Remove WebSocket connection.
        
        Args:
            connection_id: Connection ID to remove
        """
        if connection_id in self.active_connections:
            del self.active_connections[connection_id]
            logger.info("websocket_disconnected", connection_id=connection_id)
    
    async def send_message(self, connection_id: str, message: Dict[str, Any]):
        """
        Send message to specific connection.
        
        Args:
            connection_id: Connection ID
            message: Message to send
        """
        if connection_id in self.active_connections:
            try:
                websocket = self.active_connections[connection_id]
                await websocket.send_json(message)
            except Exception as e:
                logger.error(
                    "websocket_send_error",
                    connection_id=connection_id,
                    error=str(e)
                )
                self.disconnect(connection_id)
                raise
    
    async def send_error(self, connection_id: str, error: str, error_code: str = "STREAM_ERROR"):
        """
        Send error message to connection.
        
        Args:
            connection_id: Connection ID
            error: Error message
            error_code: Error code
        """
        await self.send_message(connection_id, {
            "type": "error",
            "error_code": error_code,
            "message": error
        })


connection_manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_stream(
    websocket: WebSocket,
    query: Optional[str] = Query(None),
    connection_id: Optional[str] = Query(None)
):
    """
    WebSocket endpoint for streaming query results.
    
    Args:
        websocket: WebSocket connection
        query: Optional query to execute immediately
        connection_id: Optional connection ID (generated if not provided)
    """
    conn_id = connection_id or str(uuid.uuid4())
    set_correlation_id(conn_id)
    
    try:
        await connection_manager.connect(websocket, conn_id)
        
        # Send connection confirmation
        await connection_manager.send_message(conn_id, {
            "type": "connection",
            "status": "connected",
            "connection_id": conn_id
        })
        
        # If query provided, execute it
        if query:
            # This would need to be integrated with your query processing pipeline
            # For now, this is a placeholder
            await connection_manager.send_message(conn_id, {
                "type": "info",
                "message": "Query execution not yet implemented in WebSocket handler"
            })
        
        # Keep connection alive and handle messages
        while True:
            try:
                # Receive message from client
                data = await websocket.receive_text()
                message = json.loads(data)
                
                message_type = message.get("type")
                
                if message_type == "query":
                    # Handle query request
                    await handle_query_message(conn_id, message)
                elif message_type == "ping":
                    # Handle ping/pong
                    await connection_manager.send_message(conn_id, {
                        "type": "pong"
                    })
                elif message_type == "close":
                    # Handle close request
                    break
                else:
                    await connection_manager.send_error(
                        conn_id,
                        f"Unknown message type: {message_type}",
                        "UNKNOWN_MESSAGE_TYPE"
                    )
                    
            except WebSocketDisconnect:
                break
            except json.JSONDecodeError as e:
                await connection_manager.send_error(
                    conn_id,
                    f"Invalid JSON: {str(e)}",
                    "INVALID_JSON"
                )
            except Exception as e:
                logger.error("websocket_message_error", connection_id=conn_id, error=str(e), exc_info=True)
                await connection_manager.send_error(
                    conn_id,
                    f"Error processing message: {str(e)}",
                    "MESSAGE_PROCESSING_ERROR"
                )
    
    except WebSocketDisconnect:
        logger.info("websocket_disconnected", connection_id=conn_id)
    except Exception as e:
        logger.error("websocket_error", connection_id=conn_id, error=str(e), exc_info=True)
    finally:
        connection_manager.disconnect(conn_id)


async def handle_query_message(connection_id: str, message: Dict[str, Any]):
    """
    Handle query message from WebSocket client.
    
    Args:
        connection_id: Connection ID
        message: Message containing query information
    """
    query_text = message.get("query")
    query_type = message.get("query_type", "general")
    
    if not query_text:
        await connection_manager.send_error(
            connection_id,
            "Query text is required",
            "MISSING_QUERY"
        )
        return
    
    try:
        # Send query received confirmation
        await connection_manager.send_message(connection_id, {
            "type": "query_received",
            "query": query_text[:100]  # Truncate for logging
        })
        
        # This would integrate with your query processing pipeline
        # For now, send a placeholder response
        await connection_manager.send_message(connection_id, {
            "type": "info",
            "message": "Query processing pipeline integration needed"
        })
        
        # Example of how streaming would work:
        # async for result in process_query_stream(query_text, query_type):
        #     await connection_manager.send_message(connection_id, result)
        
    except Exception as e:
        logger.error("query_message_error", connection_id=connection_id, error=str(e), exc_info=True)
        await connection_manager.send_error(
            connection_id,
            f"Error processing query: {str(e)}",
            "QUERY_PROCESSING_ERROR"
        )


async def stream_sql_results(
    connection_id: str,
    connection,
    query: str,
    params: Optional[Dict[str, Any]] = None
):
    """
    Stream SQL query results through WebSocket.
    
    Args:
        connection_id: WebSocket connection ID
        connection: Database connection
        query: SQL query
        params: Query parameters
    """
    streamer = SQLStreamer()
    
    try:
        async for result in streamer.stream_query_with_metadata(connection, query, params):
            await connection_manager.send_message(connection_id, result)
    except Exception as e:
        logger.error("sql_stream_error", connection_id=connection_id, error=str(e), exc_info=True)
        await connection_manager.send_error(
            connection_id,
            f"SQL streaming error: {str(e)}",
            "SQL_STREAM_ERROR"
        )

