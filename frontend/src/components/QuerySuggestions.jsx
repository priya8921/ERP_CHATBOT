import React from 'react'
import { getSuggestedQueries } from '../data/suggestedQueries'
import './QuerySuggestions.css'

function QuerySuggestions({ onSelectQuery, hasMessages = false }) {
  const queries = getSuggestedQueries(hasMessages)

  if (queries.length === 0) {
    return null
  }

  return (
    <div className="query-suggestions">
      <div className="suggestions-header">
        <span className="suggestions-icon">💡</span>
        <span className="suggestions-title">
          {hasMessages ? 'Try asking:' : 'Suggested Queries'}
        </span>
      </div>
      <div className="suggestions-grid">
        {queries.map((query) => (
          <button
            key={query.id}
            className="suggestion-chip"
            onClick={() => onSelectQuery(query.text)}
            title={query.text}
          >
            <span className="chip-icon">{query.icon}</span>
            <span className="chip-text">{query.text}</span>
          </button>
        ))}
      </div>
    </div>
  )
}

export default QuerySuggestions

