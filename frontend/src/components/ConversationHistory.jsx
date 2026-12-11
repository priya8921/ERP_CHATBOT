import React, { useState } from 'react'
import { exportConversation } from '../utils/exportUtils'
import { useToast } from '../context/ToastContext'
import './ConversationHistory.css'

function ConversationHistory({ messages, onLoadConversation, onClear }) {
  const [isOpen, setIsOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const { showToast } = useToast()

  // Get saved conversations from localStorage
  const [savedConversations, setSavedConversations] = useState(() => {
    try {
      const saved = localStorage.getItem('analytra_conversations')
      return saved ? JSON.parse(saved) : []
    } catch {
      return []
    }
  })

  const saveCurrentConversation = () => {
    if (messages.length <= 1) {
      showToast('No conversation to save', 'info')
      return
    }

    const conversation = {
      id: Date.now(),
      title: messages[1]?.content?.substring(0, 50) || 'Untitled Conversation',
      messages: messages,
      timestamp: new Date().toISOString()
    }

    const updated = [conversation, ...savedConversations].slice(0, 10) // Keep last 10
    setSavedConversations(updated)
    localStorage.setItem('analytra_conversations', JSON.stringify(updated))
    showToast('Conversation saved', 'success')
  }

  const handleExport = (format) => {
    exportConversation(messages, format)
    showToast(`Exported as ${format.toUpperCase()}`, 'success')
  }

  const filteredConversations = savedConversations.filter(conv =>
    conv.title.toLowerCase().includes(searchTerm.toLowerCase())
  )

  return (
    <div className="conversation-history">
      <button
        className="history-trigger"
        onClick={() => setIsOpen(!isOpen)}
        title="Conversation History"
      >
        <span className="history-icon">📚</span>
        <span className="history-text">History</span>
      </button>

      {isOpen && (
        <div className="history-panel">
          <div className="history-header">
            <h3>Conversation History</h3>
            <button
              className="close-button"
              onClick={() => setIsOpen(false)}
            >
              ×
            </button>
          </div>

          <div className="history-actions">
            <button
              className="action-btn save-btn"
              onClick={saveCurrentConversation}
            >
              💾 Save Current
            </button>
            <button
              className="action-btn export-btn"
              onClick={() => handleExport('pdf')}
            >
              📥 Export PDF
            </button>
            {onClear && (
              <button
                className="action-btn clear-btn"
                onClick={onClear}
              >
                🗑️ Clear
              </button>
            )}
          </div>

          <div className="history-search">
            <input
              type="text"
              placeholder="Search conversations..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="search-input"
            />
          </div>

          <div className="history-list">
            {filteredConversations.length === 0 ? (
              <div className="empty-history">
                {searchTerm ? 'No conversations found' : 'No saved conversations'}
              </div>
            ) : (
              filteredConversations.map((conv) => (
                <div
                  key={conv.id}
                  className="history-item"
                  onClick={() => {
                    if (onLoadConversation) {
                      onLoadConversation(conv.messages)
                    }
                    setIsOpen(false)
                  }}
                >
                  <div className="history-item-title">{conv.title}</div>
                  <div className="history-item-date">
                    {new Date(conv.timestamp).toLocaleDateString()}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  )
}

export default ConversationHistory

