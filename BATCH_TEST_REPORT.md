# Chatbot Batch Test Report

**Test Date:** 2025-12-12  
**Total Queries Tested:** 10

## Executive Summary

| Metric | Score |
|--------|-------|
| **Success Rate** | 0/10 (0%) |
| **Average Response Time** | 6.03s |
| **Average Precision** | 0.22/1.00 |
| **Average Efficiency** | 0.70/1.00 |
| **Average Integrity** | 0.40/1.00 |
| **Overall Score** | 0.44/1.00 |

## Detailed Query Results


### Query #1: show me top 5 suppliers

**Category:** simple_query  
**Status:** ERROR  
**Response Time:** 16.809s

#### Ratings:
- **Precision:** 0.30/1.00
- **Efficiency:** 0.40/1.00
- **Integrity:** 0.40/1.00
- **Overall:** 0.37/1.00

#### Chatbot Response:
```
I encountered an error processing your query: SQL query failed validation checks
```

#### Error Details:
SQL query failed validation checks

#### Technical Details:
- SQL Executed: 0 characters
- Row Count: 0
- Tokens Used: 0
- Cached: False
- HTTP Status: 400

---


### Query #2: What's our total procurement spend this year?

**Category:** calculation  
**Status:** ERROR  
**Response Time:** 9.545s

#### Ratings:
- **Precision:** 0.30/1.00
- **Efficiency:** 0.60/1.00
- **Integrity:** 0.40/1.00
- **Overall:** 0.43/1.00

#### Chatbot Response:
```
I encountered an error processing your query: SQL query failed validation checks
```

#### Error Details:
SQL query failed validation checks

#### Technical Details:
- SQL Executed: 0 characters
- Row Count: 0
- Tokens Used: 0
- Cached: False
- HTTP Status: 400

---


### Query #3: List all products with price greater than $100

**Category:** filter_query  
**Status:** ERROR  
**Response Time:** 4.142s

#### Ratings:
- **Precision:** 0.10/1.00
- **Efficiency:** 0.80/1.00
- **Integrity:** 0.40/1.00
- **Overall:** 0.43/1.00

#### Chatbot Response:
```
I encountered an error processing your query: name 'exec_sub_actions' is not defined
```

#### Error Details:
name 'exec_sub_actions' is not defined

#### Technical Details:
- SQL Executed: 0 characters
- Row Count: 0
- Tokens Used: 0
- Cached: False
- HTTP Status: 400

---


### Query #4: Show me suppliers with ratings below 3.0

**Category:** filter_query  
**Status:** ERROR  
**Response Time:** 2.868s

#### Ratings:
- **Precision:** 0.10/1.00
- **Efficiency:** 0.80/1.00
- **Integrity:** 0.40/1.00
- **Overall:** 0.43/1.00

#### Chatbot Response:
```
I encountered an error processing your query: name 'exec_sub_actions' is not defined
```

#### Error Details:
name 'exec_sub_actions' is not defined

#### Technical Details:
- SQL Executed: 0 characters
- Row Count: 0
- Tokens Used: 0
- Cached: False
- HTTP Status: 400

---


### Query #5: What are the top 10 customers by sales revenue?

**Category:** aggregation  
**Status:** ERROR  
**Response Time:** 3.062s

#### Ratings:
- **Precision:** 0.10/1.00
- **Efficiency:** 0.80/1.00
- **Integrity:** 0.40/1.00
- **Overall:** 0.43/1.00

#### Chatbot Response:
```
I encountered an error processing your query: name 'exec_sub_actions' is not defined
```

#### Error Details:
name 'exec_sub_actions' is not defined

#### Technical Details:
- SQL Executed: 0 characters
- Row Count: 0
- Tokens Used: 0
- Cached: False
- HTTP Status: 400

---


### Query #6: Compare our spend between this quarter and last quarter

**Category:** comparison  
**Status:** ERROR  
**Response Time:** 6.029s

#### Ratings:
- **Precision:** 0.30/1.00
- **Efficiency:** 0.60/1.00
- **Integrity:** 0.40/1.00
- **Overall:** 0.43/1.00

#### Chatbot Response:
```
I encountered an error processing your query: SQL query failed validation checks
```

#### Error Details:
SQL query failed validation checks

#### Technical Details:
- SQL Executed: 0 characters
- Row Count: 0
- Tokens Used: 0
- Cached: False
- HTTP Status: 400

---


### Query #7: Which contracts are expiring in the next 90 days?

**Category:** date_filter  
**Status:** ERROR  
**Response Time:** 3.567s

#### Ratings:
- **Precision:** 0.10/1.00
- **Efficiency:** 0.80/1.00
- **Integrity:** 0.40/1.00
- **Overall:** 0.43/1.00

#### Chatbot Response:
```
I encountered an error processing your query: name 'exec_sub_actions' is not defined
```

#### Error Details:
name 'exec_sub_actions' is not defined

#### Technical Details:
- SQL Executed: 0 characters
- Row Count: 0
- Tokens Used: 0
- Cached: False
- HTTP Status: 400

---


### Query #8: Calculate profit margin for all finished products

**Category:** complex_calculation  
**Status:** ERROR  
**Response Time:** 4.479s

#### Ratings:
- **Precision:** 0.30/1.00
- **Efficiency:** 0.80/1.00
- **Integrity:** 0.40/1.00
- **Overall:** 0.50/1.00

#### Chatbot Response:
```
I encountered an error processing your query: SQL query failed validation checks
```

#### Error Details:
SQL query failed validation checks

#### Technical Details:
- SQL Executed: 0 characters
- Row Count: 0
- Tokens Used: 0
- Cached: False
- HTTP Status: 400

---


### Query #9: Show me monthly sales trend for 2025

**Category:** trend_analysis  
**Status:** ERROR  
**Response Time:** 5.395s

#### Ratings:
- **Precision:** 0.30/1.00
- **Efficiency:** 0.60/1.00
- **Integrity:** 0.40/1.00
- **Overall:** 0.43/1.00

#### Chatbot Response:
```
I encountered an error processing your query: SQL query failed validation checks
```

#### Error Details:
SQL query failed validation checks

#### Technical Details:
- SQL Executed: 0 characters
- Row Count: 0
- Tokens Used: 0
- Cached: False
- HTTP Status: 400

---


### Query #10: What's the average order value by department?

**Category:** aggregation  
**Status:** ERROR  
**Response Time:** 4.429s

#### Ratings:
- **Precision:** 0.30/1.00
- **Efficiency:** 0.80/1.00
- **Integrity:** 0.40/1.00
- **Overall:** 0.50/1.00

#### Chatbot Response:
```
I encountered an error processing your query: SQL query failed validation checks
```

#### Error Details:
SQL query failed validation checks

#### Technical Details:
- SQL Executed: 0 characters
- Row Count: 0
- Tokens Used: 0
- Cached: False
- HTTP Status: 400

---


## Error Analysis

### Error Types Found:
1. **SQL Validation Errors** (6 queries): "SQL query failed validation checks"
2. **Code Errors** (4 queries): "name 'exec_sub_actions' is not defined"

### Error Breakdown:
- Queries 1, 2, 6, 8, 9, 10: SQL validation failed
- Queries 3, 4, 5, 7: Code execution error (undefined variable)

## Conclusion

All 10 test queries failed. The chatbot requires immediate fixes before production use.
