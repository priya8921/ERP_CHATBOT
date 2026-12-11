import React, { useState, useEffect } from 'react'
import SpendDetailsModal from './SpendDetailsModal'
import SalesDetailsModal from './SalesDetailsModal'
import SavingsDetailsModal from './SavingsDetailsModal'
import { useAuth } from '../context/AuthContext'
import { getApiUrl } from '../config/api'
import './DashboardCards.css'

function DashboardCards() {
  const { hasPermission, hasRole } = useAuth()
  const [metrics, setMetrics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [isSpendModalOpen, setIsSpendModalOpen] = useState(false)
  const [isSalesModalOpen, setIsSalesModalOpen] = useState(false)
  const [isSavingsModalOpen, setIsSavingsModalOpen] = useState(false)
  
  // Check if user has permission to view dashboard
  const canViewDashboard = hasPermission('view_dashboard')
  
  // Check user roles
  const isAdmin = hasRole('admin')
  const isSalesManager = hasRole('sales_manager')
  const isProcurementManager = hasRole('procurement_manager')
  
  // Determine which cards to show based on role
  const showSpendCard = isAdmin || isProcurementManager
  const showSavingsCard = isAdmin || isProcurementManager
  const showSalesCard = isAdmin || isSalesManager

  const fetchMetrics = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await fetch(getApiUrl('/api/dashboard/metrics'), { credentials: 'include' })
      
      if (!response.ok) {
        // Try to extract error message from response
        let errorMessage = `Failed to fetch metrics: ${response.statusText}`
        try {
          const errorData = await response.json()
          if (errorData.detail) {
            errorMessage = errorData.detail
          }
        } catch (e) {
          // If response is not JSON, use status text
        }
        throw new Error(errorMessage)
      }
      
      const data = await response.json()
      
      // Check if all metrics are 0 - this is legitimate if database has no data
      // The backend validation will prevent caching if there's data but metrics are 0
      // So if we get zeros here, it's likely legitimate (no data in database)
      if (data && 
          data.total_spend === 0 && 
          data.total_sales === 0 && 
          data.total_savings === 0) {
        const year = data.year || new Date().getFullYear()
        // Log info instead of warning - zeros are expected if database is empty
        console.info(
          `All dashboard metrics are zero for year ${year}. ` +
          `This likely indicates the database has no data for this year. ` +
          `If you expected data, please check that the database has been populated.`
        )
      }
      
      setMetrics(data)
    } catch (err) {
      setError(err.message)
      console.error('Error fetching dashboard metrics:', err)
      // Clear metrics on error to prevent showing stale/incorrect data
      setMetrics(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    // Only fetch if user has permission
    if (canViewDashboard) {
      // Fetch on mount
      fetchMetrics()
      
      // Auto-refresh every 5 minutes
      const interval = setInterval(fetchMetrics, 5 * 60 * 1000)
      
      return () => clearInterval(interval)
    }
  }, [canViewDashboard])

  const formatCurrency = (value) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(value || 0)
  }

  const handleSpendCardClick = () => {
    // Support both year and month (for backward compatibility)
    const year = metrics?.year || (metrics?.month ? parseInt(metrics.month.split('-')[0]) : new Date().getFullYear())
    if (year) {
      setIsSpendModalOpen(true)
    }
  }

  const handleSalesCardClick = () => {
    const year = metrics?.year || (metrics?.month ? parseInt(metrics.month.split('-')[0]) : new Date().getFullYear())
    if (year) {
      setIsSalesModalOpen(true)
    }
  }

  const handleSavingsCardClick = () => {
    const year = metrics?.year || (metrics?.month ? parseInt(metrics.month.split('-')[0]) : new Date().getFullYear())
    if (year) {
      setIsSavingsModalOpen(true)
    }
  }

  // Don't show dashboard if user doesn't have permission
  if (!canViewDashboard) {
    return null
  }

  if (loading && !metrics) {
    // Show loading skeletons only for cards the user can see
    const cardsToShow = []
    if (showSpendCard) cardsToShow.push('spend')
    if (showSavingsCard) cardsToShow.push('savings')
    if (showSalesCard) cardsToShow.push('sales')
    
    return (
      <div className="dashboard-cards">
        {cardsToShow.map((card) => (
          <div key={card} className="dashboard-card loading">
            <div className="card-skeleton"></div>
          </div>
        ))}
      </div>
    )
  }

  if (error) {
    return (
      <div className="dashboard-cards">
        <div className="dashboard-card error">
          <div className="error-message">
            <span className="error-icon">⚠️</span>
            <div className="error-content">
              <div className="error-title">Failed to load dashboard metrics</div>
              <div className="error-details">{error}</div>
              <button 
                className="retry-button" 
                onClick={fetchMetrics}
                disabled={loading}
              >
                {loading ? 'Retrying...' : 'Retry'}
              </button>
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="dashboard-cards">
      {/* Total Spend Card - Only for Admin and Procurement Manager */}
      {showSpendCard && (
        <div 
          className="dashboard-card spend-card clickable" 
          onClick={handleSpendCardClick}
        >
          <div className="card-icon">💰</div>
          <div className="card-content">
            <div className="card-label">Total Spend</div>
            <div className="card-value">{formatCurrency(metrics?.total_spend || 0)}</div>
            <div className="card-month">Year {metrics?.year || (metrics?.month ? metrics.month.split('-')[0] : new Date().getFullYear())}</div>
          </div>
        </div>
      )}

      {/* Total Savings Card - Only for Admin and Procurement Manager */}
      {showSavingsCard && (
        <div 
          className="dashboard-card savings-card clickable" 
          onClick={handleSavingsCardClick}
        >
          <div className="card-icon">💵</div>
          <div className="card-content">
            <div className="card-label">Total Savings</div>
            <div className={`card-value ${(metrics?.total_savings || 0) >= 0 ? 'positive' : 'negative'}`}>
              {formatCurrency(metrics?.total_savings || 0)}
            </div>
            <div className="card-month">Year {metrics?.year || (metrics?.month ? metrics.month.split('-')[0] : new Date().getFullYear())}</div>
          </div>
        </div>
      )}

      {/* Total Sales Card - Only for Admin and Sales Manager */}
      {showSalesCard && (
        <div 
          className="dashboard-card sales-card clickable" 
          onClick={handleSalesCardClick}
        >
          <div className="card-icon">📈</div>
          <div className="card-content">
            <div className="card-label">Total Sales</div>
            <div className="card-value">{formatCurrency(metrics?.total_sales || 0)}</div>
            <div className="card-month">Year {metrics?.year || (metrics?.month ? metrics.month.split('-')[0] : new Date().getFullYear())}</div>
          </div>
        </div>
      )}

      {/* Modals - conditionally render based on role */}
      {showSpendCard && (
        <SpendDetailsModal
          isOpen={isSpendModalOpen}
          onClose={() => setIsSpendModalOpen(false)}
          year={metrics?.year || (metrics?.month ? parseInt(metrics.month.split('-')[0]) : new Date().getFullYear())}
        />
      )}
      {showSalesCard && (
        <SalesDetailsModal
          isOpen={isSalesModalOpen}
          onClose={() => setIsSalesModalOpen(false)}
          year={metrics?.year || (metrics?.month ? parseInt(metrics.month.split('-')[0]) : new Date().getFullYear())}
        />
      )}
      {showSavingsCard && (
        <SavingsDetailsModal
          isOpen={isSavingsModalOpen}
          onClose={() => setIsSavingsModalOpen(false)}
          year={metrics?.year || (metrics?.month ? parseInt(metrics.month.split('-')[0]) : new Date().getFullYear())}
        />
      )}
    </div>
  )
}

export default DashboardCards

