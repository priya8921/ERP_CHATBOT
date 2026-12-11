import React, { useState, useEffect } from 'react'
import './LoadingMessage.css'

function LoadingMessage({ stage = 'thinking' }) {
  const [currentStage, setCurrentStage] = useState(stage)
  
  const stages = {
    thinking: { text: 'Analyzing your query...', icon: '🧠' },
    fetching: { text: 'Fetching data...', icon: '📊' },
    formatting: { text: 'Formatting results...', icon: '✨' }
  }

  useEffect(() => {
    setCurrentStage(stage)
  }, [stage])

  const stageInfo = stages[currentStage] || stages.thinking

  return (
    <div className="loading-message">
      <div className="loading-content">
        <div className="loading-dots">
          <span className="dot"></span>
          <span className="dot"></span>
          <span className="dot"></span>
        </div>
        <div className="loading-text">
          <span className="loading-icon">{stageInfo.icon}</span>
          <span>{stageInfo.text}</span>
        </div>
      </div>
      <div className="loading-progress">
        <div className="progress-bar">
          <div className="progress-fill"></div>
        </div>
      </div>
    </div>
  )
}

export default LoadingMessage

