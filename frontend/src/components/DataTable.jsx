import React, { useState, useMemo } from 'react'
import './DataTable.css'

function DataTable({ markdownTable }) {
  const [sortConfig, setSortConfig] = useState({ key: null, direction: 'asc' })
  const [currentPage, setCurrentPage] = useState(1)
  const [itemsPerPage] = useState(10)

  // Parse markdown table
  const { headers, rows } = useMemo(() => {
    if (!markdownTable) return { headers: [], rows: [] }

    const lines = markdownTable.trim().split('\n').map(line => line.trim()).filter(line => line)
    if (lines.length < 2) return { headers: [], rows: [] }

    // Try to find header line (first line with pipes or tabs)
    let headerLine = lines.find(line => line.includes('|') && !line.match(/^[\|\s\-:]+$/))
    let useTabs = false
    
    // If no pipe-based table, try tab-separated
    if (!headerLine) {
      headerLine = lines.find(line => line.includes('\t'))
      useTabs = true
    }
    
    if (!headerLine) return { headers: [], rows: [] }
    
    // Extract headers
    let headers = []
    if (useTabs) {
      headers = headerLine.split('\t').map(h => h.trim()).filter(h => h)
    } else {
      headers = headerLine.split('|').map(h => h.trim()).filter(h => h && !h.match(/^[-:]+$/))
    }
    
    if (headers.length === 0) return { headers: [], rows: [] }

    // Find separator line index (line with dashes/colons) - only for pipe tables
    let separatorIndex = -1
    if (!useTabs) {
      separatorIndex = lines.findIndex(line => line.match(/^[\|\s\-:]+$/))
    }
    
    // Get data rows (after separator, or after header if no separator found)
    const startIndex = separatorIndex >= 0 ? separatorIndex + 1 : 1
    const dataLines = lines.slice(startIndex).filter(line => {
      if (useTabs) {
        return line.includes('\t')
      }
      return line.includes('|') && !line.match(/^[\|\s\-:]+$/)
    })
    
    const rows = dataLines.map(line => {
      let cells = []
      if (useTabs) {
        cells = line.split('\t').map(c => c.trim())
      } else {
        cells = line.split('|').map(c => c.trim()).filter(c => c)
      }
      
      const row = {}
      headers.forEach((header, index) => {
        row[header] = cells[index] || ''
      })
      return row
    })

    return { headers, rows }
  }, [markdownTable])

  // Sorting
  const sortedRows = useMemo(() => {
    if (!sortConfig.key) return rows

    return [...rows].sort((a, b) => {
      const aVal = a[sortConfig.key] || ''
      const bVal = b[sortConfig.key] || ''

      // Try to parse as number
      const aNum = parseFloat(aVal.replace(/[^0-9.-]/g, ''))
      const bNum = parseFloat(bVal.replace(/[^0-9.-]/g, ''))

      if (!isNaN(aNum) && !isNaN(bNum)) {
        return sortConfig.direction === 'asc' ? aNum - bNum : bNum - aNum
      }

      // String comparison
      return sortConfig.direction === 'asc'
        ? aVal.localeCompare(bVal)
        : bVal.localeCompare(aVal)
    })
  }, [rows, sortConfig])

  // Pagination
  const totalPages = Math.ceil(sortedRows.length / itemsPerPage)
  const paginatedRows = sortedRows.slice(
    (currentPage - 1) * itemsPerPage,
    currentPage * itemsPerPage
  )

  const handleSort = (key) => {
    setSortConfig(prev => ({
      key,
      direction: prev.key === key && prev.direction === 'asc' ? 'desc' : 'asc'
    }))
    setCurrentPage(1)
  }

  const formatValue = (value, header) => {
    if (!value || value === '') return value
    
    // Check if column is a date/timestamp column
    const isDateColumn = header && (
      header.toLowerCase().includes('created_at') ||
      header.toLowerCase().includes('updated_at') ||
      header.toLowerCase().includes('date') ||
      header.toLowerCase().includes('timestamp') ||
      header.toLowerCase().includes('time')
    )
    
    // Try to parse as date if it's a date column or looks like a date
    if (isDateColumn || (typeof value === 'string' && /^\d{4}-\d{2}-\d{2}/.test(value))) {
      try {
        const date = new Date(value)
        if (!isNaN(date.getTime())) {
          // Format as date (YYYY-MM-DD) or date with time if it has time component
          if (value.includes('T') || value.includes(' ')) {
            return date.toLocaleString('en-US', {
              year: 'numeric',
              month: '2-digit',
              day: '2-digit',
              hour: '2-digit',
              minute: '2-digit'
            })
          } else {
            return date.toLocaleDateString('en-US', {
              year: 'numeric',
              month: '2-digit',
              day: '2-digit'
            })
          }
        }
      } catch (e) {
        // If date parsing fails, fall through to other formatting
      }
    }
    
    // Format currency
    if (typeof value === 'string' && value.startsWith('$')) {
      return value
    }
    
    // Format numbers (but not if it's a date column)
    if (!isDateColumn) {
      const num = parseFloat(value)
      if (!isNaN(num) && typeof value === 'string' && value.includes('.')) {
        // Only format as currency if it looks like a currency value (has 2 decimal places)
        // Check if it's a reasonable currency amount (not a timestamp)
        if (num < 1000000 && value.match(/^\d+\.\d{2}$/)) {
          return num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
        }
      }
    }
    
    return value
  }

  if (rows.length === 0 || headers.length === 0) {
    return null
  }

  return (
    <div className="data-table-container">
      <div className="table-wrapper">
        <table className="data-table">
          <thead className="table-header">
            <tr>
              {headers.map((header, index) => (
                <th
                  key={index}
                  className="table-header-cell sortable"
                  onClick={() => handleSort(header)}
                >
                  <div className="header-content">
                    <span>{header}</span>
                    {sortConfig.key === header && (
                      <span className="sort-indicator">
                        {sortConfig.direction === 'asc' ? '↑' : '↓'}
                      </span>
                    )}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="table-body">
            {paginatedRows.map((row, rowIndex) => (
              <tr key={rowIndex} className="table-row">
                {headers.map((header, colIndex) => (
                  <td key={colIndex} className="table-cell">
                    {formatValue(row[header], header)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      
      {totalPages > 1 && (
        <div className="table-pagination">
          <button
            className="pagination-button"
            onClick={() => setCurrentPage(prev => Math.max(1, prev - 1))}
            disabled={currentPage === 1}
          >
            Previous
          </button>
          <span className="pagination-info">
            Page {currentPage} of {totalPages} ({sortedRows.length} total)
          </span>
          <button
            className="pagination-button"
            onClick={() => setCurrentPage(prev => Math.min(totalPages, prev + 1))}
            disabled={currentPage === totalPages}
          >
            Next
          </button>
        </div>
      )}
    </div>
  )
}

export default DataTable

