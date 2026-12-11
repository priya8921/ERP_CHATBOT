import React, { useState } from 'react'
import { useToast } from '../context/ToastContext'
import './CopyButton.css'

function CopyButton({ text, label = 'Copy', className = '' }) {
  const [copied, setCopied] = useState(false)
  const { showToast } = useToast()

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      showToast('Copied to clipboard!', 'success')
      setTimeout(() => setCopied(false), 2000)
    } catch (err) {
      showToast('Failed to copy to clipboard', 'error')
    }
  }

  return (
    <button
      className={`copy-button ${className} ${copied ? 'copied' : ''}`}
      onClick={handleCopy}
      title={copied ? 'Copied!' : label}
      aria-label={label}
    >
      {copied ? (
        <>
          <span className="copy-icon">✓</span>
          <span className="copy-text">Copied</span>
        </>
      ) : (
        <>
          <span className="copy-icon">📋</span>
          <span className="copy-text">{label}</span>
        </>
      )}
    </button>
  )
}

export default CopyButton

