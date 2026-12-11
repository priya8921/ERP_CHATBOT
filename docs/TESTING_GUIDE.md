# Testing Guide for 10 Demo Questions

## Overview
This guide helps you test all 10 demo questions to evaluate the chatbot's performance and role-based access control.

## Prerequisites

1. **Backend must be running:**
   ```bash
   docker-compose up backend
   ```

2. **Know the passwords for test users:**
   - `procurementm` (procurement_manager role)
   - `salesm` (sales_manager role)  
   - `admin` (admin role)

   If you don't know the passwords, you can:
   - Check your user creation/migration scripts
   - Reset passwords in the database
   - Use the frontend to login and check what works

## Automated Testing

### Option 1: Use the Python Test Script

1. **Update passwords in the script:**
   Edit `scripts/test_demo_questions.py` and update the `test_users` dictionary with correct passwords.

2. **Run the test:**
   ```bash
   python3 scripts/test_demo_questions.py
   ```

3. **Review results:**
   - Results are printed to console
   - JSON results saved to `test_results_YYYYMMDD_HHMMSS.json`

### Option 2: Manual Testing via Frontend

1. **Login to the frontend** as each role
2. **Test each question** in the chat interface
3. **Record results** manually

## Manual Testing Checklist

### For Procurement Manager (`procurementm`)

Test these questions (should work):
- ✅ Q1: "What is the total procurement spend for 2025?"
- ✅ Q2: "Show me the top 10 suppliers by total spend"
- ✅ Q3: "Which departments have exceeded their budget allocation?"
- ✅ Q4: "List all suppliers with a rating below 3.0"
- ✅ Q5: "How many purchase orders are pending approval?"
- ✅ Q9: "List all finished products and their list prices"

Test these questions (should show "Access denied"):
- ❌ Q6: "What is our total sales revenue for 2025?" → Should deny
- ❌ Q7: "Show me the top 5 customers by sales volume" → Should deny
- ❌ Q8: "How many sales orders were delivered this month?" → Should deny
- ❌ Q10: "Compare total sales revenue with total procurement spend for 2025" → Should deny

### For Sales Manager (`salesm`)

Test these questions (should work):
- ✅ Q6: "What is our total sales revenue for 2025?"
- ✅ Q7: "Show me the top 5 customers by sales volume"
- ✅ Q8: "How many sales orders were delivered this month?"
- ✅ Q9: "List all finished products and their list prices"

Test these questions (should show "Access denied"):
- ❌ Q1: "What is the total procurement spend for 2025?" → Should deny
- ❌ Q2: "Show me the top 10 suppliers by total spend" → Should deny
- ❌ Q3: "Which departments have exceeded their budget allocation?" → Should deny
- ❌ Q4: "List all suppliers with a rating below 3.0" → Should deny
- ❌ Q5: "How many purchase orders are pending approval?" → Should deny
- ❌ Q10: "Compare total sales revenue with total procurement spend for 2025" → Should deny

### For Admin (`admin`)

Test these questions (should all work):
- ✅ Q1-Q10: All questions should work

## What to Look For

### Success Indicators:
1. **Correct Answer**: Question returns relevant data
2. **Proper SQL**: Check the `sql_executed` field in response
3. **Reasonable Response Time**: < 30 seconds per question
4. **Clear Error Messages**: Access denied shows "Access denied: You do not have permission..." not generic errors

### Failure Indicators:
1. **Generic Errors**: "Unexpected error" instead of specific access denied
2. **Wrong Data**: Returns data user shouldn't see
3. **Timeout**: Request takes > 60 seconds
4. **SQL Errors**: Malformed SQL queries

## Expected Results Summary

| Question | Procurement Mgr | Sales Mgr | Admin |
|----------|---------------|-----------|-------|
| Q1: Procurement spend 2025 | ✅ | ❌ Deny | ✅ |
| Q2: Top 10 suppliers | ✅ | ❌ Deny | ✅ |
| Q3: Budget exceeded | ✅ | ❌ Deny | ✅ |
| Q4: Suppliers rating < 3.0 | ✅ | ❌ Deny | ✅ |
| Q5: Pending POs | ✅ | ❌ Deny | ✅ |
| Q6: Sales revenue 2025 | ❌ Deny | ✅ | ✅ |
| Q7: Top 5 customers | ❌ Deny | ✅ | ✅ |
| Q8: Delivered orders this month | ❌ Deny | ✅ | ✅ |
| Q9: Finished products | ✅ | ✅ | ✅ |
| Q10: Compare sales vs procurement | ❌ Deny | ❌ Deny | ✅ |

## Troubleshooting

### Login Fails
- Check if backend is running: `docker-compose ps`
- Verify user exists: Check database
- Try resetting password in database

### Questions Return Errors
- Check backend logs: `docker-compose logs backend --tail=50`
- Verify database has data: Check table row counts
- Check if query validator is working: Look for "Access denied" vs generic errors

### Access Denied Not Working
- Verify roles are correct in database
- Check `rbac_service.get_accessible_tables()` returns correct tables
- Verify `query_validator.extract_table_names()` correctly identifies tables

## Next Steps After Testing

1. **Document Results**: Record which questions work/fail
2. **Fix Issues**: Address any unexpected failures
3. **Optimize**: Improve response times if needed
4. **Update Demo**: Adjust demo flow based on results

