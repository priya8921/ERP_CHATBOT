import React from 'react'
import Message from './Message'
import LoadingMessage from './LoadingMessage'
import './MessageList.css'

function MessageList({ messages, isLoading, loadingStage, messagesEndRef, onRegenerate, onFeedback }) {
  return (
    <div className="message-list">
      {messages.map((message) => (
        <Message 
          key={message.id} 
          message={message}
          onRegenerate={onRegenerate}
          onFeedback={onFeedback}
        />
      ))}
      
      {isLoading && <LoadingMessage stage={loadingStage} />}
      
      <div ref={messagesEndRef} />
    </div>
  )
}

export default MessageList
