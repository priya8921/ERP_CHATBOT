import { getApiUrl } from '../config/api'

/**
 * Authentication API service
 */
export const authApi = {
  /**
   * Login with username and password
   */
  async login(username, password) {
    const response = await fetch(getApiUrl('/api/auth/login'), {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      credentials: 'include',
      body: JSON.stringify({ username, password })
    })

    if (!response.ok) {
      const error = await response.json()
      throw new Error(error.detail || 'Login failed')
    }

    return response.json()
  },

  /**
   * Logout current user
   */
  async logout() {
    const response = await fetch(getApiUrl('/api/auth/logout'), {
      method: 'POST',
      credentials: 'include'
    })

    if (!response.ok) {
      throw new Error('Logout failed')
    }

    return response.json()
  },

  /**
   * Get current user information
   */
  async getCurrentUser() {
    const response = await fetch(getApiUrl('/api/auth/me'), {
      credentials: 'include'
    })

    if (!response.ok) {
      throw new Error('Failed to get current user')
    }

    return response.json()
  },

  /**
   * Get current user's permissions
   */
  async getPermissions() {
    const response = await fetch(getApiUrl('/api/auth/permissions'), {
      credentials: 'include'
    })

    if (!response.ok) {
      throw new Error('Failed to get permissions')
    }

    return response.json()
  }
}

