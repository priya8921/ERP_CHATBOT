import React, { createContext, useContext } from 'react'
import { Toaster, toast } from 'react-hot-toast'

const ToastContext = createContext()

export const useToast = () => {
  const context = useContext(ToastContext)
  if (!context) {
    throw new Error('useToast must be used within ToastProvider')
  }
  return context
}

export const ToastProvider = ({ children }) => {
  const showToast = (message, type = 'success') => {
    switch (type) {
      case 'success':
        toast.success(message, {
          duration: 3000,
          position: 'top-right',
          style: {
            background: '#2d2d2d',
            color: '#e0e0e0',
            border: '1px solid #3d3d3d',
          },
        })
        break
      case 'error':
        toast.error(message, {
          duration: 4000,
          position: 'top-right',
          style: {
            background: '#2d1a1a',
            color: '#ff6b6b',
            border: '1px solid #5a2a2a',
          },
        })
        break
      case 'info':
        toast(message, {
          duration: 3000,
          position: 'top-right',
          icon: 'ℹ️',
          style: {
            background: '#1e1e2e',
            color: '#e0e0e0',
            border: '1px solid #3d3d3d',
          },
        })
        break
      default:
        toast(message, {
          duration: 3000,
          position: 'top-right',
          style: {
            background: '#2d2d2d',
            color: '#e0e0e0',
            border: '1px solid #3d3d3d',
          },
        })
    }
  }

  return (
    <ToastContext.Provider value={{ showToast }}>
      {children}
      <Toaster />
    </ToastContext.Provider>
  )
}

