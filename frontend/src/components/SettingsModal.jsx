import React from 'react'
import { useAuth } from '../context/AuthContext'
import UserManagement from './UserManagement'
import './SettingsModal.css'

function SettingsModal({ isOpen, onClose }) {
  const { hasPermission } = useAuth()

  if (!isOpen) return null

  const canViewUsers = hasPermission('view_users')

  return (
    <div className="settings-modal-overlay" onClick={onClose}>
      <div className="settings-modal" onClick={(e) => e.stopPropagation()}>
        <div className="settings-modal-header">
          <h2>Settings</h2>
          <button 
            className="settings-modal-close"
            onClick={onClose}
            aria-label="Close settings"
          >
            ×
          </button>
        </div>
        
        <div className="settings-modal-content">
          {canViewUsers ? (
            <UserManagement />
          ) : (
            <div className="settings-access-denied">
              <div className="access-denied-icon">🔒</div>
              <h3>Access Denied</h3>
              <p>You don't have permission to access user management settings.</p>
              <p className="access-denied-note">
                Please contact an administrator if you need access.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

export default SettingsModal

