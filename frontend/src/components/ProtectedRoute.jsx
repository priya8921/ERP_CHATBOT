import React from 'react'
import { useAuth } from '../context/AuthContext'
import Login from './Login'

/**
 * ProtectedRoute component that requires authentication
 * Optionally checks for specific permissions
 */
function ProtectedRoute({ children, requirePermission = null }) {
  const { isAuthenticated, isLoading, hasPermission } = useAuth()

  // Show loading state
  if (isLoading) {
    return (
      <div style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        minHeight: '100vh' 
      }}>
        <div>Loading...</div>
      </div>
    )
  }

  // Not authenticated - show login
  if (!isAuthenticated) {
    return <Login />
  }

  // Check permission if required
  if (requirePermission && !hasPermission(requirePermission)) {
    return (
      <div style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        minHeight: '100vh',
        flexDirection: 'column',
        gap: '20px'
      }}>
        <div style={{ fontSize: '48px' }}>🔒</div>
        <h2>Access Denied</h2>
        <p>You don't have permission to access this page.</p>
        <p style={{ color: '#666', fontSize: '14px' }}>
          Required permission: {requirePermission}
        </p>
      </div>
    )
  }

  // Authenticated and authorized - render children
  return <>{children}</>
}

export default ProtectedRoute

