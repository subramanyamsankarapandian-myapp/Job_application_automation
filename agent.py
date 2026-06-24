import os
import sys
import csv
import re
import time
import datetime
import socket
import winsound
import json
import sqlite3
import importlib
from playwright.sync_api import sync_playwright
import tailor_resume
import resume_parser
import db
import question_engine

# Dynamic loading of ATS automation handlers
ats_modules = {}
for p in ['workday', 'greenhouse', 'lever', 'oracle', 'successfactors', 'icims', 'smartrecruiters', 'taleo', 'ashby', 'jobvite']:
    try:
        ats_modules[p] = importlib.import_module(f"ats.{p}")
    except Exception as e:
        print(f"Warning: Could not import ATS module {p}: {e}")

# Ensure console supports Unicode characters on Windows
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

# Global Statistics
stats = {
    "found": 0,
    "evaluated": 0,
    "applied": 0,
    "skipped": 0,
    "needs_review": 0,
    "failed": 0,
    "top_jobs": [],
    "failed_jobs": [],
    "resumes_generated": []
}

def load_json_file(path):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

class JobAppAgent:
    def __init__(self):
        # 1. Load Configurations
        self.config = load_json_file("config.json")
        if not self.config:
            print("Error: config.json not found in root directory.")
            sys.exit(1)
            
        self.profile = load_json_file("input/profile.json")
        if not self.profile:
            print("Error: input/profile.json not found.")
            sys.exit(1)
            
        # 2. Auto-parse resume at startup if source exists
        self.resume_pdf_path = "input/resume.pdf"
        self.resume_docx_path = "input/resume.docx"
        
        # Run parser to ensure input/resume_data.json is fresh
        if os.path.exists(self.resume_pdf_path):
            resume_parser.run_parser(self.resume_pdf_path)
        elif os.path.exists(self.resume_docx_path):
            resume_parser.run_parser(self.resume_docx_path)
        else:
            print("Warning: No resume.pdf or resume.docx found in input/ directory. Using existing resume_data.json.")
            
        self.resume_data = load_json_file("input/resume_data.json")
        if not self.resume_data:
            print("Error: input/resume_data.json not found and could not be generated.")
            sys.exit(1)
            
        # 3. Calculate experience dynamically
        self.exp_years, self.exp_months, self.exp_years_down = resume_parser.calculate_experience_duration(self.resume_data["experience"])
        print(f"Candidate Dynamic Experience: {self.exp_years:.2f} years ({self.exp_years_down} years, {self.exp_months} months).")
        
        # 4. Set CSV Paths
        self.reports_dir = os.path.join("output", "reports")
        os.makedirs(self.reports_dir, exist_ok=True)
        self.csv_path = os.path.join(self.reports_dir, "applications.csv")
        self.daily_report_path = os.path.join(self.reports_dir, "daily_report.csv")
        
        # Load applied jobs for duplicate protection
        self.applied_jobs = set()
        self.load_applied_jobs()

    def load_applied_jobs(self):
        # 1. Initialize SQLite Database
        db.init_db()
        
        # 2. Load from CSV
        if os.path.exists(self.csv_path):
            try:
                with open(self.csv_path, mode='r', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    header = next(reader, None)
                    if header:
                        comp_idx = 1
                        role_idx = 2
                        url_idx = 7
                        for row in reader:
                            if len(row) > max(comp_idx, role_idx):
                                comp = row[comp_idx].strip().lower()
                                role = row[role_idx].strip().lower()
                                url = row[url_idx].strip().lower() if len(row) > url_idx else ""
                                self.applied_jobs.add((comp, role))
                                if url:
                                    # Extract jobId from URL for exact match
                                    job_id_match = re.search(r'currentJobId=(\d+)', url)
                                    if job_id_match:
                                        self.applied_jobs.add(job_id_match.group(1))
            except Exception as e:
                print(f"Warning: Could not read {self.csv_path} for duplicate protection: {e}")

        # 3. Load from SQLite Database
        try:
            apps = db.get_applications()
            for app in apps:
                comp = app["company"].strip().lower()
                role = app["role"].strip().lower()
                url = app["job_url"].strip().lower()
                status = app["status"].lower()
                if status in ['submitted', 'applied', 'pending review', 'needs review', 'approved']:
                    self.applied_jobs.add((comp, role))
                    job_id_match = re.search(r'currentjobid=(\d+)', url) or re.search(r'/view/(\d+)', url)
                    if job_id_match:
                        self.applied_jobs.add(job_id_match.group(1))
                    self.applied_jobs.add(url)
            print(f"Loaded duplicate protection database. Total entries: {len(self.applied_jobs)}")
        except Exception as e:
            print(f"Warning: Could not read from SQLite DB for duplicate protection: {e}")

    def append_to_csv(self, company, role, location, score, explanation, resume_ver, url, status, failure_reason="N/A"):
        file_exists = os.path.exists(self.csv_path)
        with open(self.csv_path, mode='a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["Date", "Company", "Role", "Location", "Match Score", "Match Explanation", "Resume File", "Application URL", "Status", "Failure Reason"])
            date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            writer.writerow([date_str, company, role, location, f"{score}%", explanation, resume_ver, url, status, failure_reason])
        self.write_daily_report()

    def write_daily_report(self):
        try:
            today_str = datetime.date.today().strftime("%Y-%m-%d")
            
            jobs_found = 0
            easy_apply_jobs = 0
            external_apply_jobs = 0
            ats_counts = {}
            apps_submitted = 0
            failures = 0
            
            # Read from SQLite applications database for accurate daily statistics
            apps = db.get_applications()
            for app in apps:
                date_val = app["date_applied"].split()[0]
                if date_val == today_str:
                    jobs_found += 1
                    ats = app["ats_platform"]
                    if ats == "LinkedIn Easy Apply":
                        easy_apply_jobs += 1
                    else:
                        external_apply_jobs += 1
                        ats_counts[ats] = ats_counts.get(ats, 0) + 1
                        
                    status = app["status"].lower()
                    if status in ["submitted", "applied"]:
                        apps_submitted += 1
                    elif status == "failed":
                        failures += 1
                        
            success_rate = (apps_submitted / max(1, apps_submitted + failures)) * 100
            ats_breakdown = ", ".join([f"{k}: {v}" for k, v in ats_counts.items()]) if ats_counts else "None"
            
            # Write to daily_report.csv
            report_exists = os.path.exists(self.daily_report_path)
            with open(self.daily_report_path, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if not report_exists:
                    writer.writerow(["Date", "Jobs Found", "Easy Apply Jobs", "External Apply Jobs", "ATS Breakdown", "Applications Submitted", "Failures", "Success Rate (%)"])
                writer.writerow([today_str, jobs_found, easy_apply_jobs, external_apply_jobs, ats_breakdown, apps_submitted, failures, f"{success_rate:.1f}"])
        except Exception as e:
            print(f"Failed to generate daily report: {e}")

    def capture_safe_screenshot(self, page, path):
        if not self.config["logging"].get("save_screenshots", True):
            return False
        try:
            page.add_style_tag(content="* { font-family: Arial, sans-serif !important; }")
        except Exception:
            pass
        try:
            page.screenshot(path=path, timeout=5000)
            return True
        except Exception as e:
            print(f"Failed to capture safe screenshot: {e}")
            return False

    def log_error(self, log_type, exception, url, title, company, page=None):
        os.makedirs("logs", exist_ok=True)
        os.makedirs("screenshots", exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshot_path = "N/A"
        
        if page:
            safe_company = re.sub(r'[^a-zA-Z0-9_]', '', company.replace(" ", "_"))
            safe_role = re.sub(r'[^a-zA-Z0-9_]', '', title.replace(" ", "_"))
            screenshot_filename = f"screenshots/failure_{safe_company}_{safe_role}_{timestamp}.png"
            if self.capture_safe_screenshot(page, screenshot_filename):
                screenshot_path = os.path.abspath(screenshot_filename)
                
        log_filename = f"logs/{log_type}_errors.log"
        try:
            with open(log_filename, "a", encoding="utf-8") as f:
                date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"[{date_str}] ERROR in {log_type}:\n")
                f.write(f"Job: {title} at {company}\n")
                f.write(f"URL: {url}\n")
                f.write(f"Exception: {exception}\n")
                f.write(f"Screenshot: {screenshot_path}\n")
                f.write("-" * 50 + "\n")
        except Exception as e:
            print(f"Failed to write to log file {log_filename}: {e}")

    def play_alert(self):
        try:
            winsound.Beep(1200, 300)
            time.sleep(0.1)
            winsound.Beep(1200, 300)
        except Exception:
            print("\a")

    def generate_cover_letter(self, company, role):
        name = self.resume_data["personal_info"]["name"]
        email = self.resume_data["personal_info"]["email"]
        phone = self.resume_data["personal_info"]["phone"]
        location = self.resume_data["personal_info"]["location"]
        
        first_job = self.resume_data["experience"][0] if self.resume_data["experience"] else {}
        current_company = first_job.get("company", "Tata Consultancy Services")
        current_role = first_job.get("role", "Data Engineer")
        clean_current_role = re.split(r'[-–—:]', current_role)[0].strip()
        
        exp_str = f"{self.exp_years_down}+ years" if self.exp_years_down > 0 else f"{self.exp_months} months"
        
        # Pull candidate skills list
        skills_list = []
        for cat, sks in self.resume_data["skills"].items():
            if cat != "Soft Skills":
                skills_list.extend(sks)
        skills_sample = ", ".join(skills_list[:4])
        
        text = f"""{name}
{location} | Phone: {phone} | Email: {email}

Dear Hiring Manager,

I am writing to express my strong interest in the {role} position at {company}. As a {clean_current_role} with {exp_str} of experience at {current_company}, I specialize in enterprise systems, data operations, and technical support.

In my current role, I monitor business-critical pipelines, troubleshoot workflow failures, perform root cause analysis, and ensure SLA compliance. I am proficient in {skills_sample}, and I am confident that my technical skills and operations experience make me an excellent fit for your team.

Thank you for your time and consideration.

Sincerely,
{name}"""
        output_dir = os.path.join("output", "generated_resumes")
        os.makedirs(output_dir, exist_ok=True)
        safe_company = re.sub(r'[^a-zA-Z0-9_]', '', company.replace(" ", "_"))
        safe_role = re.sub(r'[^a-zA-Z0-9_]', '', role.replace(" ", "_"))
        cl_path = os.path.abspath(os.path.join(output_dir, f"Cover_Letter_{safe_company}_{safe_role}.txt"))
        with open(cl_path, "w", encoding="utf-8") as f:
            f.write(text)
        return cl_path

    def safe_click(self, page, locator, timeout=5000):
        try:
            locator.wait_for(state="visible", timeout=timeout)
            try:
                page.evaluate("() => { document.querySelectorAll('.search-typeahead-v2__results, .search-typeahead-v2__hit, .artdeco-typeahead__results').forEach(el => el.style.display = 'none'); }")
            except Exception:
                pass
            locator.click(timeout=timeout)
            return True
        except Exception as e:
            print(f"Standard click failed or intercepted: {e}. Attempting JavaScript click fallback...")
            try:
                try:
                    page.evaluate("() => { document.querySelectorAll('.search-typeahead-v2__results, .search-typeahead-v2__hit, .artdeco-typeahead__results').forEach(el => el.style.display = 'none'); }")
                except Exception:
                    pass
                locator.evaluate("el => el.click()")
                return True
            except Exception as js_err:
                print(f"JavaScript click fallback also failed: {js_err}")
                return False

    def fill_text_field(self, modal, inp, value):
        try:
            inp.fill(value)
            time.sleep(0.5)
            # Handle autocomplete suggestion lists
            suggestions = modal.locator(".search-typeahead-v2__hit, [data-test-single-typeahead-entity-form-search-result], .search-typeahead-v2__results-list li, .artdeco-typeahead__result").first
            if suggestions.is_visible():
                print("Clicking typeahead suggestion...")
                try:
                    suggestions.click(timeout=1000)
                except Exception:
                    suggestions.evaluate("el => el.click()")
                time.sleep(0.5)
        except Exception as e:
            print(f"Error filling field or selecting suggestion: {e}")
        finally:
            try:
                inp.press("Escape")
            except Exception:
                pass

    def check_security_challenge(self, page):
        challenge_selectors = [
            ".challenge-container", 
            "#captcha", 
            "iframe[src*='arkose']", 
            "iframe[src*='captcha']",
            "div.challenge-dialog"
        ]
        
        is_challenge = False
        if "checkpoint/challenge" in page.url or "security-check" in page.url:
            is_challenge = True
        else:
            for sel in challenge_selectors:
                try:
                    if page.locator(sel).first.is_visible():
                        is_challenge = True
                        break
                except Exception:
                    pass
                    
        if not is_challenge:
            try:
                body_text = page.locator("body").inner_text().lower()
                if "security check" in body_text or "solve the puzzle" in body_text or "verification code" in body_text or "verify your identity" in body_text:
                    is_challenge = True
            except Exception:
                pass
                
        if is_challenge:
            print("\n" + "!"*60)
            print("ALERT: SECURITY CHALLENGE / CAPTCHA / LOGIN DETECTED!")
            print("Please solve the challenge/verification in the Microsoft Edge window.")
            print("!"*60)
            self.play_alert()
            
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            os.makedirs("screenshots", exist_ok=True)
            challenge_screenshot = f"screenshots/security_challenge_{timestamp}.png"
            self.capture_safe_screenshot(page, challenge_screenshot)
            
            input("[Solve the challenge in Microsoft Edge, then press ENTER here to resume]")
            self.check_security_challenge(page)

    def clear_overlays(self, page):
        discard_dialog = page.locator("[data-test-modal-id='data-test-easy-apply-discard-confirmation']").first
        try:
            if discard_dialog.is_visible():
                print("Found discard confirmation dialog. Discarding to clear overlays...")
                discard_btn = discard_dialog.locator("button:has-text('Discard'), button:has-text('Yes, discard')").first
                if discard_btn.is_visible():
                    self.safe_click(page, discard_btn)
                    time.sleep(1.5)
        except Exception as e:
            print(f"Could not clear discard overlay: {e}")

        easy_apply_modal = page.locator(".jobs-easy-apply-modal, [class*='easy-apply-modal']").first
        try:
            if easy_apply_modal.is_visible():
                print("Found open Easy Apply modal at start. Closing it to ensure clean state...")
                close_btn = easy_apply_modal.locator("button[aria-label*='Dismiss']").first
                if close_btn.is_visible():
                    self.safe_click(page, close_btn)
                    time.sleep(1)
                    if discard_dialog.is_visible():
                        discard_btn = discard_dialog.locator("button:has-text('Discard'), button:has-text('Yes, discard')").first
                        if discard_btn.is_visible():
                            self.safe_click(page, discard_btn)
                            time.sleep(1)
        except Exception as e:
            print(f"Could not clear Easy Apply modal: {e}")

    def sanitize_name(self, name):
        name = re.sub(r'\s+', ' ', name).strip()
        words = name.split()
        if len(words) % 2 == 0:
            mid = len(words) // 2
            if words[:mid] == words[mid:]:
                name = " ".join(words[:mid])
        half_len = len(name) // 2
        if half_len > 0 and name[:half_len] == name[half_len:]:
            name = name[:half_len]
        return name

    def evaluate_match(self, title, company, location, jd_text):
        title_lower = title.lower()
        loc_lower = location.lower()
        jd_lower = jd_text.lower()
        
        # 0. Check Company Blacklist
        blacklist = [c.lower() for c in self.profile.get("company_blacklist", [])]
        for black_comp in blacklist:
            if black_comp in company.lower():
                return 0, f"Company is blacklisted: '{company}'", False
                
        # Hard skips on title keywords (e.g. manager, architect, director if applying for developer)
        for k in ["architect", "manager", "director"]:
            if k in title_lower and not any(r in title_lower for r in ["engineer", "developer"]):
                return 0, f"Role matches hard-skipped keyword: '{k}'", False
                
        # 1. Role Match (10% weight)
        role_score = 0
        target_roles = [r.lower() for r in self.profile.get("preferred_roles", [])]
        
        for tr in target_roles:
            if tr in title_lower:
                role_score = 100
                break
                
        if role_score == 0:
            # Fallback score if words match
            matched_words = [w for w in target_roles if any(word in title_lower for word in w.split())]
            if matched_words:
                role_score = 80
            else:
                return 0, f"Unrelated role: '{title}'", False
                
        # 2. Location Match (10% weight)
        location_score = 0
        target_locations = [l.lower() for l in self.profile.get("preferred_locations", [])]
        
        for loc in target_locations:
            if loc in loc_lower:
                location_score = 100
                break
                
        if location_score == 0:
            if "india" in loc_lower:
                location_score = 80
            else:
                return 0, f"Location outside target and India: '{location}'", False
                
        # 3. Experience Match (30% weight)
        low, high = tailor_resume.resume_parser.parse_experience_required(jd_text) or (None, None)
        
        experience_score = 100
        if low is not None:
            if low > self.exp_years + 3:
                return 0, f"Experience required ({low} years) exceeds candidate experience ({self.exp_years:.1f} years)", False
                
            if low > self.exp_years:
                diff = low - self.exp_years
                if diff <= 1:
                    experience_score = 80
                elif diff <= 2:
                    experience_score = 60
                else:
                    experience_score = 40
            elif high is not None and self.exp_years > high + 2:
                experience_score = 90
        
        # 4. Skills Match (50% weight) - Dynamic parsing based on candidate's categories
        candidate_skills = []
        tech_categories = []
        for cat, sk_list in self.resume_data["skills"].items():
            if cat != "Soft Skills":
                tech_categories.append(cat.lower())
                for sk in sk_list:
                    clean = sk.replace("(Basic)", "").replace("(Monitoring)", "").strip().lower()
                    candidate_skills.append(clean)
                    
        candidate_skills = list(dict.fromkeys(candidate_skills))
        
        matched_skills = []
        for skill in candidate_skills:
            if re.search(r'\b' + re.escape(skill) + r'\b', jd_lower):
                matched_skills.append(skill)
                
        # ATS Keyword Overlaps
        ats_keywords = [
            "etl", "pipeline", "data integration", "data warehouse", "dwh", 
            "cloud", "aws", "azure", "gcp", "snowflake", "databricks", 
            "pyspark", "spark", "hadoop", "airflow", "sql", "python", 
            "scala", "java", "migration", "analytics", "bi", "dashboard", "modeling"
        ]
        jd_ats_matches = [kw for kw in ats_keywords if kw in jd_lower]
        
        resume_text_lower = self.resume_data["summary"].lower() + " " + " ".join(candidate_skills)
        candidate_ats = [kw for kw in ats_keywords if kw in resume_text_lower]
        
        matched_ats = [kw for kw in jd_ats_matches if kw in candidate_ats]
        
        skills_match_score = min(100, int((len(matched_skills) / 4) * 100))
        
        if len(jd_ats_matches) == 0:
            keyword_score = 100
        else:
            keyword_score = int((len(matched_ats) / max(1, len(jd_ats_matches))) * 100)
            
        skills_combined_score = int(skills_match_score * 0.7 + keyword_score * 0.3)
        
        # Priority company bonus
        priority_bonus = 0
        priority_list = [c.lower() for c in self.profile.get("company_priority_list", [])]
        for prio_comp in priority_list:
            if prio_comp in company.lower():
                print(f"Priority Company detected: {company}. Granting score bonus.")
                priority_bonus = 10
                break
                
        final_score = int(
            skills_combined_score * 0.5 + 
            experience_score * 0.3 + 
            location_score * 0.1 + 
            keyword_score * 0.1
        ) + priority_bonus
        
        final_score = min(100, final_score)
        
        explanation = (
            f"Skills Match: {skills_combined_score} | "
            f"Experience Match: {experience_score} | "
            f"Location Match: {location_score} | "
            f"Keyword Match: {keyword_score}"
        )
        if priority_bonus > 0:
            explanation += " | Priority Bonus: +10"
            
        min_score = self.profile.get("minimum_match_score", 70)
        match_ok = final_score >= min_score
        
        return final_score, explanation, match_ok

    def run(self):
        print(f"Connecting to Edge over CDP ({self.config['browser']['debugging_host']}:{self.config['browser']['debugging_port']})...")
        with sync_playwright() as p:
            try:
                browser = p.chromium.connect_over_cdp(f"http://{self.config['browser']['debugging_host']}:{self.config['browser']['debugging_port']}")
            except Exception as e:
                print(f"Could not connect to Edge. Make sure it is running on debugging port. Error: {e}")
                return
                
            context = browser.contexts[0]
            page = context.pages[0] if len(context.pages) > 0 else context.new_page()
            
            # Clear overlays at start
            self.clear_overlays(page)
            
            roles = self.profile.get("preferred_roles", [])
            locations = self.profile.get("preferred_locations", ["India"])
            
            # Permute roles and search
            for role in roles:
                for loc in locations:
                    print(f"\nSearching for: {role} in {loc}")
                    self.search_jobs(page, role, loc)
                    
            log_stats()

    def search_jobs(self, page, role_query, location_query):
        self.check_security_challenge(page)
        self.clear_overlays(page)
        
        max_jobs = self.config["search"].get("max_jobs_per_role", 25)
        easy_only = self.config["search"].get("easy_apply_only", True)
        time_range = self.config["search"].get("time_range_seconds", 604800)
        
        # Map time range to LinkedIn format
        f_tpr = f"r{time_range}"
        
        start = 0
        jobs_processed = 0
        
        while jobs_processed < max_jobs:
            search_url = f"https://www.linkedin.com/jobs/search/?keywords={role_query.replace(' ', '%20')}&location={location_query.replace(' ', '%20')}&f_TPR={f_tpr}&start={start}"
            if easy_only:
                search_url += "&f_AL=true"
                
            for attempt in range(1, 4):
                try:
                    print(f"Navigating: {search_url} (Attempt {attempt}/3)")
                    page.goto(search_url, wait_until="domcontentloaded", timeout=self.config["automation"]["navigation_timeout_ms"])
                    page.wait_for_load_state("domcontentloaded")
                    break
                except Exception as e:
                    print(f"Navigation failed on attempt {attempt}: {e}")
                    if attempt == 3:
                        self.log_error("navigation", e, search_url, role_query, f"{location_query} Search")
                        return
                    time.sleep(3)
                    
            try:
                page.add_style_tag(content=".msg-overlay-container { display: none !important; }")
            except Exception:
                pass
                
            try:
                page.wait_for_selector(".jobs-search-results-list, div.job-card-container, li.jobs-search-results__list-item", timeout=15000)
            except Exception:
                pass
            
            # Check login
            if "login" in page.url or page.locator("a:has-text('Sign in')").is_visible():
                print("\n" + "!"*60)
                print("ALERT: LinkedIn is NOT logged in. Please log in manually in Microsoft Edge.")
                print("Once logged in, return here and press ENTER.")
                print("!"*60)
                self.play_alert()
                input("[Press ENTER to resume after logging in]")
                page.reload()
                page.wait_for_load_state("domcontentloaded")
                
            # Scroll left pane
            try:
                left_pane = page.locator(".jobs-search-results-list")
                if left_pane.is_visible():
                    for _ in range(4):
                        left_pane.evaluate("element => element.scrollBy(0, 400)")
                        time.sleep(0.5)
                    left_pane.evaluate("element => element.scrollTop = 0")
                    time.sleep(1)
            except Exception:
                pass
                
            job_selectors = [
                ".jobs-search-results__list-item",
                "div.job-card-container",
                "li.jobs-search-results__list-item"
            ]
            
            job_cards = None
            for sel in job_selectors:
                cards = page.locator(sel)
                if cards.count() > 0:
                    job_cards = cards
                    break
                    
            count = job_cards.count() if job_cards else 0
            if count == 0:
                print("No more job cards found on this page. Ending pagination search.")
                break
                
            print(f"Found {count} jobs on page start={start}.")
            stats["found"] += count
            
            for i in range(count):
                try:
                    card = job_cards.nth(i)
                    try:
                        card.scroll_into_view_if_needed(timeout=3000)
                    except Exception:
                        time.sleep(1)
                        try:
                            card.scroll_into_view_if_needed(timeout=3000)
                        except Exception:
                            continue
                    
                    title_elem = card.locator(".job-card-list__title, .job-card-container__link, a.job-card-list__title, a[class*='job-card-list__title']")
                    company_elem = card.locator(".job-card-container__company-name, .job-card-container__primary-description, .artdeco-entity-lockup__subtitle")
                    
                    raw_title = title_elem.first.inner_text().strip() if title_elem.count() > 0 else "Unknown Title"
                    raw_company = company_elem.first.inner_text().strip().split("\n")[0] if company_elem.count() > 0 else "Unknown Company"
                    
                    title = self.sanitize_name(raw_title)
                    company = self.sanitize_name(raw_company)
                    
                    # Duplicate protect check
                    comp_lower = company.strip().lower()
                    title_lower = title.strip().lower()
                    
                    card_text = card.inner_text()
                    if "promoted" in card_text.lower():
                        print(f"Skipping promoted job: {title} at {company}")
                        stats["skipped"] += 1
                        continue
                        
                    # Extract jobId from link if possible
                    job_id = ""
                    try:
                        href = title_elem.first.get_attribute("href")
                        job_id_match = re.search(r'/view/(\d+)', href) or re.search(r'currentJobId=(\d+)', href)
                        if job_id_match:
                            job_id = job_id_match.group(1)
                    except Exception:
                        pass
                        
                    if (comp_lower, title_lower) in self.applied_jobs or (job_id and job_id in self.applied_jobs):
                        print(f"Skipping: Already processed '{title}' at '{company}' (found in duplicate list).")
                        stats["skipped"] += 1
                        continue
                        
                    # Click and extract job details
                    jd_text = ""
                    location = location_query
                    extraction_success = False
                    
                    for attempt in range(1, 4):
                        try:
                            if title_elem.count() > 0:
                                self.safe_click(page, title_elem.first)
                            else:
                                self.safe_click(page, card)
                                
                            desc_elem = page.locator("#job-details, .jobs-description, .jobs-description__content").first
                            desc_elem.wait_for(state="visible", timeout=7000)
                            
                            pane_title_elem = page.locator(".job-details-jobs-unified-top-card__job-title, .jobs-unified-top-card__job-title, h1.t-24, h2.t-24").first
                            pane_title = pane_title_elem.inner_text().strip() if pane_title_elem.count() > 0 else ""
                            pane_title = self.sanitize_name(pane_title)
                            
                            clean_card_title = re.sub(r'[^a-zA-Z0-9]', '', title.lower())
                            clean_pane_title = re.sub(r'[^a-zA-Z0-9]', '', pane_title.lower())
                            
                            if clean_card_title in clean_pane_title or clean_pane_title in clean_card_title or attempt == 3:
                                time.sleep(1)
                                loc_elem = page.locator(".job-details-jobs-unified-top-card__primary-description, .jobs-unified-top-card__bullet, .jobs-unified-top-card__primary-description")
                                location = loc_elem.first.inner_text().strip() if loc_elem.count() > 0 else location_query
                                jd_text = desc_elem.inner_text().strip()
                                if jd_text:
                                    extraction_success = True
                                    break
                            else:
                                time.sleep(1.5)
                        except Exception as e:
                            print(f"Extraction failed on attempt {attempt}: {e}")
                            if attempt == 3:
                                self.log_error("navigation", e, page.url, title, company, page)
                                
                    if not extraction_success or not jd_text:
                        print("Skipping: Could not extract job details after 3 attempts.")
                        stats["skipped"] += 1
                        continue
                        
                    # Matching logic
                    score, explanation, match_ok = self.evaluate_match(title, company, location, jd_text)
                    stats["evaluated"] += 1
                    
                    if not match_ok:
                        print(f"Skipped ({explanation} -> Final Score: {score}%). Below minimum match threshold.")
                        stats["skipped"] += 1
                        self.append_to_csv(company, title, location, score, explanation, "N/A", page.url, "Skipped")
                        self.applied_jobs.add((comp_lower, title_lower))
                        if job_id:
                            self.applied_jobs.add(job_id)
                        continue
                        
                    print(f"Qualified! Match Score: {score}%. ({explanation}) Initiating Easy Apply...")
                    stats["top_jobs"].append({"company": company, "role": title, "score": score})
                    
                    # Easy Apply Click vs External Apply Click Check
                    details_pane = page.locator(".jobs-search__job-details, .jobs-details, #job-details").first
                    apply_btn = details_pane.locator("button.jobs-apply-button:has-text('Easy Apply'), button[aria-label*='Easy Apply'], button:has-text('Easy Apply')").first
                    ext_apply_btn = details_pane.locator("button.jobs-apply-button:not(:has-text('Easy Apply')), a.jobs-apply-button:not(:has-text('Easy Apply')), [class*='jobs-apply-button']:not(:has-text('Easy Apply'))").first
                    
                    if apply_btn.is_visible():
                        self.apply_to_job(page, apply_btn, company, title, score, explanation, location, jd_text, job_id)
                        jobs_processed += 1
                    elif ext_apply_btn.is_visible():
                        self.handle_external_job(page, ext_apply_btn, company, title, score, explanation, jd_text, job_id)
                        jobs_processed += 1
                    else:
                        print("Skipping: No apply button visible (already applied or closed).")
                        self.append_to_csv(company, title, location, score, explanation, "N/A", page.url, "Skipped", "Apply button not visible")
                        stats["skipped"] += 1
                        self.applied_jobs.add((comp_lower, title_lower))
                        if job_id:
                            self.applied_jobs.add(job_id)
                        continue
                    if jobs_processed >= max_jobs:
                        break
                        
                except Exception as e:
                    print(f"Error processing job card {i+1}: {e}")
                    stats["failed"] += 1
                    
            start += 25
            time.sleep(2)

    def apply_to_job(self, page, apply_btn, company, role, score, explanation, location, jd_text, job_id=""):
        modal = None
        for attempt in range(1, 4):
            try:
                print(f"Clicking Easy Apply button (Attempt {attempt}/3)...")
                apply_btn.scroll_into_view_if_needed()
                self.safe_click(page, apply_btn)
                time.sleep(2.5)
                modal = page.locator(".jobs-easy-apply-modal, [class*='easy-apply-modal']").first
                modal.wait_for(state="visible", timeout=7000)
                if modal.is_visible():
                    break
            except Exception as e:
                print(f"Easy Apply open failed on attempt {attempt}: {e}")
                if attempt == 3:
                    self.log_error("apply", e, page.url, role, company, page)
                    stats["failed"] += 1
                    self.append_to_csv(company, role, location, score, explanation, "N/A", page.url, "Failed", f"Failed to open Easy Apply modal: {e}")
                    return

        if not modal or not modal.is_visible():
            stats["failed"] += 1
            self.append_to_csv(company, role, location, score, explanation, "N/A", page.url, "Failed", "Easy Apply modal did not open")
            return

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_company = re.sub(r'[^a-zA-Z0-9_]', '', company.replace(" ", "_"))
        safe_role = re.sub(r'[^a-zA-Z0-9_]', '', role.replace(" ", "_"))
        os.makedirs("screenshots", exist_ok=True)
        opened_screenshot = f"screenshots/easy_apply_opened_{safe_company}_{safe_role}_{timestamp}.png"
        self.capture_safe_screenshot(page, opened_screenshot)

        print("Generating tailored resume...")
        try:
            tailored_pdf_path = tailor_resume.generate_tailored_resume(self.resume_data, jd_text, company, role)
            tailored_pdf_abs = os.path.abspath(tailored_pdf_path)
            stats["resumes_generated"].append(os.path.basename(tailored_pdf_abs))
        except Exception as e:
            print(f"Failed to generate tailored resume: {e}")
            self.log_error("resume", e, page.url, role, company, page)
            try:
                close_btn = modal.locator("button[aria-label*='Dismiss']").first
                if close_btn.is_visible():
                    self.safe_click(page, close_btn)
            except Exception:
                pass
            stats["failed"] += 1
            self.append_to_csv(company, role, location, score, explanation, "N/A", page.url, "Failed", f"Resume generation failed: {e}")
            return

        cl_path_abs = self.generate_cover_letter(company, role)
        
        step_number = 1
        max_steps = 15
        
        while step_number <= max_steps:
            self.check_security_challenge(page)
            
            try:
                self.fill_step_fields(page, tailored_pdf_abs, cl_path_abs)
                
                next_btn = modal.locator("button:has-text('Next'), button[aria-label*='Continue to next step']").first
                review_btn = modal.locator("button:has-text('Review'), button[aria-label*='Review your application']").first
                submit_btn = modal.locator("button:has-text('Submit application'), button[aria-label*='Submit application']").first
                
                if submit_btn.is_visible():
                    print("Reached the final step. Reviewing details...")
                    
                    before_sub_screenshot = f"screenshots/before_submission_{safe_company}_{safe_role}_{timestamp}.png"
                    self.capture_safe_screenshot(page, before_sub_screenshot)
                    
                    review_mode = self.profile.get("review_mode", True)
                    if review_mode:
                        # Queue in SQLite DB
                        db.add_application(
                            job_url=page.url,
                            company=company,
                            role=role,
                            ats_platform="LinkedIn Easy Apply",
                            resume_used=os.path.basename(tailored_pdf_abs),
                            cover_letter_used=os.path.basename(cl_path_abs),
                            status="Pending Review",
                            match_score=score,
                            match_explanation=explanation
                        )
                        
                        print(f"\n============================================================")
                        print(f"SAFETY PAUSE (REVIEW_MODE): Easy Apply application queued.")
                        print(f"Please open http://localhost:5000 in your browser to approve or reject.")
                        print(f"============================================================\n")
                        self.play_alert()
                        
                        approved = False
                        while True:
                            apps = db.get_applications()
                            app = None
                            for a in apps:
                                if a["job_url"] == page.url:
                                    app = a
                                    break
                            if app:
                                status = app["status"]
                                if status == "Approved":
                                    approved = True
                                    break
                                elif status == "Rejected" or status == "Skipped":
                                    break
                            time.sleep(2)
                            
                        if not approved:
                            print("Application cancelled/skipped via dashboard.")
                            close_btn = modal.locator("button[aria-label*='Dismiss']").first
                            if close_btn.is_visible():
                                self.safe_click(page, close_btn)
                                time.sleep(1)
                                confirm_btn = page.locator("button:has-text('Discard')").first
                                if confirm_btn.is_visible():
                                    self.safe_click(page, confirm_btn)
                            stats["needs_review"] += 1
                            db.add_application(page.url, company, role, "LinkedIn Easy Apply", os.path.basename(tailored_pdf_abs), os.path.basename(cl_path_abs), "Skipped", score, explanation)
                            self.append_to_csv(company, role, location, score, explanation, os.path.basename(tailored_pdf_abs), page.url, "Skipped")
                            self.applied_jobs.add((company.strip().lower(), role.strip().lower()))
                            if job_id:
                                self.applied_jobs.add(job_id)
                            return
                    else:
                        db.add_application(
                            job_url=page.url,
                            company=company,
                            role=role,
                            ats_platform="LinkedIn Easy Apply",
                            resume_used=os.path.basename(tailored_pdf_abs),
                            cover_letter_used=os.path.basename(cl_path_abs),
                            status="Submitted",
                            match_score=score,
                            match_explanation=explanation
                        )
                            
                    # Trigger submit
                    self.safe_click(page, submit_btn)
                    time.sleep(3)
                    print("Application submitted successfully!")
                    stats["applied"] += 1
                    self.append_to_csv(company, role, location, score, explanation, os.path.basename(tailored_pdf_abs), page.url, "Submitted")
                    self.applied_jobs.add((company.strip().lower(), role.strip().lower()))
                    if job_id:
                        self.applied_jobs.add(job_id)
                    
                    done_btn = page.locator("button:has-text('Done'), button[aria-label*='Dismiss']").first
                    if done_btn.is_visible():
                        self.safe_click(page, done_btn)
                    return
                        
                elif review_btn.is_visible():
                    self.safe_click(page, review_btn)
                    time.sleep(1.5)
                    step_number += 1
                elif next_btn.is_visible():
                    self.safe_click(page, next_btn)
                    time.sleep(1.5)
                    step_number += 1
                else:
                    print("No navigation button found. Pausing for user manual intervention...")
                    self.play_alert()
                    input("[Interact manually in Edge, resolve errors, then press ENTER here to resume]")
                    step_number += 1
                    
            except Exception as e:
                print(f"Exception handling step {step_number}: {e}")
                self.log_error("apply", e, page.url, role, company, page)
                self.play_alert()
                input("[Resolve any issues in Edge, then press ENTER to retry this step...]")
                step_number += 1
                
        print("Error: Exceeded max steps for Easy Apply modal.")
        stats["failed"] += 1
        self.append_to_csv(company, role, location, score, explanation, os.path.basename(tailored_pdf_abs), page.url, "Failed", "Exceeded max steps")

    def handle_external_job(self, page, ext_apply_btn, company, title, score, explanation, jd_text, job_id=""):
        try:
            print(f"External Apply job detected: '{title}' at '{company}'. Discovering landing page...")
            
            # Click apply and expect a new tab/page to open
            with page.context.expect_page() as new_page_info:
                self.safe_click(page, ext_apply_btn)
            ext_page = new_page_info.value
            ext_page.wait_for_load_state("domcontentloaded")
            time.sleep(3)
            ext_url = ext_page.url
            
            # Detect ATS platform name & confidence
            ats_name, confidence = self.detect_ats_platform(ext_url, ext_page)
            print(f"Detected ATS Platform: {ats_name} (Confidence: {confidence:.2f})")
            
            # Generate premium tailored resume and cover letter
            tailored_resume_path = tailor_resume.generate_tailored_resume(self.resume_data, jd_text, company, title)
            tailored_cover_letter_path = tailor_resume.generate_tailored_cover_letter(self.resume_data, jd_text, company, title)
            
            # Record details to external_jobs.csv
            self.append_to_external_csv(company, title, ext_url, ats_name, score)
            
            # Queue in applications.db with status 'Pending Review'
            db.add_application(
                job_url=ext_url,
                company=company,
                role=title,
                ats_platform=ats_name,
                resume_used=os.path.basename(tailored_resume_path),
                cover_letter_used=os.path.basename(tailored_cover_letter_path),
                status="Pending Review",
                match_score=score,
                match_explanation=explanation
            )
            
            self.applied_jobs.add((company.strip().lower(), title.strip().lower()))
            if job_id:
                self.applied_jobs.add(job_id)
            self.write_daily_report()
            
            # Auto-submit if review mode is disabled
            review_mode = self.profile.get("review_mode", True)
            if not review_mode and ats_name.lower() in ats_modules:
                print(f"Fully Automated Mode: Autofilling and submitting {ats_name} application...")
                ats_modules[ats_name.lower()].apply(
                    page=ext_page,
                    job_details={"title": title, "company": company, "url": ext_url},
                    candidate_profile=self.profile,
                    resume_pdf_path=tailored_resume_path,
                    cover_letter_pdf_path=tailored_cover_letter_path
                )
                db.add_application(
                    job_url=ext_url,
                    company=company,
                    role=title,
                    ats_platform=ats_name,
                    resume_used=os.path.basename(tailored_resume_path),
                    cover_letter_used=os.path.basename(tailored_cover_letter_path),
                    status="Submitted",
                    match_score=score,
                    match_explanation=explanation
                )
            else:
                if review_mode:
                    self.wait_for_dashboard_approval(
                        page=ext_page,
                        url=ext_url,
                        company=company,
                        role=title,
                        score=score,
                        explanation=explanation,
                        ats_name=ats_name,
                        tailored_resume_path=tailored_resume_path,
                        tailored_cover_letter_path=tailored_cover_letter_path
                    )
            
            ext_page.close()
        except Exception as e:
            print(f"Failed handling external apply: {e}")
            self.log_error("external_apply", e, page.url, title, company, page)

    def detect_ats_platform(self, url, page):
        url_lower = url.lower()
        ats_domains = {
            "myworkdayjobs.com": "Workday",
            "greenhouse.io": "Greenhouse",
            "lever.co": "Lever",
            "oraclecloud.com": "Oracle",
            "successfactors.com": "SuccessFactors",
            "icims.com": "iCIMS",
            "smartrecruiters.com": "SmartRecruiters",
            "taleo.net": "Taleo",
            "ashbyhq.com": "Ashby",
            "jobvite.com": "Jobvite"
        }
        for domain, name in ats_domains.items():
            if domain in url_lower:
                return name, 1.0
                
        try:
            html = page.content().lower()
            if "workday" in html: return "Workday", 0.8
            if "greenhouse" in html: return "Greenhouse", 0.8
            if "lever" in html: return "Lever", 0.8
            if "successfactors" in html: return "SuccessFactors", 0.8
            if "icims" in html: return "iCIMS", 0.8
            if "smartrecruiters" in html: return "SmartRecruiters", 0.8
            if "taleo" in html: return "Taleo", 0.8
            if "ashby" in html: return "Ashby", 0.8
            if "jobvite" in html: return "Jobvite", 0.8
        except Exception:
            pass
            
        return "Unknown", 0.0

    def append_to_external_csv(self, company, role, url, ats, score):
        reports_dir = os.path.join("output", "reports")
        os.makedirs(reports_dir, exist_ok=True)
        ext_csv_path = os.path.join(reports_dir, "external_jobs.csv")
        file_exists = os.path.exists(ext_csv_path)
        with open(ext_csv_path, mode='a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["Date", "Company", "Job Title", "URL", "ATS Platform", "Match Score"])
            date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            writer.writerow([date_str, company, role, url, ats, f"{score}%"])

    def wait_for_dashboard_approval(self, page, url, company, role, score, explanation, ats_name, tailored_resume_path, tailored_cover_letter_path):
        print(f"\n============================================================")
        print(f"SAFETY PAUSE (REVIEW_MODE): Queueing '{role}' at '{company}' in Dashboard.")
        print(f"Please open http://localhost:5000 in your browser to approve or reject.")
        print(f"============================================================\n")
        self.play_alert()
        
        while True:
            apps = db.get_applications()
            app = None
            for a in apps:
                if a["job_url"] == url:
                    app = a
                    break
            
            if app:
                status = app["status"]
                if status == "Approved":
                    print("Dashboard Approved! Autofilling external application fields...")
                    
                    if ats_name.lower() in ats_modules:
                        try:
                            ats_modules[ats_name.lower()].apply(
                                page=page,
                                job_details={"title": role, "company": company, "url": url},
                                candidate_profile=self.profile,
                                resume_pdf_path=tailored_resume_path,
                                cover_letter_pdf_path=tailored_cover_letter_path
                            )
                        except Exception as apply_err:
                            print(f"ATS application autofill failed: {apply_err}")
                            
                    print("Form autofill complete. Please verify and submit in the Edge browser window.")
                    self.play_alert()
                    input("[Submit application in browser, then press ENTER here to record as Submitted]")
                    db.add_application(url, company, role, ats_name, os.path.basename(tailored_resume_path), os.path.basename(tailored_cover_letter_path), "Submitted", score, explanation)
                    self.append_to_csv(company, role, "External", score, explanation, os.path.basename(tailored_resume_path), url, "Submitted")
                    break
                    
                elif status == "Rejected" or status == "Skipped":
                    print("Dashboard Cancelled/Skipped. Skipping external job.")
                    db.add_application(url, company, role, ats_name, os.path.basename(tailored_resume_path), os.path.basename(tailored_cover_letter_path), "Skipped", score, explanation)
                    self.append_to_csv(company, role, "External", score, explanation, os.path.basename(tailored_resume_path), url, "Skipped")
                    break
                    
            time.sleep(2)

    def fill_step_fields(self, page, resume_path, cl_path):
        modal = page.locator(".jobs-easy-apply-modal, [class*='easy-apply-modal']").first
        
        # 1. Upload Resume
        resume_inputs = modal.locator("input[type='file'][id*='resume'], input[type='file'][accept*='pdf']")
        if resume_inputs.count() > 0:
            for k in range(resume_inputs.count()):
                inp = resume_inputs.nth(k)
                if inp.is_visible():
                    for attempt in range(1, 4):
                        try:
                            print(f"Uploading tailored resume (Attempt {attempt}/3): {os.path.basename(resume_path)}")
                            inp.set_input_files(resume_path)
                            time.sleep(1.5)
                            break
                        except Exception as e:
                            print(f"Resume upload failed: {e}")
                            if attempt == 3:
                                raise e
                            time.sleep(2)

        # 2. Upload Cover Letter
        cl_inputs = modal.locator("input[type='file'][id*='cover-letter'], input[type='file'][id*='coverLetter']")
        if cl_inputs.count() > 0:
            for k in range(cl_inputs.count()):
                inp = cl_inputs.nth(k)
                if inp.is_visible():
                    for attempt in range(1, 4):
                        try:
                            print(f"Uploading customized cover letter (Attempt {attempt}/3): {os.path.basename(cl_path)}")
                            inp.set_input_files(cl_path)
                            time.sleep(1.5)
                            break
                        except Exception as e:
                            print(f"Cover letter upload failed: {e}")
                            if attempt == 3:
                                raise e
                            time.sleep(2)

        # 3. Handle Radio Questions
        sections = modal.locator("fieldset")
        for s in range(sections.count()):
            sec = sections.nth(s)
            legend = sec.locator("legend").first
            if legend.is_visible():
                q_text = legend.inner_text().strip().lower()
                response = None
                
                # Check relocation / work auth profile parameters
                if "work authorization" in q_text or "authorized to work" in q_text or "legally authorized" in q_text:
                    response = "yes" if self.profile.get("work_authorization") else None
                elif "require sponsorship" in q_text or "require visa" in q_text or "sponsorship" in q_text:
                    response = "no" # Default assumption
                elif "willing to relocate" in q_text:
                    response = "yes" if self.profile.get("willing_to_relocate") else "no"
                elif "willing to travel" in q_text:
                    response = "yes"
                elif "remote" in q_text or "preferred work setup" in q_text:
                    response = "yes" if self.profile.get("remote_work") else None
                elif "notice period" in q_text or "salary" in q_text or "ctc" in q_text:
                    self.ask_user_for_field(page, legend.inner_text().strip())
                    continue
                
                if response:
                    radios = sec.locator("input[type='radio']")
                    radio_clicked = False
                    for r_idx in range(radios.count()):
                        r = radios.nth(r_idx)
                        r_id = r.get_attribute("id")
                        r_val = r.get_attribute("value")
                        r_label_text = ""
                        if r_id:
                            r_lbl = sec.locator(f"label[for='{r_id}']")
                            if r_lbl.count() > 0:
                                r_label_text = r_lbl.first.inner_text().strip().lower()
                        
                        match_yes = response == "yes" and (r_val == "Yes" or r_val == "yes" or "yes" in r_label_text)
                        match_no = response == "no" and (r_val == "No" or r_val == "no" or "no" in r_label_text)
                        if match_yes or match_no:
                            r.click()
                            radio_clicked = True
                            break
                    if not radio_clicked:
                        fallback = sec.locator(f"input[type='radio'][value='{response}'], input[type='radio'][id*='{response}'], label:has-text('{response.capitalize()}')").first
                        if fallback.is_visible():
                            fallback.click()

        # 4. Handle Text Inputs
        inputs = modal.locator("input[type='text'], input[type='number'], textarea")
        for i in range(inputs.count()):
            inp = inputs.nth(i)
            if not inp.is_visible():
                continue
                
            label_text = ""
            inp_id = inp.get_attribute("id")
            if inp_id:
                lbl = modal.locator(f"label[for='{inp_id}']")
                if lbl.count() > 0:
                    label_text = lbl.first.inner_text().strip()
            
            if not label_text:
                try:
                    label_text = inp.evaluate("el => { const lbl = el.closest('div').querySelector('label'); return lbl ? lbl.innerText : ''; }")
                except Exception:
                    pass
            
            label_lower = label_text.lower()
            if not label_lower:
                continue
                
            val = inp.input_value()
            if val and "experience" not in label_lower and "location" not in label_lower and "city" not in label_lower:
                continue

            # Dynamically map resume values
            if "first name" in label_lower:
                self.fill_text_field(modal, inp, self.resume_data["personal_info"]["name"].split()[0])
            elif "last name" in label_lower:
                last_name = self.resume_data["personal_info"]["name"].split()[-1] if len(self.resume_data["personal_info"]["name"].split()) > 1 else ""
                self.fill_text_field(modal, inp, last_name)
            elif "phone" in label_lower or "mobile" in label_lower:
                self.fill_text_field(modal, inp, self.resume_data["personal_info"]["phone"])
            elif "notice period" in label_lower or "notice" in label_lower:
                ans = question_engine.answer_question(label_text, self.profile, self.resume_data, self.exp_years)
                self.fill_text_field(modal, inp, ans)
            elif "salary" in label_lower or "ctc" in label_lower or "compensation" in label_lower:
                ans = question_engine.answer_question(label_text, self.profile, self.resume_data, self.exp_years)
                self.fill_text_field(modal, inp, ans)
            elif "location" in label_lower or "city" in label_lower or "address" in label_lower:
                self.fill_text_field(modal, inp, self.resume_data["personal_info"]["location"].split(",")[0])
            elif "experience" in label_lower or "years of" in label_lower:
                skill_found = None
                for cat, sk_list in self.resume_data["skills"].items():
                    if cat == "Soft Skills":
                        continue
                    for sk in sk_list:
                        clean_sk = sk.replace("(Basic)", "").replace("(Monitoring)", "").strip().lower()
                        if clean_sk in label_lower:
                            skill_found = sk
                            break
                    if skill_found:
                        break
                
                if skill_found:
                    self.fill_text_field(modal, inp, str(self.exp_years_down))
                    print(f"Answered: '{label_text}' with {self.exp_years_down} years (based on {skill_found})")
                else:
                    if any(x in label_lower for x in ["total", "overall", "work", "professional", "management", "active"]):
                        self.fill_text_field(modal, inp, str(self.exp_years_down))
                    else:
                        self.fill_text_field(modal, inp, "0")
            elif "employer" in label_lower or "company" in label_lower:
                current_company = self.resume_data["experience"][0]["company"] if self.resume_data["experience"] else ""
                self.fill_text_field(modal, inp, current_company)
            elif "role" in label_lower or "title" in label_lower:
                current_role = self.resume_data["experience"][0]["role"] if self.resume_data["experience"] else ""
                clean_role = re.split(r'[-–—:]', current_role)[0].strip()
                self.fill_text_field(modal, inp, clean_role)
            else:
                ans = question_engine.answer_question(label_text, self.profile, self.resume_data, self.exp_years)
                self.fill_text_field(modal, inp, ans)

        # 5. Handle Select Dropdowns
        selects = modal.locator("select")
        for i in range(selects.count()):
            sel = selects.nth(i)
            if not sel.is_visible():
                continue
            
            label_text = ""
            sel_id = sel.get_attribute("id")
            if sel_id:
                lbl = modal.locator(f"label[for='{sel_id}']")
                if lbl.count() > 0:
                    label_text = lbl.first.inner_text().strip()
            
            if not label_text:
                try:
                    label_text = sel.evaluate("el => { const lbl = el.closest('div').querySelector('label'); return lbl ? lbl.innerText : ''; }")
                except Exception:
                    pass
                    
            label_lower = label_text.lower()
            
            try:
                val = sel.input_value()
                if val and val.lower() not in ["", "select", "choose"]:
                    selected_text = sel.evaluate("el => el.options[el.selectedIndex].text").strip().lower()
                    if selected_text and not any(p in selected_text for p in ["select", "choose", "placeholder"]):
                        continue
            except Exception:
                pass
            
            try:
                options = sel.locator("option")
                opt_values = [options.nth(o).get_attribute("value") for o in range(options.count())]
                opt_texts = [options.nth(o).inner_text().strip().lower() for o in range(options.count())]
                
                selected_val = None
                if "work authorization" in label_lower or "authorized to work" in label_lower or "legally authorized" in label_lower:
                    for v, txt in zip(opt_values, opt_texts):
                        if "yes" in txt:
                            selected_val = v
                            break
                elif "require sponsorship" in label_lower or "will you now or in the future require" in label_lower:
                    for v, txt in zip(opt_values, opt_texts):
                        if "no" in txt:
                            selected_val = v
                            break
                
                if selected_val:
                    sel.select_option(value=selected_val)
                else:
                    ans = question_engine.answer_question(label_text, self.profile, self.resume_data, self.exp_years)
                    matched_opt = None
                    for v, txt in zip(opt_values, opt_texts):
                        if ans.lower() in txt.lower() or txt.lower() in ans.lower():
                            matched_opt = v
                            break
                    if matched_opt:
                        sel.select_option(value=matched_opt)
                    else:
                        if len(opt_values) > 1:
                            sel.select_option(value=opt_values[1])
            except Exception as e:
                print(f"Failed to handle select dropdown: {e}")

        # 6. Handle Checkboxes
        checkboxes = modal.locator("input[type='checkbox']")
        for i in range(checkboxes.count()):
            chk = checkboxes.nth(i)
            if not chk.is_checked():
                try:
                    try:
                        chk.check(timeout=2000)
                    except Exception:
                        chk.evaluate("el => el.click()")
                except Exception as e:
                    print(f"Could not check checkbox: {e}")

    def ask_user_for_field(self, page, label_text, element=None):
        print("\n" + "!"*60)
        print(f"ALERT: User input required for field: '{label_text}'")
        print("Please answer in the terminal or fill it directly in the Edge browser window.")
        print("!"*60)
        self.play_alert()
        
        user_val = input(f"Provide value for '{label_text}' (or press ENTER if filled in browser): ").strip()
        if user_val and element:
            try:
                tag_name = element.evaluate("el => el.tagName.toLowerCase()")
                if tag_name == "select":
                    try:
                        element.select_option(label=user_val, timeout=1000)
                    except Exception:
                        element.select_option(value=user_val, timeout=1000)
                else:
                    element.fill(user_val)
            except Exception as e:
                print(f"Could not fill field: {e}")

def log_stats():
    print("\n" + "="*50)
    print("SESSION REPORT")
    print("="*50)
    print(f"Total Jobs Found:            {stats['found']}")
    print(f"Total Jobs Evaluated:        {stats['evaluated']}")
    print(f"Total Jobs Applied:          {stats['applied']}")
    print(f"Total Jobs Skipped:          {stats['skipped']}")
    print(f"Total Jobs Requiring Review: {stats['needs_review']}")
    print(f"Failed Applications:         {stats['failed']}")
    print("\nGenerated Resume Files:")
    for res in stats["resumes_generated"]:
        print(f" - {res}")
    print("\nTop 10 Highest Match Jobs:")
    sorted_top = sorted(stats["top_jobs"], key=lambda x: x["score"], reverse=True)[:10]
    for job in sorted_top:
        print(f" - {job['company']} | {job['role']} | Match: {job['score']}%")
    print("="*50 + "\n")

if __name__ == "__main__":
    agent = JobAppAgent()
    agent.run()
