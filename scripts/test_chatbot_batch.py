#!/usr/bin/env python3
"""
Batch test script for chatbot evaluation
Tests queries and rates responses on Precision, Efficiency, and Integrity
"""
import json
import time
import requests
from typing import Dict, List, Any
from datetime import datetime

# Test queries
TEST_QUERIES = [
    {"id": 1, "query": "show me top 5 suppliers", "category": "simple_query"},
    {"id": 2, "query": "What's our total procurement spend this year?", "category": "calculation"},
    {"id": 3, "query": "List all products with price greater than $100", "category": "filter_query"},
    {"id": 4, "query": "Show me suppliers with ratings below 3.0", "category": "filter_query"},
    {"id": 5, "query": "What are the top 10 customers by sales revenue?", "category": "aggregation"},
    {"id": 6, "query": "Compare our spend between this quarter and last quarter", "category": "comparison"},
    {"id": 7, "query": "Which contracts are expiring in the next 90 days?", "category": "date_filter"},
    {"id": 8, "query": "Calculate profit margin for all finished products", "category": "complex_calculation"},
    {"id": 9, "query": "Show me monthly sales trend for 2025", "category": "trend_analysis"},
    {"id": 10, "query": "What's the average order value by department?", "category": "aggregation"}
]

API_URL = "http://localhost:8000/api/chat/query"

def test_query(query_data: Dict[str, Any]) -> Dict[str, Any]:
    """Test a single query and return results"""
    query_id = query_data["id"]
    query = query_data["query"]
    category = query_data["category"]
    
    print(f"\n{'='*80}")
    print(f"Query #{query_id}: {query}")
    print(f"Category: {category}")
    print(f"{'='*80}")
    
    start_time = time.time()
    
    try:
        response = requests.post(
            API_URL,
            json={"query": query},
            headers={"Content-Type": "application/json"},
            timeout=60
        )
        
        elapsed_time = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            return {
                "query_id": query_id,
                "query": query,
                "category": category,
                "status": "success",
                "response_time": round(elapsed_time, 3),
                "response": data.get("response", ""),
                "sql_executed": data.get("sql_executed", ""),
                "row_count": data.get("row_count", 0),
                "query_type": data.get("query_type", "unknown"),
                "success": data.get("success", False),
                "cached": data.get("cached", False),
                "tokens_used": data.get("tokens_used", 0),
                "duration_seconds": data.get("duration_seconds", 0),
                "chain_of_thought": data.get("chain_of_thought", []),
                "error": None,
                "http_status": response.status_code
            }
        else:
            error_data = response.json() if response.content else {}
            return {
                "query_id": query_id,
                "query": query,
                "category": category,
                "status": "error",
                "response_time": round(elapsed_time, 3),
                "response": error_data.get("detail", {}).get("message", str(response.status_code)),
                "sql_executed": "",
                "row_count": 0,
                "query_type": "error",
                "success": False,
                "cached": False,
                "tokens_used": 0,
                "duration_seconds": round(elapsed_time, 3),
                "chain_of_thought": [],
                "error": error_data.get("detail", {}).get("error_details", str(response.status_code)),
                "http_status": response.status_code
            }
            
    except requests.exceptions.Timeout:
        return {
            "query_id": query_id,
            "query": query,
            "category": category,
            "status": "timeout",
            "response_time": 60.0,
            "response": "Request timed out after 60 seconds",
            "sql_executed": "",
            "row_count": 0,
            "query_type": "error",
            "success": False,
            "cached": False,
            "tokens_used": 0,
            "duration_seconds": 60.0,
            "chain_of_thought": [],
            "error": "Timeout",
            "http_status": 0
        }
    except Exception as e:
        return {
            "query_id": query_id,
            "query": query,
            "category": category,
            "status": "exception",
            "response_time": time.time() - start_time,
            "response": f"Exception: {str(e)}",
            "sql_executed": "",
            "row_count": 0,
            "query_type": "error",
            "success": False,
            "cached": False,
            "tokens_used": 0,
            "duration_seconds": time.time() - start_time,
            "chain_of_thought": [],
            "error": str(e),
            "http_status": 0
        }

def rate_response(result: Dict[str, Any]) -> Dict[str, float]:
    """Rate response on Precision, Efficiency, and Integrity"""
    precision_score = 0.0
    efficiency_score = 0.0
    integrity_score = 0.0
    
    # PRECISION: Accuracy and correctness
    if result["status"] == "success":
        if result["success"]:
            precision_score += 0.4  # Query executed successfully
        if result["row_count"] > 0:
            precision_score += 0.3  # Returned data
        if result["response"] and len(result["response"]) > 50:
            precision_score += 0.2  # Has meaningful response
        if result["sql_executed"]:
            precision_score += 0.1  # SQL was generated
    elif result["status"] == "error":
        if "validation" in result.get("error", "").lower():
            precision_score = 0.3  # Caught validation error (good)
        else:
            precision_score = 0.1  # Other errors
    
    # EFFICIENCY: Speed and optimization
    response_time = result["response_time"]
    if response_time < 2.0:
        efficiency_score = 1.0
    elif response_time < 5.0:
        efficiency_score = 0.8
    elif response_time < 10.0:
        efficiency_score = 0.6
    elif response_time < 20.0:
        efficiency_score = 0.4
    else:
        efficiency_score = 0.2
    
    # Bonus for caching
    if result.get("cached", False):
        efficiency_score = min(1.0, efficiency_score + 0.2)
    
    # INTEGRITY: Completeness and trustworthiness
    if result["status"] == "success":
        integrity_score += 0.3  # Successful execution
        if result["sql_executed"]:
            integrity_score += 0.2  # SQL transparency
        if result["chain_of_thought"]:
            integrity_score += 0.2  # Process visibility
        if result["response"] and len(result["response"]) > 100:
            integrity_score += 0.2  # Detailed response
        if result.get("tokens_used", 0) > 0:
            integrity_score += 0.1  # Token tracking
    elif result["status"] == "error":
        if result.get("error"):
            integrity_score = 0.4  # Error reported (transparent)
        else:
            integrity_score = 0.1  # Silent failure
    
    return {
        "precision": round(precision_score, 2),
        "efficiency": round(efficiency_score, 2),
        "integrity": round(integrity_score, 2),
        "overall": round((precision_score + efficiency_score + integrity_score) / 3, 2)
    }

def print_results(results: List[Dict[str, Any]]):
    """Print formatted results"""
    print("\n" + "="*100)
    print("BATCH TEST RESULTS - CHATBOT EVALUATION")
    print("="*100)
    print(f"Test Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Total Queries: {len(results)}")
    print("="*100)
    
    # Summary statistics
    successful = sum(1 for r in results if r["status"] == "success" and r["success"])
    errors = sum(1 for r in results if r["status"] == "error")
    timeouts = sum(1 for r in results if r["status"] == "timeout")
    avg_time = sum(r["response_time"] for r in results) / len(results) if results else 0
    
    print(f"\nSUMMARY:")
    print(f"  Successful: {successful}/{len(results)}")
    print(f"  Errors: {errors}/{len(results)}")
    print(f"  Timeouts: {timeouts}/{len(results)}")
    print(f"  Average Response Time: {avg_time:.2f}s")
    
    # Detailed results
    print(f"\n{'='*100}")
    print("DETAILED RESULTS")
    print(f"{'='*100}\n")
    
    for result in results:
        ratings = rate_response(result)
        
        print(f"Query #{result['query_id']}: {result['query']}")
        print(f"  Category: {result['category']}")
        print(f"  Status: {result['status'].upper()}")
        print(f"  Response Time: {result['response_time']:.3f}s")
        print(f"  Success: {result['success']}")
        print(f"  Cached: {result.get('cached', False)}")
        print(f"  Row Count: {result['row_count']}")
        print(f"  Tokens Used: {result.get('tokens_used', 0)}")
        
        print(f"\n  RATINGS:")
        print(f"    Precision: {ratings['precision']:.2f}/1.00")
        print(f"    Efficiency: {ratings['efficiency']:.2f}/1.00")
        print(f"    Integrity: {ratings['integrity']:.2f}/1.00")
        print(f"    Overall: {ratings['overall']:.2f}/1.00")
        
        print(f"\n  RESPONSE (first 300 chars):")
        response_preview = result['response'][:300] + "..." if len(result['response']) > 300 else result['response']
        print(f"    {response_preview}")
        
        if result.get('sql_executed'):
            print(f"\n  SQL EXECUTED (first 200 chars):")
            sql_preview = result['sql_executed'][:200] + "..." if len(result['sql_executed']) > 200 else result['sql_executed']
            print(f"    {sql_preview}")
        
        if result.get('error'):
            print(f"\n  ERROR:")
            print(f"    {result['error']}")
        
        print(f"\n  {'-'*100}\n")
    
    # Overall ratings
    all_ratings = [rate_response(r) for r in results]
    avg_precision = sum(r["precision"] for r in all_ratings) / len(all_ratings)
    avg_efficiency = sum(r["efficiency"] for r in all_ratings) / len(all_ratings)
    avg_integrity = sum(r["integrity"] for r in all_ratings) / len(all_ratings)
    avg_overall = sum(r["overall"] for r in all_ratings) / len(all_ratings)
    
    print(f"{'='*100}")
    print("OVERALL RATINGS")
    print(f"{'='*100}")
    print(f"  Average Precision: {avg_precision:.2f}/1.00")
    print(f"  Average Efficiency: {avg_efficiency:.2f}/1.00")
    print(f"  Average Integrity: {avg_integrity:.2f}/1.00")
    print(f"  Average Overall: {avg_overall:.2f}/1.00")
    print(f"{'='*100}\n")

if __name__ == "__main__":
    print("Starting batch test...")
    print(f"Testing {len(TEST_QUERIES)} queries against {API_URL}\n")
    
    results = []
    for query_data in TEST_QUERIES:
        result = test_query(query_data)
        results.append(result)
        time.sleep(1)  # Small delay between queries
    
    print_results(results)
    
    # Save to file
    output_file = f"test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"\nResults saved to: {output_file}")

