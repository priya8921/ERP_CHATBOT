import React, { useState } from 'react'
import CopyButton from './CopyButton'
import ExportMenu from './ExportMenu'
import { useToast } from '../context/ToastContext'
import './MessageActions.css'

function MessageActions({ message, onRegenerate, onFeedback }) {
  const [feedback, setFeedback] = useState(null)
  const { showToast } = useToast()

  const handleFeedback = (type) => {
    setFeedback(type)
    if (onFeedback) {
      onFeedback(message.id, type)
    }
    showToast(
      type === 'positive' ? 'Thanks for your feedback!' : 'Feedback recorded',
      'success'
    )
  }


  if (message.role === 'user') {
    return null
  }

  return (
    <div className="message-actions">
      <div className="actions-left">
        <button
          className={`action-button feedback-button ${feedback === 'positive' ? 'active' : ''}`}
          onClick={() => handleFeedback('positive')}
          title="Helpful"
          aria-label="Mark as helpful"
        >
          <span className="action-icon">👍</span>
        </button>
        <button
          className={`action-button feedback-button ${feedback === 'negative' ? 'active' : ''}`}
          onClick={() => handleFeedback('negative')}
          title="Not helpful"
          aria-label="Mark as not helpful"
        >
          <span className="action-icon">👎</span>
        </button>
      </div>
      <div className="actions-right">
        <CopyButton 
          text={message.content} 
          label="Copy" 
          className="action-copy"
        />
        {onRegenerate && (
          <button
            className="action-button"
            onClick={() => onRegenerate(message.user_query || message.content)}
            title="Regenerate response"
            aria-label="Regenerate response"
          >
            <span className="action-icon">🔄</span>
            <span className="action-text">Regenerate</span>
          </button>
        )}
        <ExportMenu 
          content={message.content}
          filename={`analytra_message_${message.id}`}
        />
      </div>
    </div>
  )
}

export default MessageActions

