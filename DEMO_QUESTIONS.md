# 10 Essential Demo Questions for the Chatbot

These questions are designed to showcase the chatbot's capabilities and role-based access control. Test them with different user roles to demonstrate the system's security features.

## Questions for Procurement Manager Role

### 1. **Basic Spend Analysis**
**Question:** "What is the total procurement spend for 2025?"

**Why it's important:**
- Tests basic aggregation and date filtering
- Core procurement metric
- Should work for procurement_manager and admin

**Expected behavior:**
- Returns total spend from purchase_orders table
- Filters by year 2025
- Excludes draft/cancelled orders

---

### 2. **Top Suppliers Analysis**
**Question:** "Show me the top 10 suppliers by total spend"

**Why it's important:**
- Tests JOIN operations (suppliers + purchase_orders)
- Tests aggregation and ranking
- Business-critical supplier performance metric

**Expected behavior:**
- Joins suppliers with purchase_orders
- Groups by supplier
- Sums total_amount
- Orders by spend DESC
- Limits to top 10

---

### 3. **Department Budget Utilization**
**Question:** "Which departments have exceeded their budget allocation?"

**Why it's important:**
- Tests complex calculations (budget utilization percentage)
- Tests comparison logic
- Shows advanced analytics capability

**Expected behavior:**
- Joins departments with purchase_orders
- Calculates: (SUM(total_amount) / budget_allocated) * 100
- Filters where utilization > 100%
- Shows department name and utilization percentage

---

### 4. **Supplier Rating Analysis**
**Question:** "List all suppliers with a rating below 3.0"

**Why it's important:**
- Tests simple filtering
- Quality control metric
- Should work for procurement_manager

**Expected behavior:**
- Queries suppliers table
- Filters by rating < 3.0
- Returns supplier details

---

### 5. **Purchase Order Status**
**Question:** "How many purchase orders are pending approval?"

**Why it's important:**
- Tests status filtering
- Operational metric
- Tests COUNT aggregation

**Expected behavior:**
- Queries purchase_orders table
- Filters by status = 'Pending' or similar
- Returns count

---

## Questions for Sales Manager Role

### 6. **Sales Revenue Analysis**
**Question:** "What is our total sales revenue for 2025?"

**Why it's important:**
- Tests sales data access
- Core sales metric
- Should work for sales_manager and admin
- Should FAIL for procurement_manager (access denied)

**Expected behavior:**
- Returns total from sales_invoices or sales_orders
- Filters by year 2025
- Only accessible to sales_manager and admin

---

### 7. **Top Customers**
**Question:** "Show me the top 5 customers by sales volume"

**Why it's important:**
- Tests sales data JOINs (customers + sales_orders)
- Customer relationship management metric
- Should work for sales_manager and admin

**Expected behavior:**
- Joins customers with sales_invoices or sales_orders
- Groups by customer
- Sums total_amount
- Orders by volume DESC
- Limits to top 5

---

### 8. **Sales Order Status**
**Question:** "How many sales orders were delivered this month?"

**Why it's important:**
- Tests date filtering (current month)
- Tests status filtering
- Operational sales metric

**Expected behavior:**
- Queries sales_orders table
- Filters by status = 'Delivered'
- Filters by current month
- Returns count

---

## Questions for Both Roles (Shared Data)

### 9. **Product Information**
**Question:** "List all finished products and their list prices"

**Why it's important:**
- Tests shared table access (products)
- Both roles should access products table
- Tests product_type filtering

**Expected behavior:**
- Queries products table
- Filters by product_type = 'Finished Product'
- Returns product name and list_price
- Should work for both sales_manager and procurement_manager

---

## Questions for Admin (Access Control Testing)

### 10. **Cross-Domain Analysis (Admin Only)**
**Question:** "Compare total sales revenue with total procurement spend for 2025"

**Why it's important:**
- Tests admin's full access
- Tests complex query with both sales and procurement tables
- Should FAIL for both sales_manager and procurement_manager
- Demonstrates role-based data isolation

**Expected behavior:**
- Queries both sales_invoices and purchase_orders
- Calculates both totals
- Returns comparison
- Only works for admin
- Should show "Access denied" for sales_manager (tries to access procurement)
- Should show "Access denied" for procurement_manager (tries to access sales)

---

## Testing Checklist

### For Procurement Manager:
- ✅ Questions 1-5 should work
- ✅ Question 9 should work (shared products table)
- ❌ Question 6 should show "Access denied" (sales data)
- ❌ Question 7 should show "Access denied" (sales data)
- ❌ Question 8 should show "Access denied" (sales data)
- ❌ Question 10 should show "Access denied" (cross-domain)

### For Sales Manager:
- ✅ Questions 6-9 should work
- ❌ Question 1 should show "Access denied" (procurement data)
- ❌ Question 2 should show "Access denied" (procurement data)
- ❌ Question 3 should show "Access denied" (procurement data)
- ❌ Question 4 should show "Access denied" (procurement data)
- ❌ Question 5 should show "Access denied" (procurement data)
- ❌ Question 10 should show "Access denied" (cross-domain)

### For Admin:
- ✅ All questions 1-10 should work
- ✅ Should see all dashboard cards
- ✅ Should have full access to all data

---

## Demo Flow Recommendation

1. **Start as Admin** - Show full access with questions 1, 6, and 10
2. **Switch to Procurement Manager** - Show questions 1-5 work, but 6-8 and 10 fail with proper error messages
3. **Switch to Sales Manager** - Show questions 6-9 work, but 1-5 and 10 fail with proper error messages
4. **Highlight Dashboard** - Show that cards are filtered by role
5. **Show Error Messages** - Demonstrate clear "Access denied" messages instead of generic errors

---

## Additional Bonus Questions (If Time Permits)

- "What is the average order value for purchase orders?"
- "Which products have the highest profit margin?"
- "Show me all contracts expiring in the next 90 days"
- "What percentage of invoices are overdue?"
- "List all customers in the USA"
- "Which sales representative has the highest sales volume?"

