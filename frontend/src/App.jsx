import React, { useState, useRef, useEffect } from 'react'
import ChatContainer from './components/ChatContainer'
import { ToastProvider } from './context/ToastContext'
import { AuthProvider } from './context/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import './App.css'

function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <div className="app">
          <ProtectedRoute>
            <ChatContainer />
          </ProtectedRoute>
        </div>
      </ToastProvider>
    </AuthProvider>
  )
}

export default App
