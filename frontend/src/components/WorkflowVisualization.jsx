import React, { useState } from 'react'
import CopyButton from './CopyButton'
import './WorkflowVisualization.css'

function WorkflowVisualization({ steps, sqlExecuted, columnsUsed, userQuery, queryType, isExpanded: initialExpanded = false }) {
  const [isExpanded, setIsExpanded] = useState(initialExpanded)

  // Only show if we have SQL query
  if (!sqlExecuted) {
    return null
  }

  return (
    <div className="details-section">
      <div 
        className="details-header"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="details-header-left">
          <span className="details-icon">🔍</span>
          <span className="details-title">Details</span>
        </div>
        <span className="details-toggle">{isExpanded ? '▼' : '▶'}</span>
      </div>

      {isExpanded && (
        <div className="details-content">
          <div className="details-section-block">
            <div className="details-section-header">
              <div className="details-section-label">SQL Query Executed:</div>
              <CopyButton text={sqlExecuted} label="Copy SQL" />
            </div>
            <pre className="details-sql">{sqlExecuted}</pre>
          </div>

          <div className="details-note">
            Every answer is backed by a transparent, read-only SQL query—so you always know where the data comes from.
          </div>
        </div>
      )}
    </div>
  )
}

export default WorkflowVisualization

