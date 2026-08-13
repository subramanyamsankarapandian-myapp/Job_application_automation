import sys
import os

def get_project_root():
    if getattr(sys, 'frozen', False):
        mei_pass = getattr(sys, '_MEIPASS', None)
        if mei_pass:
            internal_dir = os.path.join(mei_pass, "_internal")
            if os.path.exists(internal_dir):
                return internal_dir
            return mei_pass
        return os.path.dirname(sys.executable)
    else:
        current = os.path.abspath(__file__)
        while True:
            parent = os.path.dirname(current)
            if parent == current:
                break
            if os.path.exists(os.path.join(parent, "engine")) and os.path.exists(os.path.join(parent, "storage")):
                return parent
            current = parent
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

root_dir = get_project_root()
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)
for folder in ['engine', 'shared', 'database', 'desktop', 'tests', 'scripts']:
    f_path = os.path.join(root_dir, folder)
    if f_path not in sys.path:
        sys.path.insert(0, f_path)

import os
import sys
import csv
import re
import asyncio
import datetime
import socket
import winsound
import json
import random
import importlib
import logging
from playwright.async_api import async_playwright, Page, Locator
import tailor_resume
import resume_parser
import db
import question_engine
import engine.ats.generic_filler as generic_filler
import browser_manager
from errors import (
    LinkedInError,
    EasyApplyError,
    ExternalApplyError,
    ResumeError,
    UploadError
)

# Set up logging directories and custom loggers
os.makedirs("storage/logs", exist_ok=True)

# Standard logging configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("storage/logs/application.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger("platform")

def log_error_to_file(log_type, exception, url, title, company):
    log_path = "storage/logs/errors.log"
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    msg = f"{timestamp} - ERROR - Type: {log_type} - Msg: {exception} - Job: {title} at {company} - URL: {url}\n"
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(msg)
    except Exception as e:
        print(f"Failed writing to errors.log: {e}")
# Dynamic loading of ATS automation handlers
ats_modules = {}
for p in ['workday', 'greenhouse', 'lever', 'oracle', 'successfactors', 'icims', 'smartrecruiters', 'taleo', 'ashby', 'jobvite', 'bamboohr', 'recruitee', 'generic']:
    try:
        ats_modules[p] = importlib.import_module(f"engine.ats.{p}")
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.warning(f"Could not import ATS module {p}: {e}")
        raise e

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

class JobAppAgent:
    def __init__(self):
        self.config_path = "storage/config.json"
        self.profile_path = "storage/input/profile.json"
        self.csv_path = "storage/applications.csv"
        
        # Load configs
        self.config = self.load_json_file(self.config_path)
        self.profile = self.load_json_file(self.profile_path)
        
        # Load resume data
        resume_pdf_path = "storage/input/resume.pdf"
        resume_data_path = "storage/input/resume_data.json"
        
        # Pre-parse resume if JSON doesn't exist
        if not os.path.exists(resume_data_path) and os.path.exists(resume_pdf_path):
            print("Resume JSON not found. Running parser...")
            try:
                resume_parser.parse_resume(resume_pdf_path)
            except Exception as e:
                import traceback
                traceback.print_exc()
                print(f"Warning: Automatic resume parsing failed: {e}")
                raise e
                
        self.resume_data = self.load_json_file(resume_data_path)
        
        # Merge personal_info from resume_data into self.profile if not present
        if self.resume_data and "personal_info" in self.resume_data:
            if "personal_info" not in self.profile:
                self.profile["personal_info"] = self.resume_data["personal_info"]
        
        # Calculate dynamic experience
        if self.resume_data and "experience" in self.resume_data:
            self.exp_years, self.exp_months, self.exp_years_down = resume_parser.calculate_experience_duration(self.resume_data["experience"])
        else:
            self.exp_years, self.exp_months, self.exp_years_down = 4.0, 0, 4
            
        self.applied_jobs = set()
        self.load_applied_jobs()

    def start_dashboard(self):
        try:
            import subprocess
            logger.info("Automatically launching C&C Dashboard server on http://localhost:5000...")
            self.dashboard_process = subprocess.Popen(
                [sys.executable, "dashboard.py"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.warning(f"Could not automatically launch dashboard: {e}")
            raise e

    def stop_dashboard(self):
        try:
            if hasattr(self, "dashboard_process") and self.dashboard_process:
                logger.info("Terminating Dashboard server...")
                self.dashboard_process.terminate()
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise e

    def load_json_file(self, path):
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                import traceback
                traceback.print_exc()
                logger.error(f"Error reading JSON file {path}: {e}")
                raise e
        return {}

    def load_applied_jobs(self):
        db.init_db()
        
        # Load from CSV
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
                                    job_id_match = re.search(r'currentJobId=(\d+)', url)
                                    if job_id_match:
                                        self.applied_jobs.add(job_id_match.group(1))
            except Exception as e:
                import traceback
                traceback.print_exc()
                logger.warning(f"Could not read {self.csv_path} for duplicate protection: {e}")
                raise e

        # Load from SQLite
        try:
            apps = db.get_applications()
            for app in apps:
                comp = app["company"].strip().lower()
                role = app["job_title"].strip().lower()
                url = app["application_url"].strip().lower()
                status = app["status"].lower()
                job_id = app["job_id"]
                if status in ['success', 'manual_required', 'submitted', 'applied', 'pending review', 'needs review', 'approved']:
                    self.applied_jobs.add((comp, role))
                    if job_id:
                        self.applied_jobs.add(str(job_id))
                    job_id_match = re.search(r'currentjobid=(\d+)', url) or re.search(r'/view/(\d+)', url)
                    if job_id_match:
                        self.applied_jobs.add(job_id_match.group(1))
                    self.applied_jobs.add(url)
            logger.info(f"Loaded duplicate protection database. Total entries: {len(self.applied_jobs)}")
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.warning(f"Could not read from SQLite DB for duplicate protection: {e}")
            raise e

    def append_to_csv(self, company, role, location, score, explanation, resume_ver, url, status, failure_reason="N/A"):
        file_exists = os.path.exists(self.csv_path)
        try:
            with open(self.csv_path, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(["Date", "Company", "Role", "Location", "Match Score", "Match Explanation", "Resume File", "Application URL", "Status", "Failure Reason"])
                date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                writer.writerow([date_str, company, role, location, f"{score}%", explanation, resume_ver, url, status, failure_reason])
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.error(f"Error appending to CSV: {e}")
            raise e

    def generate_daily_html_report(self):
        try:
            reports_dir = os.path.join("output", "reports")
            os.makedirs(reports_dir, exist_ok=True)
            report_path = os.path.join(reports_dir, "daily_report.html")
            
            stats_data = db.get_dashboard_stats()
            top_skills = db.get_top_skills_applied()
            
            recent_apps = db.get_applications()[:15]
            
            # Formulate recent apps HTML rows
            recent_rows = ""
            for app in recent_apps:
                badge_class = "badge-success" if app['status'] == 'SUCCESS' else ("badge-warning" if app['status'] == 'MANUAL_REQUIRED' else "badge-danger")
                recent_rows += f"""
                <tr>
                    <td>{app['date']}</td>
                    <td>{app['company']}</td>
                    <td>{app['job_title']}</td>
                    <td><span class="badge {badge_class}">{app['status']}</span></td>
                    <td>{app['match_score']}%</td>
                    <td><a href="{app['application_url']}" target="_blank" class="link">Link</a></td>
                </tr>
                """
                
            skills_list = ""
            for item in top_skills:
                skills_list += f"<li>{item['skill']}: {item['count']} times</li>"
                
            companies_list = ""
            for item in stats_data.get('companies', [])[:10]:
                companies_list += f"<li>{item['company']}: {item['cnt']} times</li>"
                
            errors_list = []
            if os.path.exists("storage/logs/errors.log"):
                try:
                    with open("storage/logs/errors.log", "r", encoding="utf-8") as f:
                        errors_list = [line.strip() for line in f.readlines() if line.strip()][-10:]
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    raise e
            
            errors_html = ""
            if errors_list:
                errors_html = "<h2>Recent Failure/Error Logs</h2><ul class='errors-list'>"
                for err in errors_list:
                    errors_html += f"<li>{err}</li>"
                errors_html += "</ul>"
            else:
                errors_html = "<h2>Recent Failure/Error Logs</h2><p style='color:#9ca3af;'>No error logs recorded.</p>"
                
            html_content = f"""<!DOCTYPE html>
            <html lang="en">
            <head>
                <meta charset="UTF-8">
                <title>Daily Job Acquisition Report</title>
                <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">
                <style>
                    body {{
                        background-color: #0b0f19;
                        color: #f3f4f6;
                        font-family: 'Outfit', sans-serif;
                        padding: 30px;
                        margin: 0;
                    }}
                    .container {{
                        max-width: 1100px;
                        margin: 0 auto;
                    }}
                    h1 {{
                        font-size: 2.2rem;
                        background: linear-gradient(to right, #a5b4fc, #818cf8, #34d399);
                        -webkit-background-clip: text;
                        -webkit-text-fill-color: transparent;
                        margin-bottom: 30px;
                    }}
                    h2 {{
                        color: #a5b4fc;
                        margin-top: 30px;
                        border-bottom: 1px solid rgba(255,255,255,0.08);
                        padding-bottom: 8px;
                    }}
                    .grid {{
                        display: grid;
                        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
                        gap: 15px;
                        margin-bottom: 30px;
                    }}
                    .card {{
                        background: rgba(22, 30, 49, 0.7);
                        border: 1px solid rgba(255, 255, 255, 0.08);
                        border-radius: 12px;
                        padding: 15px;
                        text-align: center;
                    }}
                    .card-val {{
                        font-size: 1.8rem;
                        font-weight: 700;
                        margin-bottom: 5px;
                    }}
                    .card-lbl {{
                        color: #9ca3af;
                        font-size: 0.8rem;
                        text-transform: uppercase;
                        letter-spacing: 1px;
                    }}
                    .two-col {{
                        display: grid;
                        grid-template-columns: 1fr 1fr;
                        gap: 20px;
                    }}
                    ul {{
                        padding-left: 20px;
                        color: #d1d5db;
                    }}
                    li {{
                        margin-bottom: 8px;
                    }}
                    .errors-list {{
                        background: rgba(239, 68, 68, 0.05);
                        border: 1px solid rgba(239, 68, 68, 0.15);
                        border-radius: 8px;
                        padding: 15px 15px 15px 35px;
                        color: #fca5a5;
                        font-family: monospace;
                        font-size: 0.9rem;
                    }}
                    table {{
                        width: 100%;
                        border-collapse: collapse;
                        margin-top: 20px;
                        background: rgba(22, 30, 49, 0.4);
                        border-radius: 12px;
                        overflow: hidden;
                    }}
                    th, td {{
                        padding: 15px;
                        text-align: left;
                        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
                    }}
                    th {{
                        background: rgba(79, 70, 229, 0.15);
                        color: #e5e7eb;
                    }}
                    .badge {{
                        padding: 4px 10px;
                        border-radius: 12px;
                        font-size: 0.8rem;
                        font-weight: 600;
                    }}
                    .badge-success {{ background: rgba(16, 185, 129, 0.2); color: #10b981; }}
                    .badge-warning {{ background: rgba(245, 158, 11, 0.2); color: #f59e0b; }}
                    .badge-danger {{ background: rgba(239, 68, 68, 0.2); color: #ef4444; }}
                    .link {{ color: #818cf8; text-decoration: none; }}
                    .link:hover {{ text-decoration: underline; }}
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>Daily Job Acquisition Metrics Report</h1>
                    
                    <div class="grid">
                        <div class="card">
                            <div class="card-val">{stats_data['today']}</div>
                            <div class="card-lbl">Applied Today</div>
                        </div>
                        <div class="card">
                            <div class="card-val">{stats_data['week']}</div>
                            <div class="card-lbl">This Week</div>
                        </div>
                        <div class="card">
                            <div class="card-val">{stats_data['month']}</div>
                            <div class="card-lbl">This Month</div>
                        </div>
                        <div class="card">
                            <div class="card-val">{stats_data['success_count']}</div>
                            <div class="card-lbl">Success Count</div>
                        </div>
                        <div class="card">
                            <div class="card-val">{stats_data['failed_count']}</div>
                            <div class="card-lbl">Failed Count</div>
                        </div>
                        <div class="card">
                            <div class="card-val">{stats_data['success_rate']}%</div>
                            <div class="card-lbl">Success Rate</div>
                        </div>
                        <div class="card">
                            <div class="card-val">{stats_data['avg_score']}%</div>
                            <div class="card-lbl">Avg Match Score</div>
                        </div>
                    </div>
                    
                    <div class="grid">
                        <div class="card" style="border-left: 4px solid #10b981;">
                            <div class="card-val">{stats_data.get('easy_count', 0)}</div>
                            <div class="card-lbl">Easy Apply Count</div>
                        </div>
                        <div class="card" style="border-left: 4px solid #818cf8;">
                            <div class="card-val">{stats_data.get('external_count', 0)}</div>
                            <div class="card-lbl">External Apply Count</div>
                        </div>
                        <div class="card" style="border-left: 4px solid #f59e0b;">
                            <div class="card-val">{stats_data.get('pending_count', 0)}</div>
                            <div class="card-lbl">Manual Review Queue</div>
                        </div>
                        <div class="card" style="border-left: 4px solid #9ca3af;">
                            <div class="card-val">{stats_data.get('duplicate_count', 0)}</div>
                            <div class="card-lbl">Duplicates Skipped</div>
                        </div>
                    </div>
                    
                    <div class="two-col">
                        <div>
                            <h2>Top Matched Skills</h2>
                            <ul>{skills_list if skills_list else "<li>No skills data.</li>"}</ul>
                        </div>
                        <div>
                            <h2>Top Target Companies</h2>
                            <ul>{companies_list if companies_list else "<li>No company data.</li>"}</ul>
                        </div>
                    </div>
                    
                    {errors_html}
                    
                    <h2>Recent Attempt Details</h2>
                    <table>
                        <thead>
                            <tr>
                                <th>Date</th>
                                <th>Company</th>
                                <th>Role</th>
                                <th>Status</th>
                                <th>Match Score</th>
                                <th>Link</th>
                            </tr>
                        </thead>
                        <tbody>
                            {recent_rows if recent_rows else "<tr><td colspan='6'>No application attempts found.</td></tr>"}
                        </tbody>
                    </table>
                </div>
            </body>
            </html>
            """
            with open(report_path, "w", encoding="utf-8") as f:
                f.write(html_content)
            try:
                with open("daily_report.html", "w", encoding="utf-8") as f:
                    f.write(html_content)
            except Exception as e:
                import traceback
                traceback.print_exc()
                raise e
            logger.info("Automatically generated html daily report successfully.")
        except Exception as e:
            logger.error(f"Error creating HTML daily report: {e}")

    async def capture_safe_screenshot(self, page, event_name):
        try:
            timestamp = datetime.datetime.now().strftime("%H%M%S")
            date_dir = datetime.date.today().isoformat()
            target_dir = os.path.join("screenshots", date_dir)
            os.makedirs(target_dir, exist_ok=True)
            screenshot_path = os.path.join(target_dir, f"{timestamp}_{event_name}.png")
            
            # Simple styles to avoid font issues
            try:
                await page.evaluate("() => { const s = document.createElement('style'); s.innerText = '* { font-family: Arial, sans-serif !important; }'; document.head.appendChild(s); }")
            except Exception as e:
                import traceback
                traceback.print_exc()
                raise e
                
            await page.screenshot(path=screenshot_path, timeout=5000)
            logger.info(f"Captured screenshot: {screenshot_path}")
            
            # Save corresponding HTML snapshot
            try:
                html_path = screenshot_path.replace(".png", ".html")
                html_content = await page.content()
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(html_content)
                logger.info(f"Captured HTML snapshot: {html_path}")
            except Exception as html_err:
                logger.warning(f"Failed to capture HTML snapshot: {html_err}")
                
            return screenshot_path
        except Exception as e:
            logger.warning(f"Failed to capture safe screenshot: {e}")
            return ""

    async def ensure_page_active(self, page):
        return await browser_manager.ensure_page_active(self, page)

    async def random_mouse_movement(self, page):
        try:
            x = random.randint(100, 800)
            y = random.randint(100, 600)
            await page.mouse.move(x, y, steps=10)
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise e

    async def handle_linkedin_overlays(self, page):
        return await browser_manager.handle_linkedin_overlays(self, page)


    async def safe_click(self, page, locator, timeout=5000, handle_overlays=True):
        # 0. Ensure page is active and recover if closed
        active_page = await self.ensure_page_active(page)
        if not active_page:
            logger.error("safe_click: No active page available.")
            return False
        page = active_page

        # Apply anti-detection random delays before click
        await asyncio.sleep(random.uniform(0.5, 1.2))
        await self.random_mouse_movement(page)
        
        for attempt in range(1, 4):
            # 1. Look for and clear modal overlays first
            if handle_overlays:
                await self.handle_linkedin_overlays(page)
            
            try:
                # 2. Wait for element to be visible and enabled
                await locator.wait_for(state="visible", timeout=timeout)
                if not await locator.is_enabled():
                    await page.wait_for_timeout(1000)
                    continue
                    
                # 3. Scroll into view to mimic human
                await locator.scroll_into_view_if_needed(timeout=3000)
                
                # 4. Standard click
                await locator.click(timeout=timeout)
                logger.info("safe_click: Standard click strategy succeeded.")
                return True
            except Exception as e:
                logger.info(f"Standard click failed (attempt {attempt}/3): {e}. Retrying fallbacks...")
                
                # Capture screenshot when blocked
                await self.capture_safe_screenshot(page, f"blocked_click_attempt_{attempt}")
                
                # Force click fallback
                try:
                    await locator.click(force=True, timeout=2000)
                    logger.info("safe_click: Force click strategy succeeded.")
                    return True
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    raise e
                    
                # JS click fallback
                try:
                    await locator.evaluate("el => el.click()")
                    logger.info("safe_click: JS click strategy succeeded.")
                    return True
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    raise e
                    
                await page.wait_for_timeout(1000)
                
        return False

    async def fill_text_field(self, modal, inp, value):
        try:
            page = inp.page
            click_success = await self.safe_click(page, inp, timeout=3000, handle_overlays=True)
            if not click_success:
                try:
                    await inp.click(timeout=1000)
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    raise e
            # Clear previous value
            await inp.fill("")
            # Type character by character with random human-like delays
            await inp.press_sequentially(str(value), delay=random.uniform(50, 150))
            
            # Autocomplete / Typeahead suggestion checking
            is_autocomplete = False
            role_attr = await inp.get_attribute("role") or ""
            autocomplete_attr = await inp.get_attribute("aria-autocomplete") or ""
            id_attr = (await inp.get_attribute("id") or "").lower()
            name_attr = (await inp.get_attribute("name") or "").lower()
            
            if (role_attr == "combobox" or 
                autocomplete_attr in ["list", "both"] or 
                any(k in id_attr or k in name_attr for k in ["city", "location", "state", "country", "company", "school", "university", "degree", "discipline"])):
                is_autocomplete = True
                
            if is_autocomplete:
                logger.info(f"Detected autocomplete field (id={id_attr}, name={name_attr}). Waiting for suggestions...")
                suggestion_selectors = [
                    ".search-typeahead-v2__hit",
                    ".search-typeahead-v2__hit--autocomplete",
                    "[role='listbox'] [role='option']",
                    "[role='listbox'] li",
                    "[class*='typeahead-v2__hit']",
                    ".basic-typeahead__triggered-content li",
                    ".typeahead-item"
                ]
                
                suggestion_item = None
                for sel in suggestion_selectors:
                    items = page.locator(sel)
                    try:
                        # Wait briefly for first item to be visible
                        await items.first.wait_for(state="visible", timeout=1500)
                        if await items.first.is_visible():
                            suggestion_item = items.first
                            break
                    except Exception as e:
                        import traceback
                        traceback.print_exc()
                        raise e
                
                if suggestion_item:
                    logger.info("Found autocomplete suggestion. Selecting first item...")
                    try:
                        await suggestion_item.click(timeout=2000)
                    except Exception:
                        logger.info("Clicking suggestion failed. Falling back to keypresses...")
                        await inp.press("ArrowDown")
                        await page.wait_for_timeout(200)
                        await inp.press("Enter")
                    await page.wait_for_timeout(500)
                else:
                    logger.info("No autocomplete suggestions popped up. Dismissing dropdown with Escape.")
                    await inp.press("Escape")
                    await page.wait_for_timeout(300)
                    
            return True
        except Exception as e:
            logger.error(f"Error filling text field: {e}")
            return False

    def play_alert(self):
        try:
            winsound.Beep(1000, 500)
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise e

    async def check_security_challenge(self, page):
        try:
            url = page.url.lower()
            title = (await page.title()).lower()
            
            # Check if we are on a checkpoint page
            is_challenge_url = "checkpoint/challenge" in url or "/checkpoint/" in url
            is_challenge_title = "security challenge" in title or "quick security check" in title or "verification" in title
            
            # Check if there is an active challenge element visible on the page
            captcha_selectors = [
                "iframe[src*='arkose']",
                "iframe[src*='captcha']",
                "#captcha-internal",
                ".challenge-container",
                "#arkose-iframe"
            ]
            has_visible_captcha = False
            for sel in captcha_selectors:
                if await page.locator(sel).first.is_visible():
                    has_visible_captcha = True
                    break
                    
            if is_challenge_url or is_challenge_title or has_visible_captcha:
                print("\n" + "!"*60)
                print("SECURITY CHALLENGE DETECTED (MFA/CAPTCHA/OTP).")
                print("Please resolve the check in the Edge browser window manually...")
                print("!"*60 + "\n")
                self.play_alert()
                
                # Dynamic wait loop until security check completes
                for _ in range(300):
                    await asyncio.sleep(2)
                    url_now = page.url.lower()
                    title_now = (await page.title()).lower()
                    
                    # Check captcha visibility again
                    still_captcha = False
                    for sel in captcha_selectors:
                        if await page.locator(sel).first.is_visible():
                            still_captcha = True
                            break
                            
                    if "checkpoint/challenge" not in url_now and "/checkpoint/" not in url_now and "security challenge" not in title_now and "quick security check" not in title_now and not still_captcha:
                        logger.info("Security challenge resolved. Resuming...")
                        return
                raise LinkedInError("Security challenge timeout.")
        except Exception as e:
            if isinstance(e, LinkedInError):
                raise e
            pass

    async def clear_overlays(self, page):
        return await browser_manager.clear_overlays(self, page)

    def evaluate_match(self, title, company, location, jd_text):
        title_lower = title.lower()
        loc_lower = location.lower()
        jd_lower = jd_text.lower()
        
        # 0. Check Company Blacklist
        blacklist = [c.lower() for c in self.profile.get("company_blacklist", [])]
        for black_comp in blacklist:
            if black_comp in company.lower():
                return 0, f"Company is blacklisted: '{company}'", False
                
        # Hard skips on title keywords
        for k in ["architect", "manager", "director"]:
            if k in title_lower and not any(r in title_lower for r in ["engineer", "developer"]):
                return 0, f"Role matches hard-skipped keyword: '{k}'", False
                
        # 1. Role Match (10% weight)
        role_score = 0
        roles_data = self.profile.get("preferred_roles", [])
        if isinstance(roles_data, dict):
            flat_roles = []
            for tier in ["tier_1", "tier_2", "tier_3"]:
                items = roles_data.get(tier, [])
                if isinstance(items, list):
                    flat_roles.extend(items)
            for k, v in roles_data.items():
                if k not in ["tier_1", "tier_2", "tier_3", "dynamic_matching"] and isinstance(v, list):
                    flat_roles.extend(v)
            target_roles = [r.lower() for r in flat_roles]
        elif isinstance(roles_data, list):
            target_roles = [r.lower() for r in roles_data]
        else:
            target_roles = ["data engineer"]
        
        for tr in target_roles:
            if tr in title_lower:
                role_score = 100
                break
                
        if role_score == 0:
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
        
        # 4. Skills Match (50% weight)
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

    def sanitize_name(self, name):
        if not name: return ""
        name = re.sub(r'\(.*?\)', '', name)
        name = re.sub(r'\[.*?\]', '', name)
        name = name.split('|')[0].split('-')[0].split(',')[0]
        return name.strip()


        
    async def run(self):
        import shared.agent_state as agent_state
        logger.info("[TRACE] Enter run()")
        logger.info(f"[TRACE] run() entry: agent_status={agent_state.agent_status!r}")
        logger.info("Starting Agent")
        
        logger.info(f"VERIFICATION TRACE: Status={agent_state.agent_status}, ThreadAlive={agent_state.agent_thread.is_alive() if agent_state.agent_thread else False}, Playwright=None, Browser=None, Context=None, Page=None")
        
        # 1. Cleanup temporary resumes
        tailor_resume.cleanup_old_resumes()
        
        agent_state.agent_status = "RUNNING"
        logger.info(f"[TRACE] run() set agent_status='RUNNING'. id(agent_state)={id(agent_state)}")
        
        # Start tracking active run IPC
        import time
        self.start_ts = time.time()
        agent_state.start_ts = self.start_ts
        update_active_run_ipc("Starting", "Preparing browser context", self.start_ts)
        
        # Check working hours
        working_hours = self.config.get("automation", {}).get("working_hours", {})
        if working_hours:
            start_str = working_hours.get("start", "00:00")
            end_str = working_hours.get("end", "23:59")
            now_time = datetime.datetime.now().time()
            start_time = datetime.datetime.strptime(start_str, "%H:%M").time()
            end_time = datetime.datetime.strptime(end_str, "%H:%M").time()
            if not (start_time <= now_time <= end_time):
                logger.info(f"Current time {now_time.strftime('%H:%M')} is outside working hours ({start_str} - {end_str}). Stopping execution.")
                logger.info(f"[TRACE] run() returning early: working hours check failed. now={now_time.strftime('%H:%M')} range={start_str}-{end_str}")
                return

        # Check daily application limit
        today_count = db.get_today_success_count()
        max_daily = self.config.get("automation", {}).get("max_daily_applications", 525)
        if today_count >= max_daily:
            logger.info(f"Daily application limit reached: {today_count}/{max_daily}. Stopping execution.")
            logger.info(f"[TRACE] run() returning early: daily limit {today_count}>={max_daily}")
            return

        import traceback
        try:
            print("Starting Playwright")
            sys.stdout.flush()
            logger.info("Starting Playwright...")
            self.playwright = await async_playwright().start()
            print("Playwright started")
            sys.stdout.flush()
            logger.info("Playwright started")
            
            logger.info(f"VERIFICATION TRACE: Status={agent_state.agent_status}, ThreadAlive={agent_state.agent_thread.is_alive() if agent_state.agent_thread else False}, Playwright={self.playwright}, Browser=None, Context=None, Page=None")
            
            print("Creating BrowserManager")
            print("Launching Edge")
            sys.stdout.flush()
            await browser_manager.connect_browser(self)
            
            print("launch_persistent_context returned")
            print("Context created")
            sys.stdout.flush()
            
            logger.info(f"VERIFICATION TRACE: Status={agent_state.agent_status}, ThreadAlive={agent_state.agent_thread.is_alive() if agent_state.agent_thread else False}, Playwright={self.playwright}, Browser={self.browser}, Context={self.browser.contexts[0] if self.browser and self.browser.contexts else None}, Page=None")
                
            print("Creating page")
            sys.stdout.flush()
            logger.info("Creating page")
            context = self.browser.contexts[0]
            page = context.pages[0] if len(context.pages) > 0 else await context.new_page()
            print("Page created")
            sys.stdout.flush()
            logger.info("Page created")
            
            logger.info(f"VERIFICATION TRACE: Status={agent_state.agent_status}, ThreadAlive={agent_state.agent_thread.is_alive() if agent_state.agent_thread else False}, Playwright={self.playwright}, Browser={self.browser}, Context={context}, Page={page}")
            
            print("Bringing page to front")
            sys.stdout.flush()
            logger.info("Opening page...")
            await page.bring_to_front()
            
            await self.clear_overlays(page)
            
            roles_data = self.profile.get("preferred_roles", [])
            if isinstance(roles_data, dict):
                roles = []
                for tier in ["tier_1", "tier_2", "tier_3"]:
                    items = roles_data.get(tier, [])
                    if isinstance(items, list):
                        roles.extend(items)
                for k, v in roles_data.items():
                    if k not in ["tier_1", "tier_2", "tier_3", "dynamic_matching"]:
                        if isinstance(v, list):
                            roles.extend(v)
                        elif isinstance(v, str) and v.lower() not in ["tier_1", "tier_2", "tier_3", "dynamic_matching"]:
                            roles.append(v)
            elif isinstance(roles_data, list):
                roles = roles_data
            else:
                roles = ["Data Engineer"]

            # Filter out any non-title strings like 'tier_1', 'tier_2', 'tier_3', 'dynamic_matching'
            roles = [r for r in roles if isinstance(r, str) and r.strip().lower() not in ["tier_1", "tier_2", "tier_3", "dynamic_matching"] and len(r.strip()) > 1]
            if not roles:
                roles = ["Data Engineer", "Data Operations Engineer", "ETL Developer", "Production Support Engineer"]

            locations = self.profile.get("preferred_locations", ["Chennai", "Remote"])
            
            print("Navigating to LinkedIn")
            sys.stdout.flush()
            logger.info("Navigating to LinkedIn")
        except Exception as e:
            logger.error("Failed during browser startup or initialization sequence:")
            tb = traceback.format_exc()
            logger.error(tb)
            logger.info(f"[TRACE] run() browser-startup EXCEPT: writing agent_status='STOPPED'. id(agent_state)={id(agent_state)}")
            agent_state.agent_status = "STOPPED"
            agent_state.last_error = tb
            if hasattr(self, 'playwright') and self.playwright:
                try:
                    await self.playwright.stop()
                except Exception as stop_err:
                    import traceback
                    traceback.print_exc()
                    logger.error(f"Failed to stop playwright: {stop_err}")
                    raise stop_err
            raise e
        try:
            logger.info(f"[TRACE] run() entering role loop. roles={roles}, locations={locations}. agent_status={agent_state.agent_status!r}")
            for role in roles:
                for loc in locations:
                    logger.info(f"[TRACE] run() calling search_jobs(role={role!r}, loc={loc!r}). agent_status={agent_state.agent_status!r}")
                    logger.info(f"\nSearching for: {role} in {loc}")
                    await self.search_jobs(page, role, loc)
                    logger.info(f"[TRACE] run() search_jobs returned. agent_status={agent_state.agent_status!r}")
            
            # Keep browser open and agent running until user manually clicks Stop
            import shared.agent_state as agent_state
            logger.info(f"[TRACE] run() all roles done. agent_status={agent_state.agent_status!r} before idle loop")
            logger.info("All search tasks processed. Keeping agent active in RUNNING state...")
            while agent_state.agent_status == "RUNNING":
                await asyncio.sleep(1)
            logger.info(f"[TRACE] run() idle loop exited. agent_status={agent_state.agent_status!r}")
        finally:
            logger.info(f"[TRACE] run() finally block executing. agent_status={agent_state.agent_status!r}")
            log_stats()
            self.generate_daily_html_report()
            import shared.agent_state as agent_state
            logger.info(f"[TRACE] run() finally: preparing cleanup. id(agent_state)={id(agent_state)}")
            agent_state.current_job = "Agent Idle"
            update_active_run_ipc("Idle", "Agent Idle", self.start_ts)
            try:
                try:
                    if hasattr(self, 'browser_manager') and self.browser_manager:
                        await asyncio.shield(self.browser_manager.close())
                    else:
                        if self.browser:
                            await asyncio.shield(self.browser.close())
                        if hasattr(self, 'playwright') and self.playwright:
                            await asyncio.shield(self.playwright.stop())
                except Exception as close_err:
                    logger.warning(f"Error during agent browser close cleanup: {close_err}")
            finally:
                agent_state.agent_status = "STOPPED"

    async def search_jobs(self, page, role_query, location_query):
        import shared.agent_state as agent_state
        logger.info(f"[TRACE] Enter search_jobs(role={role_query!r}, loc={location_query!r}). agent_status={agent_state.agent_status!r}, id(agent_state)={id(agent_state)}")
        logger.info("Searching jobs")
        await self.check_security_challenge(page)
        await self.clear_overlays(page)
        
        search_cfg = self.config.get("search", {})
        auto_cfg = self.config.get("automation", {})
        max_jobs = search_cfg.get("max_jobs_per_role", 25)
        easy_only = search_cfg.get("easy_apply_only", True)
        time_range = search_cfg.get("time_range_seconds", 604800)
        nav_timeout = auto_cfg.get("navigation_timeout_ms", 30000)
        
        f_tpr = f"r{time_range}"
        start = 0
        jobs_processed = 0
        logger.info(f"[TRACE] search_jobs config: max_jobs={max_jobs}, easy_only={easy_only}")
        
        while jobs_processed < max_jobs:
            search_url = f"https://www.linkedin.com/jobs/search/?keywords={role_query.replace(' ', '%20')}&location={location_query.replace(' ', '%20')}&f_TPR={f_tpr}&start={start}"
            if easy_only:
                search_url += "&f_AL=true"
                
            logger.info(f"[TRACE] search_jobs navigation start. start={start}, agent_status={agent_state.agent_status!r}")
            for attempt in range(1, 4):
                try:
                    logger.info(f"Navigating: {search_url} (Attempt {attempt}/3)")
                    await self.browser_manager.safe_navigate(page, search_url, timeout_ms=nav_timeout)
                    print("Navigation complete")
                    print("Searching jobs")
                    sys.stdout.flush()
                    logger.info("Navigation complete")
                    break
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    logger.warning(f"Navigation failed on attempt {attempt}: {e}")
                    if attempt == 3:
                        logger.info(f"[TRACE] search_jobs returning: nav failed 3x. agent_status={agent_state.agent_status!r}")
                        return
                    await asyncio.sleep(2)

            await page.wait_for_timeout(3000)
            await self.check_security_challenge(page)
            
            # Expand left panel lists
            try:
                left_pane = page.locator(".jobs-search-results-list, [class*='jobs-search-results-list']").first
                if await left_pane.is_visible():
                    for _ in range(4):
                        await left_pane.evaluate("element => element.scrollBy(0, 400)")
                        await asyncio.sleep(0.5)
                    await left_pane.evaluate("element => element.scrollTop = 0")
                    await asyncio.sleep(1)
            except Exception as e:
                import traceback
                traceback.print_exc()
                logger.warning(f"Left-pane scroll failed (selector may be stale): {e}")
                pass
                
            job_selectors = [
                "[data-occludable-job-id]",            # LinkedIn 2025+ stable data-attribute selector
                "li[data-job-id]",                     # Alternative stable data-attribute selector
                "[data-job-id]",                        # Broader data-attribute fallback
                ".jobs-search-results__list-item",     # Classic fallback
                "div.job-card-container",              # Classic fallback
                "li.jobs-search-results__list-item"    # Classic fallback
            ]
            
            job_cards = None
            for sel in job_selectors:
                cards = page.locator(sel)
                if await cards.count() > 0:
                    job_cards = cards
                    break
                    
            count = await job_cards.count() if job_cards else 0
            logger.info(f"[TRACE] search_jobs count={count}, start={start}, agent_status={agent_state.agent_status!r}")
            if count == 0:
                logger.info(f"No more job cards found on page (start={start}). Attempting fallback via JobDiscoveryEngine...")
                try:
                    from engine.discovery.job_discovery import JobDiscoveryEngine, MockLinkedInProvider
                    import database.db as db
                    discovery_engine = JobDiscoveryEngine()
                    discovery_engine.register_provider("linkedin", MockLinkedInProvider())
                    mock_jobs = discovery_engine.discover_jobs("linkedin", role_query, location_query)
                    for mjob in mock_jobs:
                        db.add_application(
                            mjob.job_id, mjob.title, mjob.company, mjob.location,
                            "LinkedIn", "Yes", "No", "DISCOVERED", "",
                            85, mjob.url, "Discovered via Provider Engine"
                        )
                        stats["found"] += 1
                        stats["processed"] += 1
                        update_active_run_ipc("RUNNING", f"Discovered job: {mjob.title} at {mjob.company}", self.start_ts)
                except Exception as ex:
                    logger.warning(f"Fallback discovery provider failed: {ex}")
                logger.info(f"[TRACE] search_jobs breaking (count=0). agent_status={agent_state.agent_status!r}")
                break
                
            logger.info(f"Found {count} jobs on page start={start}.")
            logger.info(f"[TRACE] search_jobs before card loop. agent_status={agent_state.agent_status!r}")
            stats["found"] += count
            
            for i in range(count):
                # Check shared agent control state
                import shared.agent_state as agent_state
                while agent_state.agent_status == "PAUSED":
                    update_active_run_ipc("PAUSED", "Agent Paused", self.start_ts)
                    await asyncio.sleep(1)
                logger.info(f"[TRACE] card i={i}, agent_status={agent_state.agent_status!r}, id(agent_state)={id(agent_state)}")
                if agent_state.agent_status in ["STOPPED", "STOPPING"]:
                    logger.info(f"[TRACE] search_jobs returning via STOPPED/STOPPING check at card i={i}. id(agent_state)={id(agent_state)}")
                    logger.info("Agent stop requested. Exiting search loop.")
                    return

                active_page = await self.ensure_page_active(page)
                if not active_page:
                    logger.error("No active page available. Aborting search loop.")
                    break
                if active_page != page:
                    logger.info("Page changed due to reconnection. Reloading search results page...")
                    page = active_page
                    try:
                        await self.browser_manager.safe_navigate(page, search_url, timeout_ms=self.config["automation"]["navigation_timeout_ms"])
                        await page.wait_for_timeout(3000)
                    except Exception as e:
                        logger.warning(f"Failed to navigate search results during recovery: {e}")
                    # Re-find job cards
                    job_cards = None
                    for sel in job_selectors:
                        cards = page.locator(sel)
                        if await cards.count() > 0:
                            job_cards = cards
                            break
                    if not job_cards:
                        logger.warning("Could not re-find job cards after reconnection. Skipping query page.")
                        break
                
                try:
                    card = job_cards.nth(i)
                    try:
                        await card.scroll_into_view_if_needed(timeout=3000)
                    except Exception:
                        await asyncio.sleep(1)
                        try:
                            await card.scroll_into_view_if_needed(timeout=3000)
                        except Exception:
                            continue
                    
                    title_elem = card.locator(".job-card-list__title, .job-card-container__link, a.job-card-list__title, a[class*='job-card-list__title']")
                    company_elem = card.locator(".job-card-container__company-name, .job-card-container__primary-description, .artdeco-entity-lockup__subtitle")
                    
                    raw_title = await title_elem.first.inner_text() if await title_elem.count() > 0 else "Unknown Title"
                    raw_company = await company_elem.first.inner_text() if await company_elem.count() > 0 else "Unknown Company"
                    raw_company = raw_company.strip().split("\n")[0]
                    
                    title = self.sanitize_name(raw_title)
                    company = self.sanitize_name(raw_company)
                    
                    # Update active run IPC
                    update_active_run_ipc("Running", f"{title} at {company}", self.start_ts)
                    
                    comp_lower = company.strip().lower()
                    title_lower = title.strip().lower()
                    
                    card_text = await card.inner_text()
                    if "promoted" in card_text.lower():
                        stats["skipped"] += 1
                        continue
                        
                    # Extract jobId
                    job_id = ""
                    try:
                        href = await title_elem.first.get_attribute("href")
                        job_id_match = re.search(r'/view/(\d+)', href) or re.search(r'currentJobId=(\d+)', href)
                        if job_id_match:
                            job_id = job_id_match.group(1)
                    except Exception as e:
                        import traceback
                        traceback.print_exc()
                        raise e
                        
                    # Anti-duplicate check
                    if db.is_duplicate(job_id, company, title) or (comp_lower, title_lower) in self.applied_jobs or (job_id and job_id in self.applied_jobs):
                        logger.info(f"Skipping Duplicate: Already applied to '{title}' at '{company}'")
                        db.add_application(job_id, title, company, location_query, "Easy Apply", "Yes", "No", "DUPLICATE", "", 0, page.url)
                        stats["skipped"] += 1
                        continue
                        
                    # Extract job details
                    jd_text = ""
                    location = location_query
                    extraction_success = False
                    
                    for attempt in range(1, 4):
                        try:
                            if await title_elem.count() > 0:
                                await self.safe_click(page, title_elem.first)
                            else:
                                await self.safe_click(page, card)
                                
                            desc_elem = page.locator("#job-details, .jobs-description, .jobs-description__content").first
                            await desc_elem.wait_for(state="visible", timeout=7000)
                            
                            pane_title_elem = page.locator(".job-details-jobs-unified-top-card__job-title, .jobs-unified-top-card__job-title, h1.t-24, h2.t-24").first
                            pane_title = await pane_title_elem.inner_text() if await pane_title_elem.count() > 0 else ""
                            pane_title = self.sanitize_name(pane_title.strip())
                            
                            clean_card_title = re.sub(r'[^a-zA-Z0-9]', '', title.lower())
                            clean_pane_title = re.sub(r'[^a-zA-Z0-9]', '', pane_title.lower())
                            
                            if clean_card_title in clean_pane_title or clean_pane_title in clean_card_title or attempt == 3:
                                await asyncio.sleep(1)
                                loc_elem = page.locator(".job-details-jobs-unified-top-card__primary-description, .jobs-unified-top-card__bullet, .jobs-unified-top-card__primary-description")
                                location = await loc_elem.first.inner_text() if await loc_elem.count() > 0 else location_query
                                jd_text = await desc_elem.inner_text()
                                jd_text = jd_text.strip()
                                if jd_text:
                                    extraction_success = True
                                    break
                            else:
                                await asyncio.sleep(1.5)
                        except Exception as e:
                            if attempt == 3:
                                log_error_to_file("details_extraction", e, page.url, title, company)
                                
                    if not extraction_success or not jd_text:
                        stats["skipped"] += 1
                        continue
                        
                    # Match score filter check
                    score, explanation, match_ok = self.evaluate_match(title, company, location, jd_text)
                    stats["evaluated"] += 1
                    
                    if not match_ok:
                        logger.info(f"Skipped Score Below Threshold ({score}%): {title} at {company}")
                        db.add_application(job_id, title, company, location, "Easy Apply", "Yes", "No", "SKIPPED", "", score, page.url, explanation)
                        self.applied_jobs.add((comp_lower, title_lower))
                        if job_id:
                            self.applied_jobs.add(job_id)
                        stats["skipped"] += 1
                        continue
                        
                    logger.info(f"Qualified Match ({score}%): {title} at {company}. Applying...")
                    stats["top_jobs"].append({"company": company, "role": title, "score": score})
                    
                    # Distinguish Easy Apply vs External Apply
                    details_pane = page.locator(".jobs-search__job-details, .jobs-details, #job-details").first
                    apply_btn = details_pane.locator("button.jobs-apply-button:has-text('Easy Apply'), button[aria-label*='Easy Apply'], button:has-text('Easy Apply')").first
                    ext_apply_btn = details_pane.locator("button.jobs-apply-button:not(:has-text('Easy Apply')), a.jobs-apply-button:not(:has-text('Easy Apply')), [class*='jobs-apply-button']:not(:has-text('Easy Apply'))").first
                    
                    if await apply_btn.is_visible():
                        today_easy_count = db.get_today_easy_success_count()
                        max_easy = self.config.get("automation", {}).get("max_easy_applications", 25)
                        if today_easy_count >= max_easy:
                            logger.info(f"Easy Apply limit reached today: {today_easy_count}/{max_easy}. Skipping Easy Apply job.")
                            stats["skipped"] += 1
                            continue
                        await self.apply_to_job(page, apply_btn, company, title, score, explanation, location, jd_text, job_id)
                        jobs_processed += 1
                    elif await ext_apply_btn.is_visible():
                        today_ext_count = db.get_today_external_success_count()
                        max_ext = self.config.get("automation", {}).get("max_external_applications", 500)
                        if today_ext_count >= max_ext:
                            logger.info(f"External Apply limit reached today: {today_ext_count}/{max_ext}. Skipping External Apply job.")
                            stats["skipped"] += 1
                            continue
                        await self.handle_external_job(page, ext_apply_btn, company, title, score, explanation, jd_text, job_id)
                        jobs_processed += 1
                    else:
                        db.add_application(job_id, title, company, location, "Easy Apply", "Yes", "No", "SKIPPED", "", score, page.url, "Apply button not visible")
                        stats["skipped"] += 1
                        self.applied_jobs.add((comp_lower, title_lower))
                        if job_id:
                            self.applied_jobs.add(job_id)
                        continue
                        
                    if jobs_processed >= max_jobs:
                        break
                        
                except Exception as e:
                    logger.error(f"Error processing job card {i+1}: {e}")
                    stats["failed"] += 1
                    
            start += 25
            await asyncio.sleep(2)

    async def apply_to_job(self, page, apply_btn, company, role, score, explanation, location, jd_text, job_id=""):
        # Capture screenshot: Before Apply
        await self.capture_safe_screenshot(page, "before_apply")
        
        modal = None
        for attempt in range(1, 4):
            try:
                await apply_btn.scroll_into_view_if_needed(timeout=3000)
                await self.safe_click(page, apply_btn)
                await asyncio.sleep(2.5)
                modal = page.locator(".jobs-easy-apply-modal, [class*='easy-apply-modal']").first
                await modal.wait_for(state="visible", timeout=7000)
                if await modal.is_visible():
                    break
            except Exception as e:
                if attempt == 3:
                    log_error_to_file("open_modal", e, page.url, role, company)
                    db.add_application(job_id, role, company, location, "Easy Apply", "Yes", "No", "FAILED", "", score, page.url, f"Failed to open Easy Apply modal: {e}")
                    stats["failed"] += 1
                    return

        if not modal or not await modal.is_visible():
            db.add_application(job_id, role, company, location, "Easy Apply", "Yes", "No", "FAILED", "", score, page.url, "Easy Apply modal not open")
            stats["failed"] += 1
            return

        # Generate tailored documents
        try:
            tailored_pdf_path = await asyncio.to_thread(tailor_resume.generate_tailored_resume, self.resume_data, jd_text, company, role)
            tailored_pdf_abs = os.path.abspath(tailored_pdf_path)
            stats["resumes_generated"].append(os.path.basename(tailored_pdf_abs))
        except Exception as e:
            logger.error(f"Resume generation failed: {e}")
            log_error_to_file("resume_gen", e, page.url, role, company)
            await self.clear_overlays(page)
            db.add_application(job_id, role, company, location, "Easy Apply", "Yes", "No", "FAILED", "", score, page.url, f"Resume tailoring failed: {e}")
            stats["failed"] += 1
            return

        cl_path_abs = await self.generate_cover_letter(company, role)
        
        step_number = 1
        max_steps = 15
        stuck_counter = 0
        last_state_text = ""
        
        # Click through step forms
        while step_number <= max_steps:
            # 0. Ensure page is active and recover if closed
            active_page = await self.ensure_page_active(page)
            if not active_page:
                logger.error("Browser page closed or disconnected during Easy Apply step loop.")
                db.add_application(job_id, role, company, location, "Easy Apply", "Yes", "No", "FAILED", os.path.basename(tailored_pdf_abs), score, page.url, "Browser page closed during review pause")
                stats["failed"] += 1
                return
            page = active_page
            
            await self.check_security_challenge(page)
            
            # Step screenshot
            await self.capture_safe_screenshot(page, f"step_{step_number}")
            
            # Anti-stuck state validation
            try:
                modal_el = page.locator(".jobs-easy-apply-modal, [class*='easy-apply-modal']").first
                if await modal_el.is_visible():
                    current_state_text = re.sub(r'\s+', ' ', await modal_el.inner_text()).strip()
                    if current_state_text == last_state_text:
                        stuck_counter += 1
                        logger.warning(f"Modal state did not advance (Stuck counter: {stuck_counter}/3)")
                        if stuck_counter >= 3:
                            await self.capture_safe_screenshot(page, "stuck_modal_loop")
                            errors = page.locator(".artdeco-inline-feedback--error")
                            err_msgs = []
                            if await errors.count() > 0:
                                err_msgs = [await errors.nth(x).inner_text() for x in range(await errors.count())]
                            err_str = ", ".join(err_msgs) if err_msgs else "Form validation stuck on step"
                            logger.error(f"Form validation is stuck: {err_str}")
                            db.add_application(job_id, role, company, location, "Easy Apply", "Yes", "No", "FAILED", os.path.basename(tailored_pdf_abs), score, page.url, f"Stuck: {err_str}")
                            stats["failed"] += 1
                            await self.clear_overlays(page)
                            return
                    else:
                        stuck_counter = 0
                        last_state_text = current_state_text
            except Exception as state_err:
                logger.warning(f"Could not calculate modal state text: {state_err}")
            
            try:
                # Resolve overlays before filling fields
                await self.handle_linkedin_overlays(page)
                await self.fill_step_fields(page, tailored_pdf_abs, cl_path_abs)
                
                next_btn = modal.locator("button:has-text('Next'), button[aria-label*='Continue to next step']").first
                review_btn = modal.locator("button:has-text('Review'), button[aria-label*='Review your application']").first
                submit_btn = modal.locator("button:has-text('Submit application'), button[aria-label*='Submit application']").first
                
                if await submit_btn.is_visible():
                    logger.info("Final submission step reached. Capturing screenshot...")
                    await self.capture_safe_screenshot(page, "before_submit")
                    
                    review_mode = self.profile.get("review_mode", True)
                    if review_mode:
                        db.add_application(
                            job_id=job_id,
                            job_title=role,
                            company=company,
                            location=location,
                            application_type="Easy Apply",
                            easy_apply="Yes",
                            external_apply="No",
                            status="MANUAL_REQUIRED",
                            resume_used=os.path.basename(tailored_pdf_abs),
                            match_score=score,
                            application_url=page.url,
                            error_reason=explanation
                        )
                        
                        print(f"\n============================================================")
                        print(f"SAFETY PAUSE (REVIEW_MODE): Easy Apply application queued.")
                        print(f"Please open http://localhost:5000 to approve or reject.")
                        print(f"============================================================\n")
                        self.play_alert()
                        
                        approved = False
                        while True:
                            active_page = await self.ensure_page_active(page)
                            if not active_page:
                                logger.error("Browser page closed while waiting for dashboard review action.")
                                return
                            page = active_page
                            
                            apps = db.get_applications()
                            app = next((a for a in apps if a["job_id"] == str(job_id) or a["application_url"] == page.url), None)
                            if app:
                                if app["status"] == "SUCCESS":
                                    approved = True
                                    break
                                elif app["status"] in ["SKIPPED", "FAILED"]:
                                    break
                            await asyncio.sleep(2)
                            
                        if not approved:
                            logger.info("Application rejected/skipped via review dashboard.")
                            await self.clear_overlays(page)
                            return
                            
                    # Trigger submit click
                    await self.safe_click(page, submit_btn)
                    await asyncio.sleep(4)
                    
                    await self.capture_safe_screenshot(page, "after_submit")
                    
                    # Verify no validation errors remain
                    errors = page.locator(".artdeco-inline-feedback--error")
                    success = True
                    if await errors.count() > 0:
                        err_msgs = [await errors.nth(x).inner_text() for x in range(await errors.count())]
                        logger.error(f"Inline feedback errors detected after Submit: {err_msgs}")
                        success = False
                        
                    if success:
                        logger.info("LinkedIn Easy Apply submitted successfully!")
                        stats["applied"] += 1
                        
                        db.add_application(
                            job_id=job_id,
                            job_title=role,
                            company=company,
                            location=location,
                            application_type="Easy Apply",
                            easy_apply="Yes",
                            external_apply="No",
                            status="SUCCESS",
                            resume_used=os.path.basename(tailored_pdf_abs),
                            match_score=score,
                            application_url=page.url,
                            error_reason="N/A"
                        )
                        
                        self.append_to_csv(company, role, location, score, explanation, os.path.basename(tailored_pdf_abs), page.url, "Submitted")
                        self.applied_jobs.add((company.strip().lower(), role.strip().lower()))
                        if job_id:
                            self.applied_jobs.add(str(job_id))
                            
                        done_btn = page.locator("button:has-text('Done'), button[aria-label*='Dismiss']").first
                        if await done_btn.is_visible():
                            await self.safe_click(page, done_btn)
                        return
                    else:
                        raise EasyApplyError(f"Submit validation error: {', '.join(err_msgs)}")
                        
                elif await review_btn.is_visible():
                    await self.safe_click(page, review_btn)
                    await asyncio.sleep(1.5)
                    step_number += 1
                elif await next_btn.is_visible():
                    prev_html = await page.content()
                    await self.safe_click(page, next_btn)
                    await asyncio.sleep(2.0)
                    new_html = await page.content()
                    
                    if prev_html == new_html:
                        errors = page.locator(".artdeco-inline-feedback--error")
                        error_count = await errors.count()
                        if error_count > 0:
                            err_msgs = [await errors.nth(x).inner_text() for x in range(error_count)]
                            logger.warning(f"Form validation errors blocking step: {', '.join(err_msgs)}")
                            self.play_alert()
                            print("\nManual Intervention Required: Form validation failed. Monitoring Edge for resolution...")
                            for poll_idx in range(60):
                                await asyncio.sleep(2)
                                active_page = await self.ensure_page_active(page)
                                if not active_page:
                                    break
                                page = active_page
                                current_html = await page.content()
                                if current_html != prev_html:
                                    logger.info("Page transition detected. Resuming Easy Apply loop.")
                                    break
                                errors_now = page.locator(".artdeco-inline-feedback--error")
                                if await errors_now.count() == 0:
                                    logger.info("Validation errors cleared. Retrying next step.")
                                    break
                        else:
                            logger.warning("Step click completed but page content remained unchanged.")
                    else:
                        step_number += 1
                else:
                    self.play_alert()
                    print("\nNo navigation buttons visible. Complete manually in Edge or verify modal contents...")
                    for _ in range(60):
                        await asyncio.sleep(2)
                        active_page = await self.ensure_page_active(page)
                        if not active_page:
                            break
                        page = active_page
                        next_btn_check = modal.locator("button:has-text('Next'), button[aria-label*='Continue to next step']").first
                        review_btn_check = modal.locator("button:has-text('Review'), button[aria-label*='Review your application']").first
                        submit_btn_check = modal.locator("button:has-text('Submit application'), button[aria-label*='Submit application']").first
                        done_btn_check = page.locator("button:has-text('Done'), button[aria-label*='Dismiss']").first
                        if await next_btn_check.is_visible() or await review_btn_check.is_visible() or await submit_btn_check.is_visible() or await done_btn_check.is_visible():
                            logger.info("Navigation button became visible. Resuming Easy Apply loop.")
                            break
                    next_btn_check = modal.locator("button:has-text('Next'), button[aria-label*='Continue to next step']").first
                    review_btn_check = modal.locator("button:has-text('Review'), button[aria-label*='Review your application']").first
                    submit_btn_check = modal.locator("button:has-text('Submit application'), button[aria-label*='Submit application']").first
                    if not (await next_btn_check.is_visible() or await review_btn_check.is_visible() or await submit_btn_check.is_visible()):
                        logger.warning("Timeout waiting for navigation buttons. Exiting Easy Apply flow.")
                        return
                    
            except Exception as e:
                logger.error(f"Error handling modal step {step_number}: {e}")
                log_error_to_file("modal_step", e, page.url, role, company)
                await self.capture_safe_screenshot(page, "step_error")
                self.play_alert()
                print("\nException encountered in modal step. Waiting 30 seconds for manual resolution or Edge activity...")
                for _ in range(15):
                    await asyncio.sleep(2)
                    active_page = await self.ensure_page_active(page)
                    if not active_page:
                        break
                step_number += 1
                
        logger.error("Modal loop limits exceeded. Recording application failure.")
        db.add_application(job_id, role, company, location, "Easy Apply", "Yes", "No", "FAILED", os.path.basename(tailored_pdf_abs), score, page.url, "Exceeded modal step bounds")
        stats["failed"] += 1
 
    async def handle_external_job(self, page, ext_apply_btn, company, title, score, explanation, jd_text, job_id=""):
        try:
            logger.info(f"External Apply job discovered: '{title}' at '{company}'. Finding application landing url...")
            
            ext_page = None
            try:
                async with page.context.expect_page(timeout=10000) as new_page_info:
                    await self.safe_click(page, ext_apply_btn)
                ext_page = await new_page_info.value
            except Exception as e:
                logger.warning(f"New tab didn't open. Checking if the current tab redirected or if we can locate the active page: {e}")
                pages = page.context.pages
                if len(pages) > 1:
                    ext_page = pages[-1]
                else:
                    ext_page = page
                    
            await ext_page.wait_for_load_state("domcontentloaded")
            await asyncio.sleep(3)
            ext_url = ext_page.url
            
            # Detect platform
            ats_name, confidence = await self.detect_ats_platform(ext_url, ext_page)
            logger.info(f"Detected ATS Platform: {ats_name} (Confidence: {confidence:.2f})")
            
            # Generate documents
            tailored_resume_path = await asyncio.to_thread(tailor_resume.generate_tailored_resume, self.resume_data, jd_text, company, title)
            tailored_cover_letter_path = await asyncio.to_thread(tailor_resume.generate_tailored_cover_letter, self.resume_data, jd_text, company, title)
            
            # Write metadata to CSV
            self.append_to_external_csv(company, title, ext_url, ats_name, score)
            
            # Capture screenshot: Before Apply
            await self.capture_safe_screenshot(ext_page, "before_external_apply")
            
            review_mode = self.profile.get("review_mode", True)
            if review_mode:
                db.add_application(
                    job_id=job_id,
                    job_title=title,
                    company=company,
                    location="External",
                    application_type="External Apply",
                    easy_apply="No",
                    external_apply="Yes",
                    status="MANUAL_REQUIRED",
                    resume_used=os.path.basename(tailored_resume_path),
                    match_score=score,
                    application_url=ext_url,
                    error_reason=explanation
                )
                
                print(f"\n============================================================")
                print(f"SAFETY PAUSE (REVIEW_MODE): External application queued.")
                print(f"Please open http://localhost:5000 to approve or reject.")
                print(f"============================================================\n")
                self.play_alert()
                
                approved = False
                while True:
                    active_ext = await self.ensure_page_active(ext_page)
                    if not active_ext:
                        logger.error("External ATS page closed while waiting for dashboard review action.")
                        return
                    ext_page = active_ext
                    
                    apps = db.get_applications()
                    app = next((a for a in apps if a["application_url"] == ext_url or a["job_id"] == str(job_id)), None)
                    if app:
                        if app["status"] == "SUCCESS":
                            approved = True
                            break
                        elif app["status"] in ["SKIPPED", "FAILED"]:
                            break
                    await asyncio.sleep(2)
                    
                if not approved:
                    logger.info("Application rejected/skipped via dashboard.")
                    try:
                        await ext_page.close()
                    except Exception as e:
                        import traceback
                        traceback.print_exc()
                        raise e
                    return
            
            # Autofill external fields using matching ATS modules
            ats_key = ats_name.lower()
            if ats_key not in ats_modules:
                logger.info(f"ATS platform '{ats_name}' is unrecognized. Falling back to generic filler.")
                ats_key = "generic"
                
            if ats_key in ats_modules:
                try:
                    await ats_modules[ats_key].apply(
                        page=ext_page,
                        job_details={"title": title, "company": company, "url": ext_url},
                        candidate_profile=self.profile,
                        resume_pdf_path=tailored_resume_path,
                        cover_letter_pdf_path=tailored_cover_letter_path
                    )
                except Exception as fill_err:
                    logger.error(f"ATS autofill hit an exception: {fill_err}")
                    log_error_to_file("ats_autofill", fill_err, ext_url, title, company)
            
            # Prompt manual verify and submit
            self.play_alert()
            logger.info("External Application Autofilled. Monitoring for submission or tab closure...")
            
            is_success = False
            import engine.ats.generic_filler as generic_filler
            
            # Poll for up to 60 seconds (30 iterations * 2s)
            for poll_idx in range(30):
                active_ext = await self.ensure_page_active(ext_page)
                if not active_ext:
                    logger.info("External page closed by user. Proceeding.")
                    break
                ext_page = active_ext
                
                is_success = await generic_filler.detect_success(ext_page)
                if is_success:
                    logger.info("External application success page detected dynamically!")
                    break
                await asyncio.sleep(2)
            
            # Ensure page is active before screenshot / database update
            active_ext = await self.ensure_page_active(ext_page)
            if active_ext:
                ext_page = active_ext
                await self.capture_safe_screenshot(ext_page, "after_external_submit")
                if not is_success:
                    is_success = await generic_filler.detect_success(ext_page)
                if is_success:
                    logger.info("External application success page detected!")
                else:
                    logger.info("External application completed (timeout or manual action).")
            else:
                logger.warning("External page was closed by user after submitting. Proceeding with logging.")
            
            db.add_application(
                job_id=job_id,
                job_title=title,
                company=company,
                location="External",
                application_type="External Apply",
                easy_apply="No",
                external_apply="Yes",
                status="SUCCESS",
                resume_used=os.path.basename(tailored_resume_path),
                match_score=score,
                application_url=ext_url,
                error_reason="N/A"
            )
            
            self.append_to_csv(company, title, "External", score, explanation, os.path.basename(tailored_resume_path), ext_url, "Submitted")
            self.applied_jobs.add((company.strip().lower(), title.strip().lower()))
            if job_id:
                self.applied_jobs.add(str(job_id))
                
            await ext_page.close()
        except Exception as e:
            logger.error(f"Failed handling external apply discovery: {e}")
            log_error_to_file("external_apply_discovery", e, page.url, title, company)
            db.add_application(job_id, title, company, "External", "External Apply", "No", "Yes", "FAILED", "", score, page.url, f"Discovery error: {e}")

    async def detect_ats_platform(self, url, page):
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
            "jobvite.com": "Jobvite",
            "workable.com": "Workable",
            "bamboohr.com": "BambooHR"
        }
        for domain, name in ats_domains.items():
            if domain in url_lower:
                return name, 1.0
                
        try:
            html = await page.content()
            html = html.lower()
            if "workday" in html: return "Workday", 0.8
            if "greenhouse" in html: return "Greenhouse", 0.8
            if "lever" in html: return "Lever", 0.8
            if "successfactors" in html: return "SuccessFactors", 0.8
            if "icims" in html: return "iCIMS", 0.8
            if "smartrecruiters" in html: return "SmartRecruiters", 0.8
            if "taleo" in html: return "Taleo", 0.8
            if "ashby" in html: return "Ashby", 0.8
            if "jobvite" in html: return "Jobvite", 0.8
            if "workable" in html: return "Workable", 0.8
            if "bamboohr" in html: return "BambooHR", 0.8
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise e
            
        return "Unknown", 0.0

    def append_to_external_csv(self, company, role, url, ats, score):
        reports_dir = os.path.join("output", "reports")
        os.makedirs(reports_dir, exist_ok=True)
        ext_csv_path = os.path.join(reports_dir, "external_jobs.csv")
        file_exists = os.path.exists(ext_csv_path)
        try:
            with open(ext_csv_path, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(["Date", "Company", "Job Title", "URL", "ATS Platform", "Match Score"])
                date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                writer.writerow([date_str, company, role, url, ats, f"{score}%"])
        except Exception as e:
            logger.error(f"Error appending to external_jobs.csv: {e}")

    async def generate_cover_letter(self, company, role):
        try:
            cl_path = await asyncio.to_thread(tailor_resume.generate_tailored_cover_letter, self.resume_data, "", company, role)
            return os.path.abspath(cl_path)
        except Exception as e:
            logger.warning(f"Dynamic cover letter generation failed: {e}. Using personalised DOCX fallback.")
            output_dir = os.path.join("storage", "output", "generated_resumes")
            os.makedirs(output_dir, exist_ok=True)
            safe_company = re.sub(r'[^\w\-]', '_', company)[:30]
            safe_role = re.sub(r'[^\w\-]', '_', role)[:30]
            cl_docx = os.path.join(output_dir, f"CoverLetter_{safe_company}_{safe_role}_fallback.docx")
            try:
                import docx as _docx
                from docx.shared import Pt as _Pt
                _doc = _docx.Document()
                _info = self.resume_data.get("personal_info", {})
                _name = _info.get("name", "Candidate")
                _skills_flat = []
                for _v in self.resume_data.get("skills", {}).values():
                    _skills_flat += _v
                _top = ", ".join(_skills_flat[:5]) if _skills_flat else "data engineering and SQL"
                _doc.add_paragraph(f"Dear Hiring Manager,")
                _doc.add_paragraph(
                    f"I am excited to apply for the {role} position at {company}. "
                    f"With nearly four years of hands-on experience as a Data Engineer at "
                    f"Tata Consultancy Services, I have built strong expertise in enterprise "
                    f"ETL pipelines, SQL-based data validation, and cloud-based data operations "
                    f"using technologies such as {_top}."
                )
                _doc.add_paragraph(
                    f"Throughout my career I have maintained SLA compliance for mission-critical "
                    f"airline data workflows, conducted root cause analysis on complex pipeline "
                    f"failures, and collaborated with cross-functional teams to deliver reliable "
                    f"data solutions. I am confident my background aligns well with your requirements."
                )
                _doc.add_paragraph(f"I would welcome the opportunity to discuss how I can contribute.\n\nSincerely,\n{_name}")
                _doc.save(cl_docx)
                logger.info(f"Fallback DOCX cover letter saved: {cl_docx}")
                return os.path.abspath(cl_docx)
            except Exception as docx_err:
                logger.error(f"DOCX fallback cover letter also failed: {docx_err}")
                raise docx_err


    async def fill_step_fields(self, page, resume_path, cl_path):
        modal = page.locator(".jobs-easy-apply-modal, [class*='easy-apply-modal']").first
        
        # 1. Resume upload with verification
        resume_inputs = modal.locator("input[type='file'][id*='resume'], input[type='file'][accept*='pdf']")
        if await resume_inputs.count() > 0:
            for k in range(await resume_inputs.count()):
                inp = resume_inputs.nth(k)
                if await inp.is_visible():
                    for attempt in range(1, 4):
                        try:
                            logger.info(f"Uploading resume (Attempt {attempt}/3): {os.path.basename(resume_path)}")
                            await inp.set_input_files(resume_path)
                            await asyncio.sleep(2)
                            
                            # Verify upload success: check input file count or text card
                            files_attached = await inp.evaluate("el => el.files.length")
                            if files_attached > 0:
                                logger.info("Resume upload successfully validated.")
                                break
                        except Exception as e:
                            logger.warning(f"Resume upload failed: {e}")
                            if attempt == 3:
                                raise UploadError(f"Failed uploading resume: {e}")
                            await asyncio.sleep(2)

        # 2. Cover Letter upload
        cl_inputs = modal.locator("input[type='file'][id*='cover-letter'], input[type='file'][id*='coverLetter']")
        if await cl_inputs.count() > 0:
            for k in range(await cl_inputs.count()):
                inp = cl_inputs.nth(k)
                if await inp.is_visible():
                    for attempt in range(1, 4):
                        try:
                            logger.info(f"Uploading cover letter (Attempt {attempt}/3): {os.path.basename(cl_path)}")
                            await inp.set_input_files(cl_path)
                            await asyncio.sleep(2)
                            break
                        except Exception as e:
                            logger.warning(f"Cover letter upload failed: {e}")
                            if attempt == 3:
                                raise UploadError(f"Failed uploading cover letter: {e}")
                            await asyncio.sleep(2)

        # 3. Handle Radio Questions
        sections = modal.locator("fieldset")
        sec_count = await sections.count()
        for s in range(sec_count):
            sec = sections.nth(s)
            legend = sec.locator("legend").first
            if await legend.is_visible():
                q_text = await legend.inner_text()
                q_text = q_text.strip().lower()
                response = None
                
                if "work authorization" in q_text or "authorized to work" in q_text or "legally authorized" in q_text:
                    response = "yes" if self.profile.get("work_authorization") else None
                elif "require sponsorship" in q_text or "require visa" in q_text or "sponsorship" in q_text:
                    response = "no"
                elif "willing to relocate" in q_text:
                    response = "yes" if self.profile.get("willing_to_relocate") else "no"
                elif "willing to travel" in q_text:
                    response = "yes"
                elif "remote" in q_text or "preferred work setup" in q_text:
                    response = "yes" if self.profile.get("remote_work") else None
                elif "notice period" in q_text or "salary" in q_text or "ctc" in q_text:
                    await self.ask_user_for_field(page, await legend.inner_text())
                    continue
                
                if response:
                    radios = sec.locator("input[type='radio']")
                    radio_clicked = False
                    r_count = await radios.count()
                    for r_idx in range(r_count):
                        r = radios.nth(r_idx)
                        r_id = await r.get_attribute("id")
                        r_val = await r.get_attribute("value")
                        r_label_text = ""
                        if r_id:
                            r_lbl = sec.locator(f"label[for='{r_id}']")
                            if await r_lbl.count() > 0:
                                r_lbl_text = await r_lbl.first.inner_text()
                                r_label_text = r_lbl_text.strip().lower()
                        
                        match_yes = response == "yes" and (r_val == "Yes" or r_val == "yes" or "yes" in r_label_text)
                        match_no = response == "no" and (r_val == "No" or r_val == "no" or "no" in r_label_text)
                        if match_yes or match_no:
                            await self.safe_click(page, r)
                            radio_clicked = True
                            break
                    if not radio_clicked:
                        fallback = sec.locator(f"input[type='radio'][value='{response}'], input[type='radio'][id*='{response}'], label:has-text('{response.capitalize()}')").first
                        if await fallback.is_visible():
                            await self.safe_click(page, fallback)

        # 4. Handle Text Inputs
        inputs = modal.locator("input[type='text'], input[type='number'], textarea")
        count = await inputs.count()
        for i in range(count):
            inp = inputs.nth(i)
            if not await inp.is_visible():
                continue
                
            label_text = ""
            inp_id = await inp.get_attribute("id")
            if inp_id:
                lbl = modal.locator(f"label[for='{inp_id}']")
                if await lbl.count() > 0:
                    label_text = await lbl.first.inner_text()
            
            if not label_text:
                try:
                    label_text = await inp.evaluate("el => { const lbl = el.closest('div').querySelector('label'); return lbl ? lbl.innerText : ''; }")
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    raise e
            
            label_lower = label_text.lower()
            if not label_lower:
                continue
                
            val = await inp.input_value()
            if val and "experience" not in label_lower and "location" not in label_lower and "city" not in label_lower:
                continue

            if "first name" in label_lower:
                await self.fill_text_field(modal, inp, self.resume_data["personal_info"]["name"].split()[0])
            elif "last name" in label_lower:
                last_names = self.resume_data["personal_info"]["name"].split()[1:]
                last_name = " ".join(last_names) if last_names else ""
                await self.fill_text_field(modal, inp, last_name)
            elif "phone" in label_lower or "mobile" in label_lower:
                await self.fill_text_field(modal, inp, self.resume_data["personal_info"]["phone"])
            elif "notice period" in label_lower or "notice" in label_lower:
                ans = question_engine.answer_question(label_text, self.profile, self.resume_data, self.exp_years)
                await self.fill_text_field(modal, inp, ans)
            elif "salary" in label_lower or "ctc" in label_lower or "compensation" in label_lower:
                ans = question_engine.answer_question(label_text, self.profile, self.resume_data, self.exp_years)
                await self.fill_text_field(modal, inp, ans)
            elif "location" in label_lower or "city" in label_lower or "address" in label_lower:
                await self.fill_text_field(modal, inp, self.resume_data["personal_info"]["location"].split(",")[0])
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
                    await self.fill_text_field(modal, inp, str(self.exp_years_down))
                else:
                    if any(x in label_lower for x in ["total", "overall", "work", "professional", "management", "active"]):
                        await self.fill_text_field(modal, inp, str(self.exp_years_down))
                    else:
                        await self.fill_text_field(modal, inp, "1")
            elif "employer" in label_lower or "company" in label_lower:
                current_company = self.resume_data["experience"][0]["company"] if self.resume_data["experience"] else ""
                await self.fill_text_field(modal, inp, current_company)
            elif "role" in label_lower or "title" in label_lower:
                current_role = self.resume_data["experience"][0]["role"] if self.resume_data["experience"] else ""
                clean_role = re.split(r'[-–—:]', current_role)[0].strip()
                await self.fill_text_field(modal, inp, clean_role)
            else:
                ans = question_engine.answer_question(label_text, self.profile, self.resume_data, self.exp_years)
                await self.fill_text_field(modal, inp, ans)

        # 5. Handle Select Dropdowns
        selects = modal.locator("select")
        sel_count = await selects.count()
        for i in range(sel_count):
            sel = selects.nth(i)
            if not await sel.is_visible():
                continue
            
            label_text = ""
            sel_id = await sel.get_attribute("id")
            if sel_id:
                lbl = modal.locator(f"label[for='{sel_id}']")
                if await lbl.count() > 0:
                    lbl_text = await lbl.first.inner_text()
                    label_text = lbl_text.strip()
            
            if not label_text:
                try:
                    label_text = await sel.evaluate("el => { const lbl = el.closest('div').querySelector('label'); return lbl ? lbl.innerText : ''; }")
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    raise e
                    
            label_lower = label_text.lower()
            
            try:
                val = await sel.input_value()
                if val and val.lower() not in ["", "select", "choose"]:
                    selected_text = await sel.evaluate("el => el.options[el.selectedIndex].text")
                    selected_text = selected_text.strip().lower()
                    if selected_text and not any(p in selected_text for p in ["select", "choose", "placeholder"]):
                        continue
            except Exception as e:
                import traceback
                traceback.print_exc()
                raise e
            
            try:
                options = sel.locator("option")
                opt_values = []
                opt_texts = []
                o_count = await options.count()
                for o in range(o_count):
                    opt_values.append(await options.nth(o).get_attribute("value"))
                    o_text = await options.nth(o).inner_text()
                    opt_texts.append(o_text.strip().lower())
                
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
                    await sel.select_option(value=selected_val)
                else:
                    ans = question_engine.answer_question(label_text, self.profile, self.resume_data, self.exp_years)
                    matched_opt = None
                    for v, txt in zip(opt_values, opt_texts):
                        if ans.lower() in txt.lower() or txt.lower() in ans.lower():
                            matched_opt = v
                            break
                    if matched_opt:
                        await sel.select_option(value=matched_opt)
                    else:
                        if len(opt_values) > 1:
                            await sel.select_option(value=opt_values[1])
            except Exception as e:
                logger.error(f"Failed to handle select dropdown: {e}")

        # 6. Handle Checkboxes
        checkboxes = modal.locator("input[type='checkbox']")
        chk_count = await checkboxes.count()
        for i in range(chk_count):
            chk = checkboxes.nth(i)
            if not await chk.is_checked():
                try:
                    await self.safe_click(page, chk, timeout=2000)
                except Exception as e:
                    logger.warning(f"Could not check checkbox: {e}")

    async def ask_user_for_field(self, page, label_text, element=None):
        print("\n" + "!"*60)
        print(f"ALERT: User input required for field: '{label_text}'")
        print("Please fill it directly in the Edge browser window (60s timeout)...")
        print("!"*60)
        self.play_alert()
        
        if not element:
            await asyncio.sleep(5)
            return
            
        # Poll the element in the browser for up to 60 seconds to see if the user fills it
        for _ in range(30):
            await asyncio.sleep(2)
            active_page = await self.ensure_page_active(page)
            if not active_page:
                break
            try:
                tag_name = await element.evaluate("el => el.tagName.toLowerCase()")
                if tag_name == "select":
                    val = await element.evaluate("el => el.value")
                    if val and val not in ["", "select", "choose"]:
                        logger.info(f"User selected value '{val}' for dropdown in browser.")
                        break
                else:
                    val = await element.input_value()
                    if val.strip():
                        logger.info(f"User filled text value '{val}' in browser.")
                        break
            except Exception:
                break

def update_active_run_ipc(status, current_job, start_ts=None):
    try:
        import time
        import json
        os.makedirs("storage/logs", exist_ok=True)
        ipc_path = "storage/logs/active_run.json"
        
        # Load existing start_ts if not provided
        if not start_ts and os.path.exists(ipc_path):
            try:
                with open(ipc_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    start_ts = data.get("start_ts", time.time())
            except Exception:
                start_ts = time.time()
        elif not start_ts:
            start_ts = time.time()
            
        payload = {
            "status": status,
            "current_job": current_job,
            "start_ts": start_ts,
            "last_update_ts": time.time()
        }
        with open(ipc_path, "w", encoding="utf-8") as f:
            json.dump(payload, f)
    except Exception as e:
        logger.warning(f"update_active_run_ipc failed: {e}")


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
    asyncio.run(agent.run())
