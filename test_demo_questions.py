#!/usr/bin/env python3
"""
Test script to evaluate all 10 demo questions for the chatbot.
Tests each question and records success/failure rates.
"""
import requests
import json
import time
from typing import Dict, List, Tuple
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api"

# Demo questions from DEMO_QUESTIONS.md
QUESTIONS = [
    {
        "id": 1,
        "question": "What is the total procurement spend for 2025?",
        "category": "procurement",
        "expected_roles": ["procurement_manager", "admin"]
    },
    {
        "id": 2,
        "question": "Show me the top 10 suppliers by total spend",
        "category": "procurement",
        "expected_roles": ["procurement_manager", "admin"]
    },
    {
        "id": 3,
        "question": "Which departments have exceeded their budget allocation?",
        "category": "procurement",
        "expected_roles": ["procurement_manager", "admin"]
    },
    {
        "id": 4,
        "question": "List all suppliers with a rating below 3.0",
        "category": "procurement",
        "expected_roles": ["procurement_manager", "admin"]
    },
    {
        "id": 5,
        "question": "How many purchase orders are pending approval?",
        "category": "procurement",
        "expected_roles": ["procurement_manager", "admin"]
    },
    {
        "id": 6,
        "question": "What is our total sales revenue for 2025?",
        "category": "sales",
        "expected_roles": ["sales_manager", "admin"]
    },
    {
        "id": 7,
        "question": "Show me the top 5 customers by sales volume",
        "category": "sales",
        "expected_roles": ["sales_manager", "admin"]
    },
    {
        "id": 8,
        "question": "How many sales orders were delivered this month?",
        "category": "sales",
        "expected_roles": ["sales_manager", "admin"]
    },
    {
        "id": 9,
        "question": "List all finished products and their list prices",
        "category": "shared",
        "expected_roles": ["procurement_manager", "sales_manager", "admin"]
    },
    {
        "id": 10,
        "question": "Compare total sales revenue with total procurement spend for 2025",
        "category": "admin_only",
        "expected_roles": ["admin"]
    }
]

class QuestionTester:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.api_base = f"{base_url}/api"
        self.results = []
        
    def login(self, username: str, password: str) -> Tuple[bool, requests.Session]:
        """Login and get session cookie."""
        session = requests.Session()
        try:
            response = session.post(
                f"{self.api_base}/auth/login",
                json={"username": username, "password": password},
                timeout=10
            )
            if response.status_code == 200:
                return True, session
            else:
                print(f"Login failed: {response.status_code} - {response.text}")
                return False, None
        except Exception as e:
            print(f"Login error: {str(e)}")
            return False, None
    
    def test_question(self, question: Dict, session: requests.Session, role: str) -> Dict:
        """Test a single question."""
        headers = {
            "Content-Type": "application/json"
        }
        
        payload = {
            "query": question["question"],
            "context": None
        }
        
        start_time = time.time()
        try:
            response = session.post(
                f"{self.api_base}/chat/query",
                json=payload,
                headers=headers,
                timeout=60
            )
            duration = time.time() - start_time
            
            result = {
                "question_id": question["id"],
                "question": question["question"],
                "category": question["category"],
                "role": role,
                "status_code": response.status_code,
                "duration_seconds": round(duration, 2),
                "success": False,
                "error": None,
                "response": None,
                "expected": role in question["expected_roles"]
            }
            
            if response.status_code == 200:
                data = response.json()
                result["success"] = True
                result["response"] = data.get("response", "")[:200]  # Truncate for display
                result["sql_executed"] = data.get("sql_executed", "")
                result["row_count"] = data.get("row_count", 0)
            elif response.status_code == 403:
                # Access denied - this might be expected
                try:
                    error_data = response.json()
                    result["error"] = error_data.get("detail", {}).get("message", "Access denied")
                    result["expected_denial"] = role not in question["expected_roles"]
                except:
                    result["error"] = "Access denied"
                    result["expected_denial"] = role not in question["expected_roles"]
            else:
                # Other error
                try:
                    error_data = response.json()
                    result["error"] = str(error_data.get("detail", response.text))[:200]
                except:
                    result["error"] = response.text[:200]
            
            return result
            
        except requests.exceptions.Timeout:
            return {
                "question_id": question["id"],
                "question": question["question"],
                "category": question["category"],
                "role": role,
                "status_code": 0,
                "duration_seconds": 60,
                "success": False,
                "error": "Request timeout",
                "expected": role in question["expected_roles"]
            }
        except Exception as e:
            return {
                "question_id": question["id"],
                "question": question["question"],
                "category": question["category"],
                "role": role,
                "status_code": 0,
                "duration_seconds": 0,
                "success": False,
                "error": str(e)[:200],
                "expected": role in question["expected_roles"]
            }
    
    def run_tests(self, test_users: Dict[str, Dict]) -> None:
        """Run all tests for all users."""
        print("=" * 80)
        print("CHATBOT DEMO QUESTIONS TEST SUITE")
        print("=" * 80)
        print(f"Testing {len(QUESTIONS)} questions across {len(test_users)} user roles\n")
        
        all_results = []
        
        for role, user_info in test_users.items():
            print(f"\n{'='*80}")
            print(f"Testing as: {role.upper()}")
            print(f"Username: {user_info['username']}")
            print(f"{'='*80}\n")
            
            # Login
            print(f"Logging in as {user_info['username']}...")
            success, session = self.login(user_info["username"], user_info["password"])
            
            if not success:
                print(f"❌ Failed to login as {role}. Skipping tests for this role.\n")
                continue
            
            print(f"✅ Login successful\n")
            
            # Test each question
            role_results = []
            for question in QUESTIONS:
                print(f"Testing Q{question['id']}: {question['question'][:60]}...")
                result = self.test_question(question, session, role)
                role_results.append(result)
                all_results.append(result)
                
                # Print result
                if result["success"]:
                    print(f"  ✅ SUCCESS ({result['duration_seconds']}s) - {result['row_count']} rows")
                elif result.get("expected_denial", False):
                    print(f"  ✅ EXPECTED DENIAL - {result.get('error', 'Access denied')}")
                else:
                    print(f"  ❌ FAILED - {result.get('error', 'Unknown error')}")
                
                time.sleep(0.5)  # Small delay between requests
            
            # Summary for this role
            print(f"\n--- Summary for {role.upper()} ---")
            successful = sum(1 for r in role_results if r["success"])
            expected_denials = sum(1 for r in role_results if r.get("expected_denial", False))
            failures = len(role_results) - successful - expected_denials
            print(f"✅ Successful: {successful}/{len(QUESTIONS)}")
            print(f"✅ Expected denials: {expected_denials}/{len(QUESTIONS)}")
            print(f"❌ Unexpected failures: {failures}/{len(QUESTIONS)}\n")
        
        # Overall summary
        self.print_summary(all_results)
        self.save_results(all_results)
    
    def print_summary(self, results: List[Dict]) -> None:
        """Print overall summary."""
        print("\n" + "=" * 80)
        print("OVERALL SUMMARY")
        print("=" * 80)
        
        # Group by question
        by_question = {}
        for result in results:
            qid = result["question_id"]
            if qid not in by_question:
                by_question[qid] = []
            by_question[qid].append(result)
        
        print("\nQuestion-by-Question Results:")
        print("-" * 80)
        for qid in sorted(by_question.keys()):
            question = next(q for q in QUESTIONS if q["id"] == qid)
            results_for_q = by_question[qid]
            
            print(f"\nQ{qid}: {question['question']}")
            print(f"  Category: {question['category']}")
            print(f"  Expected roles: {', '.join(question['expected_roles'])}")
            
            for result in results_for_q:
                status = "✅ SUCCESS" if result["success"] else ("✅ EXPECTED DENIAL" if result.get("expected_denial") else "❌ FAILED")
                print(f"    {result['role']:20s} - {status}")
                if result["success"]:
                    print(f"      Response: {result['response'][:100] if result['response'] else 'N/A'}")
                elif result.get("error"):
                    print(f"      Error: {result['error'][:100]}")
        
        # Overall stats
        total = len(results)
        if total > 0:
            successful = sum(1 for r in results if r["success"])
            expected_denials = sum(1 for r in results if r.get("expected_denial", False))
            failures = total - successful - expected_denials
            
            print("\n" + "-" * 80)
            print(f"Total tests: {total}")
            print(f"✅ Successful answers: {successful} ({successful*100/total:.1f}%)")
            print(f"✅ Expected access denials: {expected_denials} ({expected_denials*100/total:.1f}%)")
            print(f"❌ Unexpected failures: {failures} ({failures*100/total:.1f}%)")
        else:
            print("\n" + "-" * 80)
            print("No tests were run. Check login credentials.")
        print("=" * 80)
    
    def save_results(self, results: List[Dict]) -> None:
        """Save results to JSON file."""
        filename = f"test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, 'w') as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "total_questions": len(QUESTIONS),
                "results": results
            }, f, indent=2)
        print(f"\nResults saved to: {filename}")


def main():
    """Main test execution."""
    # Test users found in database
    # NOTE: You'll need to know the passwords for these users
    # Common passwords to try: "password", "admin", "test", or check your user creation scripts
    test_users = {
        "procurement_manager": {
            "username": "procurementm",  # Found in database
            "password": "password"  # Update with actual password
        },
        "sales_manager": {
            "username": "salesm",  # Found in database
            "password": "password"  # Update with actual password
        },
        "admin": {
            "username": "admin",  # Found in database
            "password": "admin"  # Update with actual password
        }
    }
    
    print("⚠️  NOTE: Update passwords in test_users dictionary if login fails!")
    print(f"Found users: {', '.join([u['username'] for u in test_users.values()])}")
    print("\nTo find or reset passwords, you can:")
    print("1. Check your user creation/migration scripts")
    print("2. Reset passwords in the database")
    print("3. Use the frontend to login and check browser cookies")
    print("\nPress Enter to continue (will try default passwords) or Ctrl+C to cancel...")
    try:
        input()
    except KeyboardInterrupt:
        print("\nCancelled.")
        return
    
    tester = QuestionTester()
    tester.run_tests(test_users)


if __name__ == "__main__":
    main()

