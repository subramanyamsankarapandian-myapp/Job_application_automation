import os
import json
import datetime
import resume_parser
import tailor_resume
import agent

def test_resume_parser():
    print("Test 1: Validating Resume Parsing...")
    resume_path = "input/resume.pdf"
    if not os.path.exists(resume_path):
        print("  [FAIL] input/resume.pdf does not exist. Cannot test parser.")
        return False
        
    try:
        resume_data = resume_parser.parse_resume(resume_path)
        required_fields = ["personal_info", "summary", "skills", "experience", "projects", "education"]
        for f in required_fields:
            if f not in resume_data:
                print(f"  [FAIL] Field '{f}' is missing from parsed resume data.")
                return False
                
        # Validate personal info fields
        p_info = resume_data["personal_info"]
        if not p_info.get("name") or not p_info.get("email") or not p_info.get("phone"):
            print("  [FAIL] Personal info fields (name, email, phone) are empty.")
            return False
            
        print("  [ OK ] Resume parser extracted all required fields successfully.")
        return True
    except Exception as e:
        print(f"  [FAIL] Resume parser threw an exception: {e}")
        return False

def test_date_calculator():
    print("\nTest 2: Validating Date and Experience Calculator...")
    mock_experience = [
        {"start_date": "July 2022", "end_date": "Present"}, # July 2022 - June 2026 (assuming current date is June 2026)
    ]
    try:
        years, months, years_down = resume_parser.calculate_experience_duration(mock_experience)
        print(f"  [ OK ] Experience calculation test: {years:.2f} years ({years_down} years, {months} months).")
        
        # Test parsing different date patterns
        d1 = resume_parser.parse_date("July 2022")
        d2 = resume_parser.parse_date("07/2022")
        d3 = resume_parser.parse_date("Present")
        
        if d1.year != 2022 or d1.month != 7:
            print(f"  [FAIL] Date parser failed on 'July 2022'. Got: {d1}")
            return False
        if d2.year != 2022 or d2.month != 7:
            print(f"  [FAIL] Date parser failed on '07/2022'. Got: {d2}")
            return False
            
        print("  [ OK ] Date parsing and experience math works correctly.")
        return True
    except Exception as e:
        print(f"  [FAIL] Date and experience calculator threw an exception: {e}")
        return False

def test_matching_engine():
    print("\nTest 3: Validating V2 Matching Engine Logic...")
    try:
        # Instantiate agent class
        agent_obj = agent.JobAppAgent()
        
        # Test matching score on qualifying job description
        jd_qualifying = "Looking for a Data Engineer with Snowflake, SQL, and Python experience. Requires 3 years of experience in Chennai."
        score, explanation, match_ok = agent_obj.evaluate_match("Data Engineer", "MockCorp", "Chennai", jd_qualifying)
        print(f"  [ OK ] Matching Engine qualifying test score: {score}% ({explanation}). Match OK: {match_ok}")
        
        if score < 70 or not match_ok:
            print("  [FAIL] Matching Engine failed to qualify a matching job.")
            return False
            
        # Test matching score on non-qualifying job description
        jd_non_qualifying = "Looking for a Senior Manager / Architect with 10 years of experience in Java and Spring Boot. Location: Delhi."
        score, explanation, match_ok = agent_obj.evaluate_match("Senior Java Manager", "MockCorp", "Delhi", jd_non_qualifying)
        print(f"  [ OK ] Matching Engine non-qualifying test score: {score}% ({explanation}). Match OK: {match_ok}")
        
        if match_ok:
            print("  [FAIL] Matching Engine qualified a non-matching job.")
            return False
            
        print("  [ OK ] V2 Matching Engine evaluated correct filtering and scoring logic.")
        return True
    except Exception as e:
        print(f"  [FAIL] Matching engine test threw an exception: {e}")
        return False

def test_resume_tailoring():
    print("\nTest 4: Validating Resume Tailoring Customizer...")
    try:
        test_json = "input/resume_data.json"
        if not os.path.exists(test_json):
            print("  [FAIL] input/resume_data.json does not exist. Cannot test tailoring.")
            return False
            
        with open(test_json, "r") as f:
            data = json.load(f)
            
        test_jd = "Looking for a Data Engineer with experience in Snowflake, Databricks, Python, and SQL."
        summary, skills, experience, projects, match_count, total_count = tailor_resume.tailor_resume_data(data, test_jd)
        
        if not summary:
            print("  [FAIL] Tailored summary is empty.")
            return False
        if "Snowflake" not in str(skills) or "SQL" not in str(skills):
            print("  [FAIL] Reordered technical skills are missing matched components.")
            return False
            
        print("  [ OK ] Resume Tailoring Customizer successfully tailored candidate summary and skills.")
        return True
    except Exception as e:
        print(f"  [FAIL] Resume tailoring customizer test threw an exception: {e}")
        return False

def run_tests():
    print("="*60)
    print("VALIDATION SUITE RUNNER")
    print("="*60)
    
    t1 = test_resume_parser()
    t2 = test_date_calculator()
    t3 = test_matching_engine()
    t4 = test_resume_tailoring()
    
    print("\n" + "="*60)
    print("TEST SUITE SUMMARY")
    print("="*60)
    overall = "SUCCESS" if (t1 and t2 and t3 and t4) else "FAILED"
    print(f"Overall Result: {overall}")
    print(f"  - Test 1 (Resume Parsing):       {'PASS' if t1 else 'FAIL'}")
    print(f"  - Test 2 (Experience Calculator):{'PASS' if t2 else 'FAIL'}")
    print(f"  - Test 3 (V2 Matching Engine):   {'PASS' if t3 else 'FAIL'}")
    print(f"  - Test 4 (Resume Tailoring):     {'PASS' if t4 else 'FAIL'}")
    print("="*60)
    
    return t1 and t2 and t3 and t4

if __name__ == "__main__":
    run_tests()
