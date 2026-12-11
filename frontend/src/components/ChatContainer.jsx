import React, { useState, useRef, useEffect, useCallback } from 'react'
import MessageList from './MessageList'
import MessageInput from './MessageInput'
import DashboardCards from './DashboardCards'
import QuerySuggestions from './QuerySuggestions'
import ConversationHistory from './ConversationHistory'
import SettingsIcon from './SettingsIcon'
import SettingsModal from './SettingsModal'
import { useKeyboardShortcuts } from '../hooks/useKeyboardShortcuts'
import { useAuth } from '../context/AuthContext'
import { getApiUrl } from '../config/api'
import './ChatContainer.css'

function ChatContainer() {
  const { user, logout } = useAuth()
  const [messages, setMessages] = useState([
    {
      id: 1,
      role: 'assistant',
      content: "👋 Hello! I'm Analytra. I can help you query procurement data, calculate totals, analyze supplier performance, and more.",
      timestamp: new Date()
    }
  ])
  const [isLoading, setIsLoading] = useState(false)
  const [loadingStage, setLoadingStage] = useState('thinking')
  const [showSettings, setShowSettings] = useState(false)
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  // Helper function to extract previous queries from messages
  const getPreviousQueries = useCallback((currentMessages, maxQueries = 8) => {
    const previousQueries = []
    
    // Skip the first message (greeting) and current user message
    // Extract pairs of user query and assistant response
    for (let i = 1; i < currentMessages.length; i += 2) {
      const userMsg = currentMessages[i]
      const assistantMsg = currentMessages[i + 1]
      
      if (userMsg && userMsg.role === 'user' && assistantMsg && assistantMsg.role === 'assistant') {
        // Skip error messages
        if (assistantMsg.isError) continue
        
        previousQueries.push({
          query: userMsg.content || userMsg.user_query || '',
          response: assistantMsg.content || ''
        })
        
        // Limit to last N queries to manage token usage
        if (previousQueries.length >= maxQueries) break
      }
    }
    
    // Reverse to get most recent first (but we'll send oldest first for context)
    return previousQueries.reverse()
  }, [])

  const sendMessage = useCallback(async (content) => {
    if (!content.trim() || isLoading) return

    // Optimistic UI: Add user message immediately for better perceived speed
    const userMessage = {
      id: Date.now(),
      role: 'user',
      content: content.trim(),
      timestamp: new Date()
    }
    setMessages(prev => [...prev, userMessage])
    setIsLoading(true)
    setLoadingStage('thinking')
    
    // Scroll to bottom immediately to show user message
    setTimeout(() => {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, 100)

    // Track start time for performance metrics
    const startTime = performance.now()

    // Simulate loading stages for better UX
    let stageTimer1, stageTimer2
    stageTimer1 = setTimeout(() => setLoadingStage('fetching'), 500)
    stageTimer2 = setTimeout(() => setLoadingStage('formatting'), 1500)

    try {
      // Extract previous queries for context (before adding current message)
      const previousQueries = getPreviousQueries(messages, 8)
      
      // Call backend API
      const response = await fetch(getApiUrl('/api/chat/query'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: content.trim(),
          context: {
            previous_queries: previousQueries
          }
        })
      })

      const data = await response.json()

      if (!response.ok) {
        // Parse error response from backend
        let errorMessage = 'An error occurred processing your query.'
        let errorSuggestion = null
        let errorType = 'general'
        
        if (data.detail) {
          // FastAPI error format: {"detail": "..."}
          if (typeof data.detail === 'string') {
            errorMessage = data.detail
          } else if (data.detail.message) {
            errorMessage = data.detail.message
          } else if (data.detail.error) {
            errorMessage = data.detail.error
          }
        } else if (data.message) {
          errorMessage = data.message
        } else if (data.error) {
          errorMessage = data.error
        } else if (data.response) {
          errorMessage = data.response
        }
        
        // Provide helpful context and suggestions for common errors
        if (errorMessage.includes('OpenAI API key') || errorMessage.includes('OPENAI_API_KEY')) {
          errorMessage = '⚠️ OpenAI API key is not configured.'
          errorSuggestion = 'Please set OPENAI_API_KEY in your environment variables or .env file.'
          errorType = 'configuration'
        } else if (errorMessage.includes('database') || errorMessage.includes('connection') || errorMessage.includes('SQL')) {
          errorSuggestion = 'The database connection may be unavailable. Please check if the database service is running.'
          errorType = 'database'
        } else if (errorMessage.includes('timeout') || errorMessage.includes('timed out')) {
          errorSuggestion = 'The query took too long to process. Try refining your query or breaking it into smaller parts.'
          errorType = 'timeout'
        } else if (errorMessage.includes('syntax') || errorMessage.includes('invalid')) {
          errorSuggestion = 'There might be an issue with the query syntax. Try rephrasing your question.'
          errorType = 'syntax'
        } else if (errorMessage.includes('not found') || errorMessage.includes('does not exist')) {
          errorSuggestion = 'The requested data might not exist. Try asking about different data or check your query.'
          errorType = 'not_found'
        }
        
        const errorMsg = {
          id: Date.now() + 1,
          role: 'assistant',
          content: errorMessage,
          errorSuggestion: errorSuggestion,
          errorType: errorType,
          timestamp: new Date(),
          isError: true,
          retryQuery: content.trim()
        }
        setMessages(prev => [...prev, errorMsg])
        return
      }
      
      // Calculate response time
      const responseTime = (performance.now() - startTime) / 1000
      
      // Success - Add assistant response
      const assistantMessage = {
        id: Date.now() + 1,
        role: 'assistant',
        content: data.response || data.message || 'I received your query. The query processing pipeline is being set up.',
        timestamp: new Date(),
        chain_of_thought: data.chain_of_thought || null,
        sql_executed: data.sql_executed || null,
        columns_used: data.columns_used || null,
        query_type: data.query_type || 'general',
        cached: data.cached || false,
        duration_seconds: data.duration_seconds || responseTime,
        user_query: content.trim()
      }
      setMessages(prev => [...prev, assistantMessage])
    } catch (error) {
      console.error('Error sending message:', error)
      
      // Network errors or other exceptions
      let errorMessage = '⚠️ Unable to process your query.'
      let errorSuggestion = null
      let errorType = 'network'
      
      if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
        errorMessage = '⚠️ Unable to connect to the backend API.'
        errorSuggestion = 'Please ensure the backend server is running on port 8000. Check your network connection and try again.'
      } else if (error.message.includes('timeout')) {
        errorMessage = '⚠️ Request timed out.'
        errorSuggestion = 'The server took too long to respond. Please try again or check your connection.'
      } else {
        errorSuggestion = `Error details: ${error.message}. Please try again or contact support if the issue persists.`
      }
      
      const errorMsg = {
        id: Date.now() + 1,
        role: 'assistant',
        content: errorMessage,
        errorSuggestion: errorSuggestion,
        errorType: errorType,
        timestamp: new Date(),
        isError: true,
        retryQuery: content.trim()
      }
      setMessages(prev => [...prev, errorMsg])
    } finally {
      clearTimeout(stageTimer1)
      clearTimeout(stageTimer2)
      setIsLoading(false)
      setLoadingStage('thinking')
    }
  }, [isLoading, messages, getPreviousQueries])

  const handleSuggestionClick = (queryText) => {
    sendMessage(queryText)
  }

  // Keyboard shortcuts
  useKeyboardShortcuts({
    onSend: sendMessage,
    onFocusInput: () => inputRef.current?.focus(),
    onClear: () => {
      if (inputRef.current) {
        inputRef.current.value = ''
      }
    },
    inputRef
  })

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h1>🤖 Analytra</h1>
        <div className="header-actions">
          <ConversationHistory
            messages={messages}
            onLoadConversation={(loadedMessages) => {
              setMessages(loadedMessages)
            }}
            onClear={() => {
              setMessages([{
                id: 1,
                role: 'assistant',
                content: "👋 Hello! I'm Analytra. I can help you query procurement data, calculate totals, analyze supplier performance, and more.",
                timestamp: new Date()
              }])
            }}
          />
          {user && (
            <div className="user-info">
              <span className="user-name">{user.full_name || user.username}</span>
              <span className="user-role">{user.role_name}</span>
            </div>
          )}
          <SettingsIcon onClick={() => setShowSettings(true)} />
          <button 
            className="logout-button"
            onClick={logout}
            title="Logout"
          >
            Logout
          </button>
          <div className="status-indicator">
            <span className="status-dot"></span>
            <span>Connected</span>
          </div>
        </div>
      </div>
      
      <DashboardCards />
      
      {messages.length <= 1 && (
        <QuerySuggestions 
          onSelectQuery={handleSuggestionClick}
          hasMessages={messages.length > 1}
        />
      )}
      
      <MessageList 
        messages={messages} 
        isLoading={isLoading}
        loadingStage={loadingStage}
        messagesEndRef={messagesEndRef}
        onRegenerate={(query) => sendMessage(query)}
        onFeedback={(messageId, type) => {
          console.log('Feedback:', messageId, type)
          // Could send to backend for analytics
        }}
      />
      
      <MessageInput 
        onSend={sendMessage} 
        disabled={isLoading}
        inputRef={inputRef}
      />
      
      <SettingsModal 
        isOpen={showSettings}
        onClose={() => setShowSettings(false)}
      />
    </div>
  )
}

export default ChatContainer
