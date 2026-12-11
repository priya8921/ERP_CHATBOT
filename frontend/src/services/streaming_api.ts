/**
 * WebSocket client for streaming query results.
 */
export interface StreamMessage {
  type: string;
  [key: string]: any;
}

export interface StreamCallbacks {
  onMessage?: (message: StreamMessage) => void;
  onError?: (error: Error) => void;
  onClose?: () => void;
  onOpen?: () => void;
  onProgress?: (progress: { total_rows?: number; chunk_count?: number }) => void;
}

export class StreamingAPI {
  private ws: WebSocket | null = null;
  private connectionId: string | null = null;
  private reconnectAttempts = 0;
  private maxReconnectAttempts = 5;
  private reconnectDelay = 1000;
  private callbacks: StreamCallbacks = {};
  private isManualClose = false;

  constructor(
    private url: string,
    private callbacks: StreamCallbacks = {}
  ) {
    this.callbacks = callbacks;
  }

  /**
   * Connect to WebSocket server.
   */
  connect(query?: string): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        const wsUrl = query
          ? `${this.url}?query=${encodeURIComponent(query)}`
          : this.url;

        this.ws = new WebSocket(wsUrl);

        this.ws.onopen = () => {
          this.reconnectAttempts = 0;
          this.isManualClose = false;
          this.callbacks.onOpen?.();
          resolve();
        };

        this.ws.onmessage = (event) => {
          try {
            const message: StreamMessage = JSON.parse(event.data);
            this.handleMessage(message);
          } catch (error) {
            console.error("Error parsing WebSocket message:", error);
            this.callbacks.onError?.(
              new Error(`Failed to parse message: ${error}`)
            );
          }
        };

        this.ws.onerror = (error) => {
          console.error("WebSocket error:", error);
          this.callbacks.onError?.(new Error("WebSocket connection error"));
          reject(error);
        };

        this.ws.onclose = (event) => {
          if (!this.isManualClose && this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnect();
          } else {
            this.callbacks.onClose?.();
          }
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  /**
   * Handle incoming WebSocket message.
   */
  private handleMessage(message: StreamMessage): void {
    switch (message.type) {
      case "connection":
        this.connectionId = message.connection_id;
        break;

      case "query_received":
        // Query was received, processing started
        break;

      case "row":
        // Data row received
        this.callbacks.onMessage?.(message);
        if (message.row_number) {
          this.callbacks.onProgress?.({
            total_rows: message.row_number,
          });
        }
        break;

      case "columns":
        // Column information received
        this.callbacks.onMessage?.(message);
        break;

      case "metadata":
        // Metadata received (start, progress, completion)
        this.callbacks.onMessage?.(message);
        if (message.total_rows) {
          this.callbacks.onProgress?.({
            total_rows: message.total_rows,
          });
        }
        break;

      case "error":
        this.callbacks.onError?.(
          new Error(message.message || "Unknown error")
        );
        break;

      case "info":
        // Informational message
        this.callbacks.onMessage?.(message);
        break;

      default:
        // Unknown message type, pass through
        this.callbacks.onMessage?.(message);
    }
  }

  /**
   * Send message to server.
   */
  send(message: StreamMessage): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message));
    } else {
      throw new Error("WebSocket is not connected");
    }
  }

  /**
   * Send query request.
   */
  sendQuery(query: string, queryType: string = "general"): void {
    this.send({
      type: "query",
      query: query,
      query_type: queryType,
    });
  }

  /**
   * Send ping to keep connection alive.
   */
  ping(): void {
    this.send({ type: "ping" });
  }

  /**
   * Close WebSocket connection.
   */
  close(): void {
    this.isManualClose = true;
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  /**
   * Reconnect to WebSocket server.
   */
  private reconnect(): void {
    this.reconnectAttempts++;
    const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1);

    setTimeout(() => {
      console.log(`Reconnecting... (attempt ${this.reconnectAttempts})`);
      this.connect().catch((error) => {
        console.error("Reconnection failed:", error);
      });
    }, delay);
  }

  /**
   * Get connection state.
   */
  getState(): number {
    return this.ws?.readyState ?? WebSocket.CLOSED;
  }

  /**
   * Check if connected.
   */
  isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }
}

