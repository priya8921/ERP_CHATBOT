import React, { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { getApiUrl } from '../config/api'

const AuthContext = createContext(null)

export const useAuth = () => {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null)
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [permissions, setPermissions] = useState([])

  // Check authentication status on mount
  const checkAuth = useCallback(async () => {
    try {
      const response = await fetch(getApiUrl('/api/auth/me'), {
        credentials: 'include'
      })

      if (response.ok) {
        const userData = await response.json()
        setUser(userData)
        setIsAuthenticated(true)
        
        // Fetch permissions
        try {
          const permResponse = await fetch(getApiUrl('/api/auth/permissions'), {
            credentials: 'include'
          })
          if (permResponse.ok) {
            const permData = await permResponse.json()
            setPermissions(permData.permissions || [])
          }
        } catch (err) {
          console.error('Failed to fetch permissions:', err)
        }
      } else {
        setUser(null)
        setIsAuthenticated(false)
        setPermissions([])
      }
    } catch (error) {
      console.error('Auth check failed:', error)
      setUser(null)
      setIsAuthenticated(false)
      setPermissions([])
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    checkAuth()
  }, [checkAuth])

  const login = async (username, password) => {
    try {
      const response = await fetch(getApiUrl('/api/auth/login'), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        credentials: 'include',
        body: JSON.stringify({ username, password })
      })

      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Login failed' }))
        throw new Error(error.detail || `Login failed: ${response.status} ${response.statusText}`)
      }

      const data = await response.json()
      setUser(data.user)
      setIsAuthenticated(true)

      // Fetch permissions
      try {
        const permResponse = await fetch(getApiUrl('/api/auth/permissions'), {
          credentials: 'include'
        })
        if (permResponse.ok) {
          const permData = await permResponse.json()
          setPermissions(permData.permissions || [])
        }
      } catch (err) {
        console.error('Failed to fetch permissions:', err)
      }

      return { success: true }
    } catch (error) {
      console.error('Login error:', error)
      return { success: false, error: error.message }
    }
  }

  const logout = async () => {
    try {
      await fetch(getApiUrl('/api/auth/logout'), {
        method: 'POST',
        credentials: 'include'
      })
    } catch (error) {
      console.error('Logout failed:', error)
    } finally {
      setUser(null)
      setIsAuthenticated(false)
      setPermissions([])
    }
  }

  const hasPermission = (permission) => {
    if (!isAuthenticated || !user) return false
    // Admin role has all permissions
    if (user.role_name === 'admin') return true
    return permissions.includes(permission)
  }

  const hasRole = (roleName) => {
    if (!isAuthenticated || !user) return false
    return user.role_name === roleName
  }

  const value = {
    user,
    isAuthenticated,
    isLoading,
    permissions,
    login,
    logout,
    checkAuth,
    hasPermission,
    hasRole
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

