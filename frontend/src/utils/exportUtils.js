import jsPDF from 'jspdf'
import autoTable from 'jspdf-autotable'

export const exportToCSV = (data, filename = 'export.csv') => {
  if (!data || data.length === 0) {
    return
  }

  // Handle table data (array of objects)
  if (Array.isArray(data) && typeof data[0] === 'object') {
    const headers = Object.keys(data[0])
    const csvContent = [
      headers.join(','),
      ...data.map(row => 
        headers.map(header => {
          const value = row[header]
          // Escape commas and quotes
          if (typeof value === 'string' && (value.includes(',') || value.includes('"'))) {
            return `"${value.replace(/"/g, '""')}"`
          }
          return value ?? ''
        }).join(',')
      )
    ].join('\n')

    downloadFile(csvContent, filename, 'text/csv')
    return
  }

  // Handle plain text
  downloadFile(data, filename, 'text/csv')
}

export const exportToPDF = (content, filename = 'export.pdf') => {
  const doc = new jsPDF()
  
  // Handle table data
  if (Array.isArray(content) && typeof content[0] === 'object') {
    const headers = Object.keys(content[0])
    const rows = content.map(row => headers.map(header => row[header] ?? ''))
    
    autoTable(doc, {
      head: [headers],
      body: rows,
      theme: 'dark',
      styles: {
        fillColor: [30, 30, 30],
        textColor: [224, 224, 224],
        fontStyle: 'normal',
      },
      headStyles: {
        fillColor: [102, 126, 234],
        textColor: [255, 255, 255],
        fontStyle: 'bold',
      },
    })
  } else {
    // Plain text content
    doc.setFontSize(12)
    doc.text(content, 10, 10, { maxWidth: 190 })
  }
  
  doc.save(filename)
}

export const exportToText = (content, filename = 'export.txt') => {
  downloadFile(content, filename, 'text/plain')
}

export const exportConversation = (messages, format = 'txt') => {
  const conversation = messages
    .map(msg => {
      const role = msg.role === 'user' ? 'You' : 'Analytra'
      const timestamp = msg.timestamp.toLocaleString()
      return `[${timestamp}] ${role}:\n${msg.content}\n`
    })
    .join('\n---\n\n')

  const filename = `conversation_${new Date().toISOString().split('T')[0]}.${format}`

  if (format === 'pdf') {
    exportToPDF(conversation, filename)
  } else if (format === 'csv') {
    exportToCSV(conversation, filename)
  } else {
    exportToText(conversation, filename)
  }
}

const downloadFile = (content, filename, mimeType) => {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

export const extractTableFromMarkdown = (markdown) => {
  const tableRegex = /\|(.+)\|\n\|[-\s:]+\|\n((?:\|.+\|\n?)+)/g
  const matches = [...markdown.matchAll(tableRegex)]
  
  if (matches.length === 0) return null
  
  const table = matches[0]
  const headerRow = table[1]
  const dataRows = table[2].trim().split('\n')
  
  const headers = headerRow.split('|').map(h => h.trim()).filter(h => h)
  const rows = dataRows.map(row => {
    const cells = row.split('|').map(c => c.trim()).filter(c => c)
    const obj = {}
    headers.forEach((header, index) => {
      obj[header] = cells[index] || ''
    })
    return obj
  })
  
  return { headers, rows }
}

