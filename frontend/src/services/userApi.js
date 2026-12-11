import { getApiUrl } from '../config/api'

/**
 * User Management API service
 */
export const userApi = {
  /**
   * List all users with optional filters
   */
  async listUsers(filters = {}) {
    const { roleId, isActive, limit = 100, offset = 0 } = filters
    
    const params = new URLSearchParams()
    if (roleId) params.append('role_id', roleId)
    if (isActive !== undefined) params.append('is_active', isActive.toString())
    params.append('limit', limit.toString())
    params.append('offset', offset.toString())
    
    const response = await fetch(getApiUrl(`/api/users?${params.toString()}`), {
      credentials: 'include'
    })

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to fetch users' }))
      throw new Error(error.detail || 'Failed to fetch users')
    }

    return response.json()
  },

  /**
   * Get a single user by ID
   */
  async getUser(userId) {
    const response = await fetch(getApiUrl(`/api/users/${userId}`), {
      credentials: 'include'
    })

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to fetch user' }))
      throw new Error(error.detail || 'Failed to fetch user')
    }

    return response.json()
  },

  /**
   * Create a new user
   */
  async createUser(userData) {
    const response = await fetch(getApiUrl('/api/users'), {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      credentials: 'include',
      body: JSON.stringify(userData)
    })

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to create user' }))
      throw new Error(error.detail || 'Failed to create user')
    }

    return response.json()
  },

  /**
   * Update an existing user
   */
  async updateUser(userId, userData) {
    const response = await fetch(getApiUrl(`/api/users/${userId}`), {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json'
      },
      credentials: 'include',
      body: JSON.stringify(userData)
    })

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to update user' }))
      throw new Error(error.detail || 'Failed to update user')
    }

    return response.json()
  },

  /**
   * Delete (deactivate) a user
   */
  async deleteUser(userId) {
    const response = await fetch(getApiUrl(`/api/users/${userId}`), {
      method: 'DELETE',
      credentials: 'include'
    })

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to delete user' }))
      throw new Error(error.detail || 'Failed to delete user')
    }

    return null
  },

  /**
   * List all available roles
   */
  async listRoles() {
    const response = await fetch(getApiUrl('/api/users/roles/list'), {
      credentials: 'include'
    })

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Failed to fetch roles' }))
      throw new Error(error.detail || 'Failed to fetch roles')
    }

    return response.json()
  }
}

