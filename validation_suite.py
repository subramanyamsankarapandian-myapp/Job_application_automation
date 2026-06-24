import os
import json
import datetime
import resume_parser
import tailor_resume
import agent
import db
import question_engine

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
        {"start_date": "July 2022", "end_date": "Present"},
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
        agent_obj = agent.JobAppAgent()
        jd_qualifying = "Looking for a Data Engineer with Snowflake, SQL, and Python experience. Requires 3 years of experience in Chennai."
        score, explanation, match_ok = agent_obj.evaluate_match("Data Engineer", "MockCorp", "Chennai", jd_qualifying)
        print(f"  [ OK ] Matching Engine qualifying test score: {score}% ({explanation}). Match OK: {match_ok}")
        
        if score < 70 or not match_ok:
            print("  [FAIL] Matching Engine failed to qualify a matching job.")
            return False
            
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
    print("\nTest 4: Validating Resume & Cover Letter Tailoring Customizer...")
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
            
        # Test cover letter fallback body
        body = tailor_resume.template_cover_letter_body(data, test_jd, "TestCompany", "Data Engineer")
        if "Data Engineer" not in body or "TestCompany" not in body:
            print("  [FAIL] Cover letter fallback generation failed.")
            return False
            
        print("  [ OK ] Resume and Cover Letter Tailoring engines verified successfully.")
        return True
    except Exception as e:
        print(f"  [FAIL] Resume/Cover letter tailoring test threw an exception: {e}")
        return False

def test_database():
    print("\nTest 5: Validating Database Engine...")
    try:
        db.init_db()
        test_url = f"http://test.job/{datetime.datetime.now().timestamp()}"
        db.add_application(
            job_url=test_url,
            company="TestDatabaseCompany",
            role="ETL Specialist",
            ats_platform="Lever",
            resume_used="Test_Resume.pdf",
            cover_letter_used="Test_CL.pdf",
            status="Pending Review",
            match_score=85,
            match_explanation="High tech fit"
        )
        
        # Check duplicate logic
        if not db.is_duplicate(test_url, "TestDatabaseCompany", "ETL Specialist"):
            print("  [FAIL] Database duplicate check failed to flag active pending application.")
            return False
            
        # Check status update
        apps = db.get_applications()
        test_app = None
        for a in apps:
            if a["job_url"] == test_url:
                test_app = a
                break
        if not test_app:
            print("  [FAIL] Could not retrieve the added application from database.")
            return False
            
        db.update_status(test_app["id"], "Approved")
        updated_apps = db.get_applications()
        updated_app = next(a for a in updated_apps if a["id"] == test_app["id"])
        if updated_app["status"] != "Approved":
            print(f"  [FAIL] Failed to update application status. Expected 'Approved', got: {updated_app['status']}")
            return False
            
        print("  [ OK ] SQLite Database CRUD operations verified successfully.")
        return True
    except Exception as e:
        print(f"  [FAIL] Database test threw an exception: {e}")
        return False

def test_question_engine():
    print("\nTest 6: Validating Dynamic Question Answering...")
    try:
        mock_profile = {
            "notice_period": "30 Days",
            "current_ctc": "600000",
            "expected_ctc": "1000000",
            "willing_to_relocate": True,
            "remote_work": True,
            "work_authorization": "Yes",
            "custom_answers": {
                "gpa": "8.5",
                "notice": "30 days"
            }
        }
        mock_resume = {"skills": {"Languages": ["Python", "SQL"]}}
        
        # Test Notice Period
        ans1 = question_engine.answer_question("what is your notice period?", mock_profile, mock_resume)
        if "30 days" not in ans1.lower():
            print(f"  [FAIL] Question engine notice period mismatch. Got: {ans1}")
            return False
            
        # Test CTC
        ans2 = question_engine.answer_question("what is your expected salary?", mock_profile, mock_resume)
        if ans2 != "1000000":
            print(f"  [FAIL] Question engine expected CTC mismatch. Got: {ans2}")
            return False
            
        # Test Relocation
        ans3 = question_engine.answer_question("are you willing to relocate?", mock_profile, mock_resume)
        if ans3 != "Yes":
            print(f"  [FAIL] Question engine relocation mismatch. Got: {ans3}")
            return False
            
        # Test Custom GPA
        ans4 = question_engine.answer_question("what is your cumulative GPA?", mock_profile, mock_resume)
        if ans4 != "8.5":
            print(f"  [FAIL] Question engine custom answer GPA mismatch. Got: {ans4}")
            return False
            
        print("  [ OK ] Dynamic Question Answering engine verified successfully.")
        return True
    except Exception as e:
        print(f"  [FAIL] Question engine test threw an exception: {e}")
        return False

def run_tests():
    print("="*60)
    print("VALIDATION SUITE RUNNER V2")
    print("="*60)
    
    t1 = test_resume_parser()
    t2 = test_date_calculator()
    t3 = test_matching_engine()
    t4 = test_resume_tailoring()
    t5 = test_database()
    t6 = test_question_engine()
    
    print("\n" + "="*60)
    print("TEST SUITE SUMMARY")
    print("="*60)
    overall = "SUCCESS" if (t1 and t2 and t3 and t4 and t5 and t6) else "FAILED"
    print(f"Overall Result: {overall}")
    print(f"  - Test 1 (Resume Parsing):       {'PASS' if t1 else 'FAIL'}")
    print(f"  - Test 2 (Experience Calculator):{'PASS' if t2 else 'FAIL'}")
    print(f"  - Test 3 (V2 Matching Engine):   {'PASS' if t3 else 'FAIL'}")
    print(f"  - Test 4 (Resume/CL Tailoring):  {'PASS' if t4 else 'FAIL'}")
    print(f"  - Test 5 (SQLite Database):      {'PASS' if t5 else 'FAIL'}")
    print(f"  - Test 6 (Question Answering):   {'PASS' if t6 else 'FAIL'}")
    print("="*60)
    
    return t1 and t2 and t3 and t4 and t5 and t6

if __name__ == "__main__":
    run_tests()

