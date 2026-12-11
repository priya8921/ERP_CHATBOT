import React, { useState } from 'react'
import './ChainOfThought.css'

function ChainOfThought({ steps, isExpanded: initialExpanded = false }) {
  const [isExpanded, setIsExpanded] = useState(initialExpanded)

  if (!steps || steps.length === 0) {
    return null
  }

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed':
        return '✅'
      case 'processing':
        return '⏳'
      case 'error':
        return '❌'
      case 'pending':
        return '⏸️'
      default:
        return '⚪'
    }
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed':
        return '#4caf50'
      case 'processing':
        return '#ff9800'
      case 'error':
        return '#f44336'
      case 'pending':
        return '#9e9e9e'
      default:
        return '#9e9e9e'
    }
  }

  return (
    <div className="chain-of-thought">
      <div 
        className="cot-header"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="cot-header-left">
          <span className="cot-icon">🧠</span>
          <span className="cot-title">Chain of Thought</span>
          <span className="cot-badge">{steps.length} steps</span>
        </div>
        <span className="cot-toggle">{isExpanded ? '▼' : '▶'}</span>
      </div>

      {isExpanded && (
        <div className="cot-steps">
          {steps.map((step, index) => (
            <div key={step.step_number || index} className="cot-step">
              <div className="cot-step-header">
                <div className="cot-step-number">
                  {step.step_number || index + 1}
                </div>
                <div className="cot-step-content">
                  <div className="cot-step-name-row">
                    <span className="cot-step-name">{step.step_name}</span>
                    <span 
                      className="cot-step-status"
                      style={{ color: getStatusColor(step.status) }}
                    >
                      {getStatusIcon(step.status)} {step.status}
                    </span>
                  </div>
                  <div className="cot-step-description">
                    {step.description}
                  </div>
                  {step.result && (
                    <div className="cot-step-result">
                      <strong>Result:</strong> {step.result}
                    </div>
                  )}
                  {step.error && (
                    <div className="cot-step-error">
                      <strong>Error:</strong> {step.error}
                    </div>
                  )}
                  {step.duration_ms && (
                    <div className="cot-step-duration">
                      ⏱️ {step.duration_ms.toFixed(0)}ms
                    </div>
                  )}
                </div>
              </div>
              {index < steps.length - 1 && (
                <div className="cot-step-connector">
                  <div className="cot-connector-line"></div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default ChainOfThought
