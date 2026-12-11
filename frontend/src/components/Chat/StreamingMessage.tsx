/**
 * Streaming message component for real-time message rendering.
 */
import React, { useEffect, useState, useRef } from "react";
import { StreamingAPI, StreamMessage } from "../../services/streaming_api";

interface StreamingMessageProps {
  query: string;
  queryType?: string;
  onComplete?: (fullMessage: string) => void;
  onError?: (error: Error) => void;
}

export const StreamingMessage: React.FC<StreamingMessageProps> = ({
  query,
  queryType = "general",
  onComplete,
  onError,
}) => {
  const [message, setMessage] = useState<string>("");
  const [rows, setRows] = useState<any[]>([]);
  const [columns, setColumns] = useState<string[]>([]);
  const [progress, setProgress] = useState<{
    total_rows?: number;
    chunk_count?: number;
  }>({});
  const [isStreaming, setIsStreaming] = useState<boolean>(true);
  const [error, setError] = useState<Error | null>(null);
  const streamingAPI = useRef<StreamingAPI | null>(null);
  const messageBuffer = useRef<string>("");

  useEffect(() => {
    // Initialize streaming API
    const wsUrl = `${process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000"}/api/stream/ws`;
    streamingAPI.current = new StreamingAPI(wsUrl, {
      onMessage: handleMessage,
      onError: handleError,
      onClose: handleClose,
      onOpen: handleOpen,
      onProgress: handleProgress,
    });

    // Connect and send query
    streamingAPI.current
      .connect()
      .then(() => {
        streamingAPI.current?.sendQuery(query, queryType);
      })
      .catch((err) => {
        handleError(err);
      });

    // Cleanup on unmount
    return () => {
      streamingAPI.current?.close();
    };
  }, [query, queryType]);

  const handleMessage = (msg: StreamMessage): void => {
    switch (msg.type) {
      case "row":
        if (msg.data) {
          setRows((prev) => [...prev, msg.data]);
        }
        break;

      case "columns":
        if (msg.columns) {
          setColumns(msg.columns);
        }
        break;

      case "metadata":
        if (msg.status === "completed") {
          setIsStreaming(false);
          if (onComplete && messageBuffer.current) {
            onComplete(messageBuffer.current);
          }
        } else if (msg.status === "started") {
          setIsStreaming(true);
        }
        break;

      case "info":
      case "query_received":
        // Update message with info
        const infoText = msg.message || "";
        messageBuffer.current += infoText + "\n";
        setMessage(messageBuffer.current);
        break;

      case "error":
        const error = new Error(msg.message || "Unknown error");
        handleError(error);
        break;

      default:
        // Handle other message types
        messageBuffer.current += JSON.stringify(msg) + "\n";
        setMessage(messageBuffer.current);
    }
  };

  const handleError = (err: Error): void => {
    setError(err);
    setIsStreaming(false);
    onError?.(err);
  };

  const handleClose = (): void => {
    setIsStreaming(false);
  };

  const handleOpen = (): void => {
    setIsStreaming(true);
  };

  const handleProgress = (prog: { total_rows?: number; chunk_count?: number }): void => {
    setProgress(prog);
  };

  // Render table if we have rows and columns
  if (rows.length > 0 && columns.length > 0) {
    return (
      <div className="streaming-message">
        {isStreaming && (
          <div className="streaming-indicator">
            <div className="spinner" />
            <span>Streaming results...</span>
            {progress.total_rows && (
              <span className="progress-text">
                {progress.total_rows} rows
              </span>
            )}
          </div>
        )}

        <div className="table-container">
          <table className="result-table">
            <thead>
              <tr>
                {columns.map((col, idx) => (
                  <th key={idx}>{col}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, rowIdx) => (
                <tr key={rowIdx}>
                  {columns.map((col, colIdx) => (
                    <td key={colIdx}>{row[col] ?? ""}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {error && (
          <div className="error-message">
            Error: {error.message}
          </div>
        )}
      </div>
    );
  }

  // Render text message
  return (
    <div className="streaming-message">
      {isStreaming && (
        <div className="streaming-indicator">
          <div className="spinner" />
          <span>Processing...</span>
        </div>
      )}

      <div className="message-content">
        {message ? (
          <pre className="message-text">{message}</pre>
        ) : (
          <div className="placeholder">Waiting for response...</div>
        )}
      </div>

      {progress.total_rows && (
        <div className="progress-info">
          Processed {progress.total_rows} rows
        </div>
      )}

      {error && (
        <div className="error-message">
          Error: {error.message}
        </div>
      )}

      <style jsx>{`
        .streaming-message {
          padding: 1rem;
          border: 1px solid #e0e0e0;
          border-radius: 4px;
          margin: 0.5rem 0;
        }

        .streaming-indicator {
          display: flex;
          align-items: center;
          gap: 0.5rem;
          margin-bottom: 0.5rem;
          color: #666;
          font-size: 0.875rem;
        }

        .spinner {
          width: 16px;
          height: 16px;
          border: 2px solid #f3f3f3;
          border-top: 2px solid #3498db;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          0% {
            transform: rotate(0deg);
          }
          100% {
            transform: rotate(360deg);
          }
        }

        .progress-text {
          margin-left: auto;
          font-weight: 500;
        }

        .table-container {
          overflow-x: auto;
          margin-top: 1rem;
        }

        .result-table {
          width: 100%;
          border-collapse: collapse;
          font-size: 0.875rem;
        }

        .result-table th,
        .result-table td {
          padding: 0.5rem;
          border: 1px solid #e0e0e0;
          text-align: left;
        }

        .result-table th {
          background-color: #f5f5f5;
          font-weight: 600;
        }

        .message-content {
          margin-top: 0.5rem;
        }

        .message-text {
          white-space: pre-wrap;
          word-wrap: break-word;
          font-family: inherit;
          margin: 0;
        }

        .placeholder {
          color: #999;
          font-style: italic;
        }

        .progress-info {
          margin-top: 0.5rem;
          font-size: 0.875rem;
          color: #666;
        }

        .error-message {
          margin-top: 0.5rem;
          padding: 0.5rem;
          background-color: #fee;
          color: #c33;
          border-radius: 4px;
          font-size: 0.875rem;
        }
      `}</style>
    </div>
  );
};

