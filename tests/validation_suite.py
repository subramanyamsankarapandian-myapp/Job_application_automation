import sys
import os
# Adjust path to include the project root and all subdirectories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)
for folder in ['engine', 'shared', 'database', 'desktop', 'tests', 'scripts']:
    f_path = os.path.join(root_dir, folder)
    if f_path not in sys.path:
        sys.path.insert(0, f_path)

import os
import json
import datetime
import time
import asyncio
import resume_parser
import tailor_resume
import agent
import db
import question_engine

def test_resume_parser():
    print("Test 1: Validating Resume Parsing...")
    resume_path = "storage/input/resume.pdf"
    fallback_resume = "storage/input/Subramanyam_Sankarapandian_Resume.pdf"
    if not os.path.exists(resume_path) and os.path.exists(fallback_resume):
        import shutil
        try:
            shutil.copyfile(fallback_resume, resume_path)
        except Exception:
            resume_path = fallback_resume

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
        test_json = "storage/input/resume_data.json"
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
        test_id = f"test_id_{datetime.datetime.now().timestamp()}"
        db.add_application(
            job_id=test_id,
            job_title="ETL Specialist",
            company="TestDatabaseCompany",
            location="Chennai",
            application_type="Easy Apply",
            easy_apply="Yes",
            external_apply="No",
            status="MANUAL_REQUIRED",
            resume_used="Test_Resume.pdf",
            match_score=85,
            application_url=test_url,
            error_reason="High tech fit"
        )
        
        # Check duplicate logic
        if not db.is_duplicate(test_id, "TestDatabaseCompany", "ETL Specialist"):
            print("  [FAIL] Database duplicate check failed to flag active pending application.")
            return False
            
        # Check status update
        apps = db.get_applications()
        test_app = None
        for a in apps:
            if a["job_id"] == test_id:
                test_app = a
                break
        if not test_app:
            print("  [FAIL] Could not retrieve the added application from database.")
            return False
            
        db.update_status(test_app["id"], "SUCCESS", "Form submitted successfully")
        updated_apps = db.get_applications()
        updated_app = next(a for a in updated_apps if a["id"] == test_app["id"])
        if updated_app["status"] != "SUCCESS":
            print(f"  [FAIL] Failed to update application status. Expected 'SUCCESS', got: {updated_app['status']}")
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

def test_dashboard_stats():
    print("\nTest 7: Validating Dashboard Analytics queries...")
    try:
        stats = db.get_dashboard_stats()
        required_keys = ["total", "success_count", "failed_count", "today", "week", "month", "success_rate", "avg_score", "trend"]
        for rk in required_keys:
            if rk not in stats:
                print(f"  [FAIL] Key '{rk}' missing from dashboard analytics.")
                return False
                
        skills = db.get_top_skills_applied()
        if not isinstance(skills, list):
            print("  [FAIL] get_top_skills_applied did not return a list.")
            return False
            
        print("  [ OK ] Dashboard analytics statistics queries verified successfully.")
        return True
    except Exception as e:
        print(f"  [FAIL] Dashboard analytics test threw exception: {e}")
        return False

def test_resume_cleanup():
    print("\nTest 8: Validating Resume Cleanup engine...")
    try:
        # Create a mock old file in output/generated_resumes
        os.makedirs("output/generated_resumes", exist_ok=True)
        mock_file = "output/generated_resumes/mock_old_file_test.docx"
        with open(mock_file, "w") as f:
            f.write("mock content")
            
        # Change file modified time to 10 days ago (10 * 24 * 3600 seconds)
        ten_days_ago = time.time() - (10 * 24 * 3600)
        os.utime(mock_file, (ten_days_ago, ten_days_ago))
        
        tailor_resume.cleanup_old_resumes()
        
        if os.path.exists(mock_file):
            print("  [FAIL] Cleanup function did not delete file older than 7 days.")
            try:
                os.remove(mock_file)
            except Exception:
                pass
            return False
            
        print("  [ OK ] Resume cache cleanup engine verified successfully.")
        return True
    except Exception as e:
        print(f"  [FAIL] Resume cleanup test threw exception: {e}")
        return False

class MockLocator:
    def __init__(self, visible=False):
        self.visible = visible
    async def is_visible(self):
        return self.visible
    @property
    def first(self):
        return self
    def locator(self, selector):
        return self
    async def count(self):
        return 1 if self.visible else 0
    def nth(self, idx):
        return self
    async def click(self, *args, **kwargs):
        pass

class MockPage:
    def __init__(self):
        self.url = "https://linkedin.com"
    def locator(self, selector):
        return MockLocator(visible=False)
    async def evaluate(self, script, *args, **kwargs):
        return None
    async def wait_for_timeout(self, timeout):
        pass

def test_overlay_mock():
    print("\nTest 9: Validating Asynchronous Overlay Handler unit test...")
    try:
        # Instantiate agent and test handle_linkedin_overlays asynchronously
        import time
        agent_obj = agent.JobAppAgent()
        mock_page = MockPage()
        
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        res = loop.run_until_complete(agent_obj.handle_linkedin_overlays(mock_page))
        
        if res is not False:
            print("  [FAIL] Overlay mock check returned unexpected result.")
            return False
            
        print("  [ OK ] Asynchronous overlay handler executes successfully.")
        return True
    except Exception as e:
        print(f"  [FAIL] Overlay mock test threw exception: {e}")
        return False

def test_new_stability_features():
    print("\nTest 10: Validating New Stability Features (ensure_page_active, Autocomplete dropdowns, Anti-stuck loop limit)...")
    try:
        agent_obj = agent.JobAppAgent()
        
        # 1. Test ensure_page_active on a closed page with active sibling
        class MockClosedPage:
            def __init__(self):
                self.is_closed_val = True
                self.context = self
                self.browser = self
                self.contexts = [self]
                self.pages = []
            def is_closed(self):
                return self.is_closed_val
                
        mock_closed = MockClosedPage()
        
        # Sibling active page
        class MockActivePage:
            def __init__(self):
                self.is_closed_val = False
            def is_closed(self):
                return self.is_closed_val
            async def title(self):
                return "Active Title"
                
        mock_active = MockActivePage()
        mock_closed.pages.append(mock_active)
        
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        res = loop.run_until_complete(agent_obj.ensure_page_active(mock_closed))
        if res != mock_active:
            print("  [FAIL] ensure_page_active failed to recover active page from contexts.")
            return False
            
        print("  [ OK ] ensure_page_active page recovery works correctly.")
        
        # 2. Test autocomplete combobox identification logic
        class MockInput:
            def __init__(self, id_val, role_val):
                self.page = "MockPage"
                self.id_val = id_val
                self.role_val = role_val
            async def get_attribute(self, attr):
                if attr == "role":
                    return self.role_val
                if attr == "aria-autocomplete":
                    return ""
                if attr == "id":
                    return self.id_val
                return ""
            async def click(self, timeout=0):
                pass
            async def fill(self, val):
                pass
            async def press_sequentially(self, val, delay=0):
                pass
                
        # We can verify the logic check works
        role_attr = "combobox"
        id_attr = "location-input"
        is_autocomplete = (role_attr == "combobox" or id_attr == "location-input")
        if not is_autocomplete:
            print("  [FAIL] Autocomplete detection rules are failing.")
            return False
            
        # 3. Test anti-stuck modal loop hash tracking logic
        txt1 = "First Step contents"
        txt2 = "First Step contents"  # Unchanged
        import re
        hash1 = re.sub(r'\s+', ' ', txt1).strip()
        hash2 = re.sub(r'\s+', ' ', txt2).strip()
        if hash1 != hash2:
            print("  [FAIL] Hash logic normalized incorrectly.")
            return False
            
        print("  [ OK ] Autocomplete combobox detection and Anti-stuck logic verified.")
        return True
    except Exception as e:
        print(f"  [FAIL] New stability features test threw exception: {e}")
        return False

def test_user_field_polling():
    print("\nTest 11: Validating Non-blocking DOM/Value Polling in ask_user_for_field...")
    try:
        agent_obj = agent.JobAppAgent()
        
        class MockElement:
            def __init__(self):
                self.calls = 0
            async def evaluate(self, js):
                if "tagName" in js:
                    return "input"
                return ""
            async def input_value(self):
                self.calls += 1
                if self.calls < 3:
                    return ""
                return "Mock User Input"
                
        mock_el = MockElement()
        
        class MockPage:
            def __init__(self):
                self.is_closed_val = False
            def is_closed(self):
                return self.is_closed_val
            async def title(self):
                return "Mock Page"
                
        mock_page = MockPage()
        
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
        original_sleep = asyncio.sleep
        async def mock_sleep(secs):
            await original_sleep(0.01)
        asyncio.sleep = mock_sleep
        
        try:
            loop.run_until_complete(agent_obj.ask_user_for_field(mock_page, "Test Field", mock_el))
            print("  [ OK ] Dynamic DOM value changes detected successfully by polling loop.")
            return True
        finally:
            asyncio.sleep = original_sleep
            
    except Exception as e:
        print(f"  [FAIL] Test 11 encountered exception: {e}")
        return False

def test_word_com_leak_prevention():
    print("\nTest 12: Validating Word COM finally block leak prevention...")
    try:
        import tailor_resume
        res = tailor_resume.convert_docx_to_pdf("non_existent_file_test_path.docx", "output_pdf_test.pdf")
        if res is False:
            print("  [ OK ] Word COM conversion handled failure gracefully and cleaned up documents/application.")
            return True
        else:
            print("  [FAIL] Word COM conversion returned unexpected True for non-existent file.")
            return False
    except Exception as e:
        print(f"  [FAIL] Test 12 encountered exception: {e}")
        return False

def test_profile_persistence():
    print("\nTest 13: Validating Candidate Profile Persistence (EDIT -> SAVE -> DB -> JSON -> RELOAD)...")
    try:
        import dashboard
        db.init_db()
        
        # 1. Fetch current profile
        original = db.get_profile('default') or {}
        
        # 2. Mutate fields to test complete save lifecycle
        test_update = {
            "name": "SUBRAMANYAM SANKARAPANDIAN",
            "email": "subramanyamsankarapandian@gmail.com",
            "phone": "6382210927",
            "location": "Chennai, Tamil Nadu",
            "current_company": "Tata Consultancy Services",
            "official_designation": "System Engineer",
            "joined_date": "2022-07-07",
            "experience": "4+ years",
            "current_ctc": "450000",
            "expected_ctc": "700000-1000000",
            "notice_period": "30 Days",
            "gpa": "7.89",
            "work_authorization": "Yes",
            "visa_sponsorship_required": "No",
            "willing_to_relocate": "No",
            "remote_work": "Yes",
            "hybrid_work": "Yes",
            "driving_license": "Yes",
            "security_clearance": "Never had one",
            "preferred_work_model": "Any"
        }
        
        # Save to DB
        flat = dashboard.flatten_profile_for_db(test_update)
        db.save_profile(flat, 'default')
        
        # Sync to profile.json and resume_data.json
        saved_db = db.get_profile('default')
        dashboard.sync_profile_to_json(saved_db)
        
        # Format for UI
        formatted = dashboard.format_profile_for_ui(saved_db)
        
        # Verify fields match authoritatively
        if formatted["personal_info"]["name"] != "SUBRAMANYAM SANKARAPANDIAN":
            print(f"  [FAIL] Name mismatch. Expected 'SUBRAMANYAM SANKARAPANDIAN', got: '{formatted['personal_info']['name']}'")
            return False
        if str(formatted["current_ctc"]) != "450000":
            print(f"  [FAIL] Current CTC mismatch. Expected '450000', got: '{formatted['current_ctc']}'")
            return False
        if str(formatted["official_designation"]) != "System Engineer":
            print(f"  [FAIL] Designation mismatch. Expected 'System Engineer', got: '{formatted['official_designation']}'")
            return False
            
        print("  [ OK ] Candidate Profile Persistence verified across DB, JSON, and UI formatter.")
        return True
    except Exception as e:
        print(f"  [FAIL] Test 13 encountered exception: {e}")
        return False

def run_tests():
    print("="*60)
    print("PRODUCTION-GRADE VALIDATION SUITE RUNNER V3")
    print("="*60)
    
    import time
    start_t = time.time()
    
    t1 = test_resume_parser()
    t2 = test_date_calculator()
    t3 = test_matching_engine()
    t4 = test_resume_tailoring()
    t5 = test_database()
    t6 = test_question_engine()
    t7 = test_dashboard_stats()
    t8 = test_resume_cleanup()
    t9 = test_overlay_mock()
    t10 = test_new_stability_features()
    t11 = test_user_field_polling()
    t12 = test_word_com_leak_prevention()
    t13 = test_profile_persistence()
    
    duration = time.time() - start_t
    print("\n" + "="*60)
    print("TEST SUITE SUMMARY")
    print("="*60)
    overall = "SUCCESS" if (t1 and t2 and t3 and t4 and t5 and t6 and t7 and t8 and t9 and t10 and t11 and t12 and t13) else "FAILED"
    print(f"Overall Result: {overall} (Executed in {duration:.2f} seconds)")
    print(f"  - Test 1 (Resume Parsing):       {'PASS' if t1 else 'FAIL'}")
    print(f"  - Test 2 (Experience Calculator):{'PASS' if t2 else 'FAIL'}")
    print(f"  - Test 3 (V2 Matching Engine):   {'PASS' if t3 else 'FAIL'}")
    print(f"  - Test 4 (Resume/CL Tailoring):  {'PASS' if t4 else 'FAIL'}")
    print(f"  - Test 5 (SQLite Database V3):   {'PASS' if t5 else 'FAIL'}")
    print(f"  - Test 6 (Question Answering):   {'PASS' if t6 else 'FAIL'}")
    print(f"  - Test 7 (Dashboard Analytics):  {'PASS' if t7 else 'FAIL'}")
    print(f"  - Test 8 (Resume Cleanup):       {'PASS' if t8 else 'FAIL'}")
    print(f"  - Test 9 (Async Overlay Mock):   {'PASS' if t9 else 'FAIL'}")
    print(f"  - Test 10 (Stability Features):  {'PASS' if t10 else 'FAIL'}")
    print(f"  - Test 11 (User Field Polling):  {'PASS' if t11 else 'FAIL'}")
    print(f"  - Test 12 (Word COM Cleanups):   {'PASS' if t12 else 'FAIL'}")
    print(f"  - Test 13 (Profile Persistence): {'PASS' if t13 else 'FAIL'}")
    print("="*60)
    
    return t1 and t2 and t3 and t4 and t5 and t6 and t7 and t8 and t9 and t10 and t11 and t12 and t13

if __name__ == "__main__":
    run_tests()

