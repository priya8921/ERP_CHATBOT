import React, { useState, useEffect } from 'react'
import { getApiUrl } from '../config/api'
import './SalesDetailsModal.css'

function SalesDetailsModal({ isOpen, onClose, year }) {
  const [details, setDetails] = useState(null)
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('products')
  const [error, setError] = useState(null)

  useEffect(() => {
    if (isOpen && year) {
      fetchDetails()
    } else if (isOpen && !year) {
      const currentYear = new Date().getFullYear()
      fetchDetails(currentYear)
    }
  }, [isOpen, year])
  
  useEffect(() => {
    if (!isOpen) {
      setDetails(null)
      setError(null)
    }
  }, [isOpen])

  const fetchDetails = async (yearToUse = null) => {
    try {
      setLoading(true)
      setError(null)
      const yearParam = yearToUse || year || new Date().getFullYear()
      const response = await fetch(getApiUrl(`/api/dashboard/sales-details?year=${yearParam}`), { credentials: 'include' })
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || `Failed to fetch details: ${response.statusText}`)
      }
      const data = await response.json()
      setDetails(data)
    } catch (err) {
      setError(err.message)
      console.error('Error fetching sales details:', err)
    } finally {
      setLoading(false)
    }
  }

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(value || 0)
  }

  if (!isOpen) return null

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>📈 Total Sales Breakdown</h2>
          <button className="modal-close" onClick={onClose}>×</button>
        </div>

        {loading && (
          <div className="modal-loading">
            <div className="loading-spinner"></div>
            <p>Loading details...</p>
          </div>
        )}

        {error && (
          <div className="modal-error">
            <span>⚠️</span>
            <span>{error}</span>
          </div>
        )}

        {details && !loading && (
          <>
            <div className="modal-summary">
              <div className="summary-item">
                <span className="summary-label">Year:</span>
                <span className="summary-value">{details.year || details.month?.split('-')[0]}</span>
              </div>
              <div className="summary-item">
                <span className="summary-label">Total Sales:</span>
                <span className="summary-value highlight">{formatCurrency(details.total_sales || 0)}</span>
              </div>
            </div>

            {details.calculation_description && (
              <div className="calculation-info">
                <h3>Calculation Method</h3>
                <div className="formula">
                  <strong>Formula:</strong> {details.calculation_description.formula}
                </div>
                <div className="description">
                  <strong>Description:</strong> {details.calculation_description.description}
                </div>
                <div className="period">
                  <strong>Period:</strong> {details.calculation_description.period}
                </div>
              </div>
            )}

            <div className="modal-tabs">
              <button 
                className={`tab-button ${activeTab === 'products' ? 'active' : ''}`}
                onClick={() => setActiveTab('products')}
              >
                Top Products
              </button>
              <button 
                className={`tab-button ${activeTab === 'customers' ? 'active' : ''}`}
                onClick={() => setActiveTab('customers')}
              >
                Top Customers
              </button>
              <button 
                className={`tab-button ${activeTab === 'countries' ? 'active' : ''}`}
                onClick={() => setActiveTab('countries')}
              >
                By Country
              </button>
              <button 
                className={`tab-button ${activeTab === 'sales_rep' ? 'active' : ''}`}
                onClick={() => setActiveTab('sales_rep')}
              >
                By Sales Rep
              </button>
              <button 
                className={`tab-button ${activeTab === 'categories' ? 'active' : ''}`}
                onClick={() => setActiveTab('categories')}
              >
                By Category
              </button>
              <button 
                className={`tab-button ${activeTab === 'trend' ? 'active' : ''}`}
                onClick={() => setActiveTab('trend')}
              >
                Monthly Trend
              </button>
            </div>

            <div className="modal-body">
              {activeTab === 'products' && (
                <DetailsTable
                  title="Top Products by Sales"
                  data={details.top_products}
                  columns={[
                    { key: 'product_name', label: 'Product Name' },
                    { key: 'total_sales', label: 'Total Sales', format: formatCurrency },
                    { key: 'percentage', label: '% of Total', format: (v) => `${v.toFixed(1)}%` }
                  ]}
                />
              )}

              {activeTab === 'customers' && (
                <DetailsTable
                  title="Top Customers by Sales"
                  data={details.top_customers}
                  columns={[
                    { key: 'customer_name', label: 'Customer' },
                    { key: 'country', label: 'Country' },
                    { key: 'total_sales', label: 'Total Sales', format: formatCurrency },
                    { key: 'percentage', label: '% of Total', format: (v) => `${v.toFixed(1)}%` }
                  ]}
                />
              )}

              {activeTab === 'countries' && (
                <DetailsTable
                  title="Sales by Country"
                  data={details.by_country}
                  columns={[
                    { key: 'country', label: 'Country' },
                    { key: 'total_sales', label: 'Total Sales', format: formatCurrency },
                    { key: 'percentage', label: '% of Total', format: (v) => `${v.toFixed(1)}%` }
                  ]}
                />
              )}

              {activeTab === 'sales_rep' && (
                <DetailsTable
                  title="Sales by Sales Rep"
                  data={details.by_sales_rep}
                  columns={[
                    { key: 'sales_rep_name', label: 'Sales Rep' },
                    { key: 'total_sales', label: 'Total Sales', format: formatCurrency },
                    { key: 'percentage', label: '% of Total', format: (v) => `${v.toFixed(1)}%` }
                  ]}
                />
              )}

              {activeTab === 'categories' && (
                <DetailsTable
                  title="Sales by Category"
                  data={details.by_category}
                  columns={[
                    { key: 'category_name', label: 'Category' },
                    { key: 'total_sales', label: 'Total Sales', format: formatCurrency },
                    { key: 'percentage', label: '% of Total', format: (v) => `${v.toFixed(1)}%` }
                  ]}
                />
              )}

              {activeTab === 'trend' && (
                <DetailsTable
                  title="Monthly Sales Trend (All 12 Months)"
                  data={details.monthly_trend}
                  columns={[
                    { key: 'month', label: 'Month' },
                    { key: 'total_sales', label: 'Total Sales', format: formatCurrency }
                  ]}
                />
              )}
            </div>
          </>
        )}
      </div>
    </div>
  )
}

function DetailsTable({ title, data, columns }) {
  if (!data || data.length === 0) {
    return (
      <div className="details-table-empty">
        <p>No data available</p>
      </div>
    )
  }

  return (
    <div className="details-table-container">
      <h3 className="details-table-title">{title}</h3>
      <div className="details-table-wrapper">
        <table className="details-table">
          <thead>
            <tr>
              {columns.map((col, idx) => (
                <th key={idx}>{col.label}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.map((row, rowIdx) => (
              <tr key={rowIdx}>
                {columns.map((col, colIdx) => (
                  <td key={colIdx}>
                    {col.format 
                      ? col.format(row[col.key])
                      : row[col.key] || 'N/A'
                    }
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default SalesDetailsModal

