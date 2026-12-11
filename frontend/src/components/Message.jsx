import React from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import WorkflowVisualization from './WorkflowVisualization'
import MessageActions from './MessageActions'
import DataTable from './DataTable'
import './Message.css'

function Message({ message, onRegenerate, onFeedback }) {
  const isUser = message.role === 'user'
  const isError = message.isError

  // Extract table from markdown if present
  const extractTable = (content) => {
    if (!content) return null
    
    // Try multiple regex patterns to catch different table formats
    const patterns = [
      // Standard markdown table: | col1 | col2 |\n| --- | --- |\n| data | data |
      /(\|[^\n]+\|\s*\n\|[\s\-:]+\|\s*\n(?:\|[^\n]+\|\s*\n?)+)/g,
      // Tables with varying separator formats
      /(\|[^\n]+\|\s*\n\|[\s\-:]+[\|\s]*\n(?:\|[^\n]+\|\s*\n?)+)/g,
      // Tables that might have extra spaces
      /(\|\s*[^\n]+\s*\|\s*\n\|\s*[\s\-:]+\s*\|\s*\n(?:\|\s*[^\n]+\s*\|\s*\n?)+)/g,
      // Tables without separator line (just header and rows)
      /(\|[^\n]+\|\s*\n(?:\|[^\n]+\|\s*\n?)+)/g,
      // Tables with tab-separated values (if converted)
      /([^\n]+\t[^\n]+(?:\n[^\n]+\t[^\n]+)+)/g,
    ]
    
    for (const pattern of patterns) {
      const matches = content.match(pattern)
      if (matches && matches.length > 0) {
        // Return the largest table found
        const table = matches.sort((a, b) => b.length - a.length)[0].trim()
        // Verify it's actually a table (has at least header and one data row, or 2+ rows)
        const lines = table.split('\n').filter(l => l.trim())
        if (lines.length >= 2) {
          // Check if it looks like a table (has multiple columns)
          const firstLine = lines[0]
          const columnCount = (firstLine.match(/\|/g) || []).length
          // If it has pipes or tabs, it's likely a table
          if (columnCount > 1 || firstLine.includes('\t')) {
            return table
          }
        }
      }
    }
    
    return null
  }

  // Convert structured data to markdown table if present
  const convertDataToTable = (data) => {
    if (!data || typeof data !== 'object') return null
    
    // If it's an array of objects, convert to table
    if (Array.isArray(data) && data.length > 0) {
      const firstItem = data[0]
      if (typeof firstItem === 'object' && firstItem !== null) {
        const headers = Object.keys(firstItem)
        if (headers.length > 0) {
          // Create markdown table
          let table = '| ' + headers.join(' | ') + ' |\n'
          table += '| ' + headers.map(() => '---').join(' | ') + ' |\n'
          
          data.forEach(item => {
            const row = headers.map(header => {
              const value = item[header]
              return value !== null && value !== undefined ? String(value) : ''
            })
            table += '| ' + row.join(' | ') + ' |\n'
          })
          
          return table.trim()
        }
      }
    }
    
    return null
  }
  
  // Check for structured data first (from backend)
  let tableMarkdown = null
  if (message.result_data && Array.isArray(message.result_data)) {
    tableMarkdown = convertDataToTable(message.result_data)
  }
  
  // If no structured data, try to extract from markdown content
  if (!tableMarkdown) {
    tableMarkdown = extractTable(message.content)
  }
  
  const hasTable = tableMarkdown !== null && tableMarkdown.length > 0
  
  // Remove table from content for ReactMarkdown
  const contentWithoutTable = hasTable && tableMarkdown
    ? message.content.replace(tableMarkdown, '').trim()
    : message.content

  return (
    <div className={`message ${message.role} ${isError ? 'error' : ''}`}>
      <div className="message-content">
        {isError && (
          <div className="error-header">
            <span className="error-icon">⚠️</span>
            <span className="error-title">Error</span>
            {message.errorType && (
              <span className="error-type">{message.errorType}</span>
            )}
          </div>
        )}
        <div className="message-text">
          {hasTable && tableMarkdown ? (
            <>
              <DataTable markdownTable={tableMarkdown} />
              {contentWithoutTable && contentWithoutTable.trim() && (
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {contentWithoutTable}
                </ReactMarkdown>
              )}
            </>
          ) : (
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          )}
        </div>
        
        {/* Details Section with SQL Query */}
        {message.sql_executed && message.role === 'assistant' && (
          <WorkflowVisualization 
            steps={message.chain_of_thought}
            sqlExecuted={message.sql_executed}
            columnsUsed={message.columns_used}
            userQuery={message.user_query}
            queryType={message.query_type}
            isExpanded={false}
          />
        )}
        
        {/* Error Suggestion */}
        {isError && message.errorSuggestion && (
          <div className="error-suggestion">
            <span className="suggestion-icon">💡</span>
            <span className="suggestion-text">{message.errorSuggestion}</span>
          </div>
        )}
        
        {/* Error Retry Button */}
        {isError && message.retryQuery && (
          <div className="error-actions">
            <button
              className="retry-button"
              onClick={() => onRegenerate && onRegenerate(message.retryQuery)}
            >
              <span className="retry-icon">🔄</span>
              <span>Retry Query</span>
            </button>
          </div>
        )}
        
        {/* Performance Metrics */}
        {!isError && message.role === 'assistant' && (
          <div className="message-metrics">
            {message.cached && (
              <span className="cache-badge" title="This response was served from cache">
                💾 Cached
              </span>
            )}
          </div>
        )}
        
        {/* Message Actions */}
        {!isError && message.role === 'assistant' && (
          <MessageActions 
            message={message}
            onRegenerate={onRegenerate}
            onFeedback={onFeedback}
          />
        )}
        
        <div className="message-time">
          {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </div>
      </div>
    </div>
  )
}

export default Message
