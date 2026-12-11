import React, { useState, useEffect } from 'react'
import { useAuth } from '../context/AuthContext'
import { userApi } from '../services/userApi'
import UserForm from './UserForm'
import { useToast } from '../context/ToastContext'
import './UserManagement.css'

function UserManagement() {
  const { hasPermission } = useAuth()
  const { showToast } = useToast()
  const [users, setUsers] = useState([])
  const [roles, setRoles] = useState([])
  const [loading, setLoading] = useState(true)
  const [showUserForm, setShowUserForm] = useState(false)
  const [editingUser, setEditingUser] = useState(null)
  const [filters, setFilters] = useState({
    roleId: '',
    isActive: undefined,
    search: ''
  })

  const canCreateUsers = hasPermission('create_users')
  const canUpdateUsers = hasPermission('update_users')
  const canDeleteUsers = hasPermission('delete_users')

  useEffect(() => {
    loadRoles()
    loadUsers()
  }, [])

  useEffect(() => {
    loadUsers()
  }, [filters])

  const loadRoles = async () => {
    try {
      const data = await userApi.listRoles()
      setRoles(data.roles || [])
    } catch (error) {
      console.error('Failed to load roles:', error)
      showToast('Failed to load roles', 'error')
    }
  }

  const loadUsers = async () => {
    setLoading(true)
    try {
      const data = await userApi.listUsers({
        roleId: filters.roleId || undefined,
        isActive: filters.isActive,
        limit: 1000,
        offset: 0
      })
      setUsers(data.users || [])
    } catch (error) {
      console.error('Failed to load users:', error)
      showToast('Failed to load users', 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleCreateUser = () => {
    setEditingUser(null)
    setShowUserForm(true)
  }

  const handleEditUser = (user) => {
    setEditingUser(user)
    setShowUserForm(true)
  }

  const handleDeleteUser = async (user) => {
    if (!window.confirm(`Are you sure you want to deactivate ${user.username}?`)) {
      return
    }

    try {
      await userApi.deleteUser(user.user_id)
      showToast(`User ${user.username} has been deactivated`, 'success')
      loadUsers()
    } catch (error) {
      console.error('Failed to delete user:', error)
      showToast(error.message || 'Failed to deactivate user', 'error')
    }
  }

  const handleFormSuccess = () => {
    showToast(
      editingUser 
        ? `User ${editingUser.username} updated successfully` 
        : 'User created successfully',
      'success'
    )
    loadUsers()
  }

  const filteredUsers = users.filter(user => {
    if (filters.search) {
      const searchLower = filters.search.toLowerCase()
      return (
        user.username.toLowerCase().includes(searchLower) ||
        user.email.toLowerCase().includes(searchLower) ||
        (user.full_name && user.full_name.toLowerCase().includes(searchLower))
      )
    }
    return true
  })

  const formatDate = (dateString) => {
    if (!dateString) return 'Never'
    try {
      const date = new Date(dateString)
      return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    } catch {
      return 'Invalid date'
    }
  }

  if (loading && users.length === 0) {
    return (
      <div className="user-management-loading">
        <div className="loading-spinner"></div>
        <p>Loading users...</p>
      </div>
    )
  }

  return (
    <div className="user-management">
      <div className="user-management-header">
        <h3>User Management</h3>
        {canCreateUsers && (
          <button 
            className="user-management-create-button"
            onClick={handleCreateUser}
          >
            + Create User
          </button>
        )}
      </div>

      <div className="user-management-filters">
        <div className="filter-group">
          <label htmlFor="search">Search</label>
          <input
            id="search"
            type="text"
            placeholder="Search by username, email, or name..."
            value={filters.search}
            onChange={(e) => setFilters(prev => ({ ...prev, search: e.target.value }))}
          />
        </div>

        <div className="filter-group">
          <label htmlFor="role-filter">Role</label>
          <select
            id="role-filter"
            value={filters.roleId}
            onChange={(e) => setFilters(prev => ({ ...prev, roleId: e.target.value }))}
          >
            <option value="">All Roles</option>
            {roles.map(role => (
              <option key={role.role_id} value={role.role_id}>
                {role.role_name.charAt(0).toUpperCase() + role.role_name.slice(1)}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="status-filter">Status</label>
          <select
            id="status-filter"
            value={filters.isActive === undefined ? '' : filters.isActive.toString()}
            onChange={(e) => {
              const value = e.target.value
              setFilters(prev => ({ 
                ...prev, 
                isActive: value === '' ? undefined : value === 'true' 
              }))
            }}
          >
            <option value="">All</option>
            <option value="true">Active</option>
            <option value="false">Inactive</option>
          </select>
        </div>
      </div>

      <div className="user-management-table-container">
        <table className="user-management-table">
          <thead>
            <tr>
              <th>Username</th>
              <th>Email</th>
              <th>Full Name</th>
              <th>Role</th>
              <th>Status</th>
              <th>Last Login</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredUsers.length === 0 ? (
              <tr>
                <td colSpan="7" className="no-users">
                  {loading ? 'Loading...' : 'No users found'}
                </td>
              </tr>
            ) : (
              filteredUsers.map(user => (
                <tr key={user.user_id}>
                  <td>{user.username}</td>
                  <td>{user.email}</td>
                  <td>{user.full_name || '-'}</td>
                  <td>
                    <span className={`role-badge role-${user.role_name}`}>
                      {user.role_name ? user.role_name.charAt(0).toUpperCase() + user.role_name.slice(1) : '-'}
                    </span>
                  </td>
                  <td>
                    <span className={`status-badge status-${user.is_active ? 'active' : 'inactive'}`}>
                      {user.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td>{formatDate(user.last_login)}</td>
                  <td>
                    <div className="user-actions">
                      {canUpdateUsers && (
                        <button
                          className="action-button edit-button"
                          onClick={() => handleEditUser(user)}
                          title="Edit user"
                        >
                          Edit
                        </button>
                      )}
                      {canDeleteUsers && user.is_active && (
                        <button
                          className="action-button delete-button"
                          onClick={() => handleDeleteUser(user)}
                          title="Deactivate user"
                        >
                          Deactivate
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {showUserForm && (
        <UserForm
          user={editingUser}
          roles={roles}
          onClose={() => {
            setShowUserForm(false)
            setEditingUser(null)
          }}
          onSuccess={handleFormSuccess}
        />
      )}
    </div>
  )
}

export default UserManagement

