"""
WebSocket stream handler for managing message queues and backpressure.
"""
from typing import Dict, Any, Optional, Callable
import asyncio
from collections import deque
import structlog

logger = structlog.get_logger(__name__)


class StreamHandler:
    """
    Handles WebSocket streaming with message queue management and backpressure.
    """
    
    def __init__(
        self,
        connection_id: str,
        max_queue_size: int = 1000,
        send_timeout: float = 5.0
    ):
        """
        Initialize stream handler.
        
        Args:
            connection_id: Unique connection ID
            max_queue_size: Maximum message queue size before backpressure
            send_timeout: Timeout for sending messages
        """
        self.connection_id = connection_id
        self.max_queue_size = max_queue_size
        self.send_timeout = send_timeout
        self.message_queue: asyncio.Queue = asyncio.Queue(maxsize=max_queue_size)
        self.is_running = False
        self.send_task: Optional[asyncio.Task] = None
    
    async def start(self, send_func: Callable):
        """
        Start the stream handler.
        
        Args:
            send_func: Function to send messages (takes message dict, returns None)
        """
        self.is_running = True
        self.send_task = asyncio.create_task(self._send_loop(send_func))
        logger.info("stream_handler_started", connection_id=self.connection_id)
    
    async def stop(self):
        """Stop the stream handler."""
        self.is_running = False
        if self.send_task:
            self.send_task.cancel()
            try:
                await self.send_task
            except asyncio.CancelledError:
                pass
        logger.info("stream_handler_stopped", connection_id=self.connection_id)
    
    async def send(self, message: Dict[str, Any]):
        """
        Queue a message for sending.
        
        Args:
            message: Message dictionary to send
        """
        try:
            # Check for backpressure
            if self.message_queue.qsize() >= self.max_queue_size:
                logger.warning(
                    "stream_backpressure",
                    connection_id=self.connection_id,
                    queue_size=self.message_queue.qsize()
                )
                # Optionally drop old messages or wait
                # For now, we'll wait with a timeout
                try:
                    await asyncio.wait_for(
                        self.message_queue.put(message),
                        timeout=1.0
                    )
                except asyncio.TimeoutError:
                    logger.error(
                        "stream_queue_full",
                        connection_id=self.connection_id
                    )
                    raise Exception("Message queue full")
            else:
                await self.message_queue.put(message)
        except Exception as e:
            logger.error(
                "stream_send_error",
                connection_id=self.connection_id,
                error=str(e)
            )
            raise
    
    async def _send_loop(self, send_func: Callable):
        """Internal loop for sending queued messages."""
        while self.is_running:
            try:
                # Get message from queue with timeout
                message = await asyncio.wait_for(
                    self.message_queue.get(),
                    timeout=1.0
                )
                
                # Send message
                try:
                    await asyncio.wait_for(
                        send_func(message),
                        timeout=self.send_timeout
                    )
                except asyncio.TimeoutError:
                    logger.error(
                        "stream_send_timeout",
                        connection_id=self.connection_id
                    )
                except Exception as e:
                    logger.error(
                        "stream_send_func_error",
                        connection_id=self.connection_id,
                        error=str(e)
                    )
                    # Stop on send error
                    break
                
                # Mark task as done
                self.message_queue.task_done()
                
            except asyncio.TimeoutError:
                # Timeout is normal when queue is empty
                continue
            except Exception as e:
                logger.error(
                    "stream_send_loop_error",
                    connection_id=self.connection_id,
                    error=str(e)
                )
                break
    
    def get_queue_size(self) -> int:
        """Get current queue size."""
        return self.message_queue.qsize()
    
    def is_backpressured(self) -> bool:
        """Check if handler is experiencing backpressure."""
        return self.message_queue.qsize() >= (self.max_queue_size * 0.8)


class StreamHandlerManager:
    """Manages multiple stream handlers."""
    
    def __init__(self):
        """Initialize stream handler manager."""
        self.handlers: Dict[str, StreamHandler] = {}
    
    def create_handler(
        self,
        connection_id: str,
        max_queue_size: int = 1000
    ) -> StreamHandler:
        """
        Create a new stream handler.
        
        Args:
            connection_id: Connection ID
            max_queue_size: Maximum queue size
            
        Returns:
            StreamHandler instance
        """
        handler = StreamHandler(connection_id, max_queue_size)
        self.handlers[connection_id] = handler
        return handler
    
    def get_handler(self, connection_id: str) -> Optional[StreamHandler]:
        """Get stream handler by connection ID."""
        return self.handlers.get(connection_id)
    
    async def remove_handler(self, connection_id: str):
        """Remove and stop a stream handler."""
        if connection_id in self.handlers:
            handler = self.handlers[connection_id]
            await handler.stop()
            del self.handlers[connection_id]
            logger.info("stream_handler_removed", connection_id=connection_id)
    
    def get_all_handlers(self) -> Dict[str, StreamHandler]:
        """Get all active handlers."""
        return self.handlers.copy()

