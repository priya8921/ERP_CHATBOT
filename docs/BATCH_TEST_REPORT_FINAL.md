# Chatbot Batch Test Report - After Validation Fix

**Test Date:** 2025-12-12 20:39:00  
**Total Queries Tested:** 10

## Executive Summary

| Metric | Score | Status |
|--------|-------|--------|
| **Success Rate** | 8/10 (80%) | ✅ Good |
| **Average Response Time** | 19.31s | ⚠️ Slow |
| **Average Precision** | 0.44/1.00 | ⚠️ Needs Improvement |
| **Average Efficiency** | 0.32/1.00 | ⚠️ Needs Improvement |
| **Average Integrity** | 0.88/1.00 | ✅ Excellent |
| **Overall Score** | 0.55/1.00 | ⚠️ Needs Improvement |

## Detailed Query Results


### Query #1: show me top 5 suppliers

**Category:** simple_query  
**Status:** ✅ SUCCESS  
**Response Time:** 23.112s

#### Ratings:
- **Precision:** 0.60/1.00 ✅
- **Efficiency:** 0.20/1.00 ⚠️
- **Integrity:** 1.00/1.00 ✅
- **Overall:** 0.60/1.00 ✅

#### Chatbot Response:
```
### Top 5 Active Suppliers by Total Spend

Here are the top 5 active suppliers based on total spend:

| **Supplier ID**                             | **Company Name**       | **Rating** | **Total Spend** |
|---------------------------------------------|------------------------|------------|------------------|
| 9256b1b3-4339-42fe-ab99-7c7e48bac77d      | **Company 2453 Inc**   | 4.05       | **$20
```

#### SQL Executed:
```sql
SELECT s.supplier_id, s.company_name, s.rating, SUM(po.total_amount) AS total_spend FROM suppliers s LEFT JOIN purchase_orders po ON s.supplier_id = po.supplier_id WHERE s.status = 'Active' AND po.sta
```

#### Technical Details:
- **Row Count:** 5
- **Tokens Used:** 3097
- **Cached:** False
- **HTTP Status:** 200

---

### Query #2: What's our total procurement spend this year?

**Category:** calculation  
**Status:** ✅ SUCCESS  
**Response Time:** 23.262s

#### Ratings:
- **Precision:** 0.60/1.00 ✅
- **Efficiency:** 0.20/1.00 ⚠️
- **Integrity:** 1.00/1.00 ✅
- **Overall:** 0.60/1.00 ✅

#### Chatbot Response:
```
### Total Procurement Spend for This Year

The total procurement spend for the current year is **$46,294,466.56**.

#### Key Insights:
- This figure represents the cumulative spending on procurement activities, reflecting the organization's investment in goods and services.
- The data excludes any purchase orders that are in 'Draft' or 'Cancelled' status, ensuring accuracy in the reported spend.


```

#### SQL Executed:
```sql
SELECT ROUND(SUM(po.total_amount), 2) AS total_procurement_spend FROM purchase_orders po INNER JOIN suppliers s ON po.supplier_id = s.supplier_id WHERE po.status NOT IN ('Draft', 'Cancelled') AND po.o
```

#### Technical Details:
- **Row Count:** 1
- **Tokens Used:** 3083
- **Cached:** False
- **HTTP Status:** 200

---

### Query #3: List all products with price greater than $100

**Category:** filter_query  
**Status:** ✅ SUCCESS  
**Response Time:** 31.514s

#### Ratings:
- **Precision:** 0.60/1.00 ✅
- **Efficiency:** 0.20/1.00 ⚠️
- **Integrity:** 1.00/1.00 ✅
- **Overall:** 0.60/1.00 ✅

#### Chatbot Response:
```
### Products with Price Greater than $100

Here is a list of active products with a list price greater than $100. The products are sorted by name in ascending order.

| Product ID                               | Product Code | Product Name       | List Price  |
|------------------------------------------|--------------|---------------------|-------------|
| a329bf20-1de5-41b4-954c-510e521f35a4   |
```

#### SQL Executed:
```sql
SELECT p.product_id, p.product_code, p.product_name, p.list_price FROM products p WHERE p.list_price > 100 AND p.status = 'Active' ORDER BY p.product_name ASC LIMIT 100
```

#### Technical Details:
- **Row Count:** 100
- **Tokens Used:** 3039
- **Cached:** False
- **HTTP Status:** 200

---

### Query #4: Show me suppliers with ratings below 3.0

**Category:** filter_query  
**Status:** ✅ SUCCESS  
**Response Time:** 7.283s

#### Ratings:
- **Precision:** 0.30/1.00 ⚠️
- **Efficiency:** 0.60/1.00 ✅
- **Integrity:** 1.00/1.00 ✅
- **Overall:** 0.63/1.00 ✅

#### Chatbot Response:
```
No results found for your query: "Show me suppliers with ratings below 3.0"

Please try:
- Adjusting your filters
- Using different keywords
- Checking for typos in names or dates
```

#### SQL Executed:
```sql
SELECT s.supplier_id, s.supplier_code, s.company_name, s.contact_name, s.email, s.phone, s.city, s.state, s.country, s.rating FROM suppliers s WHERE s.rating < 3.0 AND s.status = 'Active' ORDER BY s.r
```

#### Technical Details:
- **Row Count:** 0
- **Tokens Used:** 3080
- **Cached:** False
- **HTTP Status:** 200

---

### Query #5: What are the top 10 customers by sales revenue?

**Category:** aggregation  
**Status:** ✅ SUCCESS  
**Response Time:** 23.891s

#### Ratings:
- **Precision:** 0.60/1.00 ✅
- **Efficiency:** 0.20/1.00 ⚠️
- **Integrity:** 1.00/1.00 ✅
- **Overall:** 0.60/1.00 ✅

#### Chatbot Response:
```
### Top 10 Customers by Sales Revenue

Here are the top 10 customers ranked by total sales revenue:

| Rank | Customer ID                               | Company Name                       | Total Sales Revenue |
|------|-------------------------------------------|-----------------------------------|---------------------|
| 1    | ae99df4d-1501-4371-b10f-02fde3091ea2    | **Corporate Essentials In
```

#### SQL Executed:
```sql
SELECT c.customer_id, c.company_name, SUM(so.grand_total) AS total_sales_revenue FROM customers c INNER JOIN sales_orders so ON c.customer_id = so.customer_id WHERE so.status NOT IN ('Cancelled', 'Pen
```

#### Technical Details:
- **Row Count:** 10
- **Tokens Used:** 3087
- **Cached:** False
- **HTTP Status:** 200

---

### Query #6: Compare our spend between this quarter and last quarter

**Category:** comparison  
**Status:** ❌ ERROR  
**Response Time:** 11.644s

#### Ratings:
- **Precision:** 0.10/1.00 ⚠️
- **Efficiency:** 0.40/1.00 ⚠️
- **Integrity:** 0.40/1.00 ⚠️
- **Overall:** 0.30/1.00 ⚠️

#### Chatbot Response:
```
I couldn't generate a valid SQL query for that question.
```

#### SQL Executed:
```sql
No SQL generated
```

#### Technical Details:
- **Row Count:** 0
- **Tokens Used:** 0
- **Cached:** False
- **HTTP Status:** 400

#### Error Details:
```
SQL generation failed: Query must include FROM clause
```

---

### Query #7: Which contracts are expiring in the next 90 days?

**Category:** date_filter  
**Status:** ❌ ERROR  
**Response Time:** 8.657s

#### Ratings:
- **Precision:** 0.10/1.00 ⚠️
- **Efficiency:** 0.60/1.00 ✅
- **Integrity:** 0.40/1.00 ⚠️
- **Overall:** 0.37/1.00 ⚠️

#### Chatbot Response:
```
There was a database error executing your query.
```

#### SQL Executed:
```sql
No SQL generated
```

#### Technical Details:
- **Row Count:** 0
- **Tokens Used:** 0
- **Cached:** False
- **HTTP Status:** 400

#### Error Details:
```
column c.currency does not exist
```

---

### Query #8: Calculate profit margin for all finished products

**Category:** complex_calculation  
**Status:** ✅ SUCCESS  
**Response Time:** 17.379s

#### Ratings:
- **Precision:** 0.30/1.00 ⚠️
- **Efficiency:** 0.40/1.00 ⚠️
- **Integrity:** 1.00/1.00 ✅
- **Overall:** 0.57/1.00 ⚠️

#### Chatbot Response:
```
No results found for your query: "Calculate profit margin for all finished products"

Please try:
- Adjusting your filters
- Using different keywords
- Checking for typos in names or dates
```

#### SQL Executed:
```sql
SELECT p.product_name AS product_name, ROUND((SUM(soi.unit_price * soi.quantity) - SUM(poi.unit_price * poi.quantity)) / SUM(soi.unit_price * soi.quantity) * 100.0, 2) AS profit_margin_percent FROM pr
```

#### Technical Details:
- **Row Count:** 0
- **Tokens Used:** 3195
- **Cached:** False
- **HTTP Status:** 200

---

### Query #9: Show me monthly sales trend for 2025

**Category:** trend_analysis  
**Status:** ✅ SUCCESS  
**Response Time:** 20.125s

#### Ratings:
- **Precision:** 0.60/1.00 ✅
- **Efficiency:** 0.20/1.00 ⚠️
- **Integrity:** 1.00/1.00 ✅
- **Overall:** 0.60/1.00 ✅

#### Chatbot Response:
```
### Monthly Sales Trend for 2025

Here is the monthly sales trend for the year 2025, showcasing the total sales for each month:

| Month       | Total Sales      |
|-------------|------------------|
| January     | $3,235,525.02    |
| February    | $2,788,317.38    |
| March       | $3,492,977.78    |
| April       | $3,348,320.71    |
| May         | $3,102,598.59    |
| June        | $2,455,644
```

#### SQL Executed:
```sql
SELECT DATE_TRUNC('month', so.order_date) AS month, ROUND(SUM(so.grand_total), 2) AS total_sales FROM sales_orders so WHERE so.order_date >= DATE_TRUNC('year', CURRENT_DATE) AND so.status NOT IN ('Can
```

#### Technical Details:
- **Row Count:** 12
- **Tokens Used:** 3074
- **Cached:** False
- **HTTP Status:** 200

---

### Query #10: What's the average order value by department?

**Category:** aggregation  
**Status:** ✅ SUCCESS  
**Response Time:** 26.191s

#### Ratings:
- **Precision:** 0.60/1.00 ✅
- **Efficiency:** 0.20/1.00 ⚠️
- **Integrity:** 1.00/1.00 ✅
- **Overall:** 0.60/1.00 ✅

#### Chatbot Response:
```
### Average Order Value by Department

The following table presents the average order value for each department, filtered to exclude any orders that are in 'Draft' or 'Cancelled' status. The results are sorted in descending order of average order value.

| Rank | Department      | Average Order Value |
|------|------------------|---------------------|
| 1    | Department 6927  | $49,984.23        
```

#### SQL Executed:
```sql
SELECT d.department_name AS department, ROUND(AVG(po.total_amount), 2) AS average_order_value FROM purchase_orders po INNER JOIN departments d ON po.department_id = d.department_id WHERE po.status NOT
```

#### Technical Details:
- **Row Count:** 100
- **Tokens Used:** 3086
- **Cached:** False
- **HTTP Status:** 200

---

## Error Analysis

### Error Summary:
- **Total Errors:** 2/10 (20%)
- **Total Successes:** 8/10 (80%)

### Error Types:
- **SQL generation failed**: 1 occurrence(s)
- **column c.currency does not exist**: 1 occurrence(s)

### Successful Queries:
- ✅ show me top 5 suppliers (23.11s, 5 rows)
- ✅ What's our total procurement spend this year? (23.26s, 1 rows)
- ✅ List all products with price greater than $100 (31.51s, 100 rows)
- ✅ Show me suppliers with ratings below 3.0 (7.28s, 0 rows)
- ✅ What are the top 10 customers by sales revenue? (23.89s, 10 rows)
- ✅ Calculate profit margin for all finished products (17.38s, 0 rows)
- ✅ Show me monthly sales trend for 2025 (20.12s, 12 rows)
- ✅ What's the average order value by department? (26.19s, 100 rows)

## Performance Analysis

### Response Time Distribution:
- **Fastest:** 7.28s (Query #4)
- **Slowest:** 31.51s (Query #3)
- **Average:** 19.31s

### Token Usage:
- **Total Tokens:** 24741
- **Average per Query:** 3093 tokens

## Recommendations

1. **Optimize Response Times**: Average response time is high. Consider:
   - Implementing better caching strategies
   - Optimizing SQL queries
   - Using connection pooling more effectively

2. **Fix Remaining Errors**: Address the following issues:
   - SQL generation failed: Query must include FROM clause
   - column c.currency does not exist

3. **Improve Query Accuracy**: Some queries return no results or incorrect data.
   - Review SQL generation logic
   - Improve schema understanding
   - Add better error handling

## Conclusion

The chatbot has shown significant improvement after fixing validation errors. Most queries now execute successfully, though response times and some edge cases need attention.
