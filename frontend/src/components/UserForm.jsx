import React, { useState, useEffect } from 'react'
import { userApi } from '../services/userApi'
import './UserForm.css'

function UserForm({ user, roles, onClose, onSuccess }) {
  const isEdit = !!user
  const [formData, setFormData] = useState({
    username: user?.username || '',
    email: user?.email || '',
    full_name: user?.full_name || '',
    password: '',
    role_id: user?.role_id || (roles.length > 0 ? roles[0].role_id : '')
  })
  const [errors, setErrors] = useState({})
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [submitError, setSubmitError] = useState('')

  useEffect(() => {
    if (user) {
      setFormData({
        username: user.username || '',
        email: user.email || '',
        full_name: user.full_name || '',
        password: '',
        role_id: user.role_id || (roles.length > 0 ? roles[0].role_id : '')
      })
    } else if (roles.length > 0 && !formData.role_id) {
      setFormData(prev => ({
        ...prev,
        role_id: roles[0].role_id
      }))
    }
  }, [user, roles])

  const validate = () => {
    const newErrors = {}

    if (!formData.username.trim()) {
      newErrors.username = 'Username is required'
    } else if (formData.username.length < 3) {
      newErrors.username = 'Username must be at least 3 characters'
    }

    if (!formData.email.trim()) {
      newErrors.email = 'Email is required'
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) {
      newErrors.email = 'Please enter a valid email address'
    }

    if (!isEdit && !formData.password) {
      newErrors.password = 'Password is required'
    } else if (formData.password && formData.password.length < 6) {
      newErrors.password = 'Password must be at least 6 characters'
    }

    if (!formData.role_id) {
      newErrors.role_id = 'Role is required'
    }

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const handleChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({
      ...prev,
      [name]: value
    }))
    // Clear error for this field
    if (errors[name]) {
      setErrors(prev => ({
        ...prev,
        [name]: ''
      }))
    }
    setSubmitError('')
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitError('')

    if (!validate()) {
      return
    }

    setIsSubmitting(true)

    try {
      const userData = {
        username: formData.username.trim(),
        email: formData.email.trim(),
        full_name: formData.full_name.trim() || null,
        role_id: formData.role_id
      }
      
      // Handle password: required for create, optional for edit
      if (isEdit) {
        // Only include password if provided
        if (formData.password) {
          userData.password = formData.password
        }
        await userApi.updateUser(user.user_id, userData)
      } else {
        // Password is required for new users
        if (!formData.password) {
          setErrors({ password: 'Password is required' })
          setIsSubmitting(false)
          return
        }
        userData.password = formData.password
        await userApi.createUser(userData)
      }

      onSuccess()
      onClose()
    } catch (error) {
      setSubmitError(error.message || 'Failed to save user')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="user-form-overlay" onClick={onClose}>
      <div className="user-form-modal" onClick={(e) => e.stopPropagation()}>
        <div className="user-form-header">
          <h3>{isEdit ? 'Edit User' : 'Create New User'}</h3>
          <button 
            className="user-form-close"
            onClick={onClose}
            aria-label="Close form"
          >
            ×
          </button>
        </div>

        <form onSubmit={handleSubmit} className="user-form">
          {submitError && (
            <div className="user-form-error-message">
              {submitError}
            </div>
          )}

          <div className="user-form-group">
            <label htmlFor="username">
              Username <span className="required">*</span>
            </label>
            <input
              id="username"
              name="username"
              type="text"
              value={formData.username}
              onChange={handleChange}
              disabled={isEdit || isSubmitting}
              className={errors.username ? 'error' : ''}
            />
            {errors.username && (
              <span className="user-form-field-error">{errors.username}</span>
            )}
          </div>

          <div className="user-form-group">
            <label htmlFor="email">
              Email <span className="required">*</span>
            </label>
            <input
              id="email"
              name="email"
              type="email"
              value={formData.email}
              onChange={handleChange}
              disabled={isSubmitting}
              className={errors.email ? 'error' : ''}
            />
            {errors.email && (
              <span className="user-form-field-error">{errors.email}</span>
            )}
          </div>

          <div className="user-form-group">
            <label htmlFor="full_name">Full Name</label>
            <input
              id="full_name"
              name="full_name"
              type="text"
              value={formData.full_name}
              onChange={handleChange}
              disabled={isSubmitting}
            />
          </div>

          <div className="user-form-group">
            <label htmlFor="password">
              Password {isEdit && <span className="optional">(leave blank to keep current)</span>}
              {!isEdit && <span className="required">*</span>}
            </label>
            <input
              id="password"
              name="password"
              type="password"
              value={formData.password}
              onChange={handleChange}
              disabled={isSubmitting}
              className={errors.password ? 'error' : ''}
            />
            {errors.password && (
              <span className="user-form-field-error">{errors.password}</span>
            )}
          </div>

          <div className="user-form-group">
            <label htmlFor="role_id">
              Role <span className="required">*</span>
            </label>
            <select
              id="role_id"
              name="role_id"
              value={formData.role_id}
              onChange={handleChange}
              disabled={isSubmitting}
              className={errors.role_id ? 'error' : ''}
            >
              <option value="">Select a role</option>
              {roles.map(role => (
                <option key={role.role_id} value={role.role_id}>
                  {role.role_name.charAt(0).toUpperCase() + role.role_name.slice(1)}
                </option>
              ))}
            </select>
            {errors.role_id && (
              <span className="user-form-field-error">{errors.role_id}</span>
            )}
          </div>

          <div className="user-form-actions">
            <button
              type="button"
              onClick={onClose}
              disabled={isSubmitting}
              className="user-form-cancel"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="user-form-submit"
            >
              {isSubmitting ? 'Saving...' : (isEdit ? 'Update User' : 'Create User')}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default UserForm

