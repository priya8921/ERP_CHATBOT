import React, { useState } from 'react'
import './MessageInput.css'

function MessageInput({ onSend, disabled, inputRef }) {
  const [input, setInput] = useState('')

  const handleSubmit = (e) => {
    e.preventDefault()
    if (input.trim() && !disabled) {
      onSend(input)
      setInput('')
    }
  }

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit(e)
    }
  }

  return (
    <div className="message-input-container">
      <form onSubmit={handleSubmit} className="message-input-wrapper">
        <input
          ref={inputRef}
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Ask about procurement data, calculations, or forecasts..."
          disabled={disabled}
          className="message-input"
        />
        <button
          type="submit"
          disabled={!input.trim() || disabled}
          className="send-button"
        >
          {disabled ? '⏳' : '➤'}
        </button>
      </form>
    </div>
  )
}

export default MessageInput
