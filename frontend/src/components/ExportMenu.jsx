import React, { useState } from 'react'
import { exportToCSV, exportToPDF, exportToText, extractTableFromMarkdown } from '../utils/exportUtils'
import { useToast } from '../context/ToastContext'
import './ExportMenu.css'

function ExportMenu({ content, filename = 'export' }) {
  const [isOpen, setIsOpen] = useState(false)
  const { showToast } = useToast()

  const handleExport = (format) => {
    try {
      // Try to extract table from markdown
      const tableData = extractTableFromMarkdown(content)
      
      if (tableData && tableData.rows.length > 0) {
        // Export as table
        if (format === 'csv') {
          exportToCSV(tableData.rows, `${filename}.csv`)
        } else if (format === 'pdf') {
          exportToPDF(tableData.rows, `${filename}.pdf`)
        } else {
          exportToText(content, `${filename}.txt`)
        }
      } else {
        // Export as plain text
        if (format === 'csv') {
          exportToCSV(content, `${filename}.csv`)
        } else if (format === 'pdf') {
          exportToPDF(content, `${filename}.pdf`)
        } else {
          exportToText(content, `${filename}.txt`)
        }
      }
      
      showToast(`Exported as ${format.toUpperCase()}`, 'success')
      setIsOpen(false)
    } catch (error) {
      showToast('Export failed', 'error')
      console.error('Export error:', error)
    }
  }

  return (
    <div className="export-menu">
      <button
        className="export-trigger"
        onClick={() => setIsOpen(!isOpen)}
        title="Export"
        aria-label="Export options"
      >
        <span className="export-icon">📥</span>
        <span className="export-text">Export</span>
        <span className="export-arrow">{isOpen ? '▲' : '▼'}</span>
      </button>
      
      {isOpen && (
        <div className="export-dropdown">
          <button
            className="export-option"
            onClick={() => handleExport('csv')}
          >
            <span className="option-icon">📊</span>
            <span>Export as CSV</span>
          </button>
          <button
            className="export-option"
            onClick={() => handleExport('pdf')}
          >
            <span className="option-icon">📄</span>
            <span>Export as PDF</span>
          </button>
          <button
            className="export-option"
            onClick={() => handleExport('txt')}
          >
            <span className="option-icon">📝</span>
            <span>Export as Text</span>
          </button>
        </div>
      )}
    </div>
  )
}

export default ExportMenu

