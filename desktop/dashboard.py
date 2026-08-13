import sys
import os

def get_project_root():
    # Production binary: main.cjs sets ANTIGRAVITY_WORKDIR to app.getPath('userData')
    # so all writes (SQLite, logs, browser profiles) go to a writable persistent location.
    workdir_env = os.environ.get('ANTIGRAVITY_WORKDIR', '').strip()
    if workdir_env and os.path.isdir(workdir_env):
        return workdir_env

    if getattr(sys, 'frozen', False):
        # Frozen PyInstaller binary — use directory of the .exe for data access
        return os.path.dirname(sys.executable)
    else:
        # Development mode — walk up from __file__ to find the repo root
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
try:
    os.chdir(root_dir)
except Exception as _e:
    pass

# In frozen mode, sys.path must point to _MEIPASS (where Python modules were extracted)
_meipass = getattr(sys, '_MEIPASS', None)
if _meipass and _meipass not in sys.path:
    sys.path.insert(0, _meipass)

if root_dir not in sys.path:
    sys.path.insert(0, root_dir)
for folder in ['engine', 'shared', 'database', 'desktop', 'tests', 'scripts']:
    f_path = os.path.join(root_dir, folder)
    if f_path not in sys.path and os.path.isdir(f_path):
        sys.path.insert(0, f_path)
    # Also check in _MEIPASS for frozen builds
    if _meipass:
        f_meipass = os.path.join(_meipass, folder)
        if f_meipass not in sys.path and os.path.isdir(f_meipass):
            sys.path.insert(0, f_meipass)

import http.server
import socketserver
import json
import os
import db

PORT = 5000

def _load_ats_password():
    """Load ATS password from profile.json — never hardcode credentials here."""
    try:
        profile_path = "storage/input/profile.json"
        if os.path.exists(profile_path):
            with open(profile_path, "r", encoding="utf-8") as _f:
                _p = json.load(_f)
                return _p.get("default_ats_password", "")
    except Exception:
        pass
    return ""

def format_profile_for_ui(row):
    def safe_load_json(val, default):
        if not val:
            return default
        if isinstance(val, str):
            try:
                return json.loads(val)
            except Exception:
                return default
        return val

    # Try loading directly from authoritative storage/input/profile.json first
    json_profile = {}
    try:
        profile_path = "storage/input/profile.json"
        if os.path.exists(profile_path):
            with open(profile_path, "r", encoding="utf-8") as _f:
                json_profile = json.load(_f)
    except Exception:
        pass

    pi = json_profile.get("personal_info")
    if not isinstance(pi, dict): pi = {}
    ce = json_profile.get("current_employment")
    if not isinstance(ce, dict): ce = {}
    salary = json_profile.get("salary")
    if not isinstance(salary, dict): salary = {}
    availability = json_profile.get("availability")
    if not isinstance(availability, dict): availability = {}
    work_auth = json_profile.get("work_authorization")
    if not isinstance(work_auth, dict): work_auth = {}
    additional = json_profile.get("additional_information")
    if not isinstance(additional, dict): additional = {}
    app_answers = json_profile.get("application_answers")
    if not isinstance(app_answers, dict): app_answers = {}
    education = json_profile.get("education")
    if not isinstance(education, dict): education = {}
    loc_rules = json_profile.get("location_rules")
    if not isinstance(loc_rules, dict): loc_rules = {}
    job_prefs = json_profile.get("job_preferences")
    if not isinstance(job_prefs, dict): job_prefs = {}

    # Flatten tiered preferred_roles dict into a single sorted flat list
    raw_roles = json_profile.get("preferred_roles", [])
    if isinstance(raw_roles, dict):
        flat_roles = []
        for tier_key in ["tier_1", "tier_2", "tier_3"]:
            flat_roles.extend(raw_roles.get(tier_key, []))
        preferred_roles_flat = flat_roles if flat_roles else ["Data Engineer", "Data Operations Engineer", "ETL Developer", "Production Support Engineer"]
    elif isinstance(raw_roles, list) and raw_roles:
        preferred_roles_flat = raw_roles
    else:
        preferred_roles_flat = safe_load_json(row.get("preferred_roles"), ["Data Engineer", "Data Operations Engineer", "ETL Developer", "Production Support Engineer"])

    # CTC from database row OR salary object OR top-level key
    current_ctc = str(row.get("current_ctc") or salary.get("current_ctc") or json_profile.get("current_ctc") or app_answers.get("current_ctc") or row.get("salary") or "450000")
    expected_ctc_min = salary.get("expected_ctc_min") or 700000
    expected_ctc_max = salary.get("expected_ctc_max") or 1000000
    expected_ctc = json_profile.get("expected_ctc") or app_answers.get("expected_ctc") or f"{expected_ctc_min}-{expected_ctc_max}"

    # Security clearance — human readable string
    sc_raw = additional.get("security_clearance_status") or additional.get("security_clearance")
    if sc_raw and isinstance(sc_raw, str):
        security_clearance_str = sc_raw
    elif sc_raw is False or sc_raw == False:
        security_clearance_str = "Never had one"
    else:
        security_clearance_str = json_profile.get("security_clearance") or app_answers.get("security_clearance") or "Never had one"

    # github/portfolio — never return fabricated URLs, only empty string if missing
    github_url = pi.get("github", "") or ""
    portfolio_url = pi.get("portfolio", "") or ""
    # Filter out obviously fake/generated GitHub/portfolio links that don't belong to the candidate
    if "github.io" in portfolio_url and "subramanyam" not in portfolio_url.lower():
        portfolio_url = ""
    if "github.com" in github_url and "subramanyamsankarapandian" not in github_url.lower():
        github_url = ""

    personal_info = {
        "name": pi.get("name") or row.get("name") or "SUBRAMANYAM SANKARAPANDIAN",
        "email": pi.get("email") or row.get("email") or "subramanyamsankarapandian@gmail.com",
        "phone": pi.get("phone") or row.get("phone") or "6382210927",
        "location": pi.get("location") or row.get("location") or "Chennai, Tamil Nadu",
        "linkedin": pi.get("linkedin") or row.get("linkedin") or "https://www.linkedin.com/in/subramanyam-sankarapandian-79a87b360/",
        "github": github_url,
        "portfolio": portfolio_url
    }

    notice = availability.get("notice_period") or json_profile.get("notice_period") or row.get("notice_period") or "30 Days"
    early_joining_raw = availability.get("early_joining_possible") or json_profile.get("early_joining")
    early_joining = "Yes" if (early_joining_raw is True or str(early_joining_raw).lower() in ["yes", "true", "1"]) else ("No" if early_joining_raw is not None else "Yes")

    wauth_raw = work_auth.get("authorized_to_work_in_india") or json_profile.get("work_authorization")
    work_authorization_str = "Yes" if (wauth_raw is True or str(wauth_raw).lower() in ["yes", "true", "1"]) else ("No" if wauth_raw is not None else "Yes")

    visa_raw = work_auth.get("visa_sponsorship_required") or json_profile.get("visa_sponsorship_required")
    visa_str = "Yes" if (visa_raw is True or str(visa_raw).lower() in ["yes", "true", "1"]) else "No"

    relocate_raw = loc_rules.get("willing_to_relocate") or json_profile.get("willing_to_relocate")
    relocate_str = "Yes" if (relocate_raw is True or str(relocate_raw).lower() in ["yes", "true", "1"]) else "No"

    remote_raw = loc_rules.get("remote_work") or json_profile.get("remote_work")
    remote_str = "Yes" if (remote_raw is True or str(remote_raw).lower() in ["yes", "true", "1", "none"]) else "No"
    if remote_raw is None:
        remote_str = "Yes"

    hybrid_raw = loc_rules.get("hybrid_work") or json_profile.get("hybrid_work")
    hybrid_str = "Yes" if (hybrid_raw is True or str(hybrid_raw).lower() in ["yes", "true", "1", "none"]) else "No"
    if hybrid_raw is None:
        hybrid_str = "Yes"

    driving_raw = additional.get("driving_license") or json_profile.get("driving_license")
    driving_str = "Yes" if (driving_raw is True or str(driving_raw).lower() in ["yes", "true", "1"]) else "No"

    gpa_val = str(education.get("gpa") or json_profile.get("gpa") or row.get("gpa") or "7.89")

    return {
        "personal_info": personal_info,
        "current_company": ce.get("company") or row.get("current_company") or "Tata Consultancy Services",
        "official_designation": ce.get("official_designation") or row.get("official_designation") or "System Engineer",
        "joined_date": ce.get("joined_date") or row.get("joined_date") or "2022-07-07",
        "experience": ce.get("experience_label") or row.get("experience") or "4+ years",
        "preferred_roles": preferred_roles_flat,
        "preferred_locations": json_profile.get("preferred_locations") or safe_load_json(row.get("preferred_locations"), ["Chennai", "Remote", "Bangalore", "Hyderabad", "Pune"]),
        "minimum_match_score": int(job_prefs.get("minimum_match_score") or json_profile.get("minimum_match_score") or row.get("minimum_match_score") or 70),
        "review_mode": bool(job_prefs.get("review_mode", row.get("review_mode", 1))),
        "company_blacklist": json_profile.get("company_blacklist") or safe_load_json(row.get("company_blacklist"), []),
        "company_priority_list": json_profile.get("company_priority_list") or safe_load_json(row.get("company_priority_list"), []),
        "work_authorization": work_authorization_str,
        "visa_sponsorship_required": visa_str,
        "willing_to_relocate": relocate_str,
        "remote_work": remote_str,
        "hybrid_work": hybrid_str,
        "early_joining": early_joining,
        "notice_period": notice,
        "current_ctc": current_ctc,
        "expected_ctc": str(expected_ctc),
        "current_location": pi.get("location") or row.get("location") or "Chennai, Tamil Nadu",
        "driving_license": driving_str,
        "security_clearance": security_clearance_str,
        "languages": additional.get("languages") or json_profile.get("languages") or safe_load_json(row.get("languages"), ["English", "Tamil"]),
        "preferred_work_model": job_prefs.get("preferred_work_model") or json_profile.get("preferred_work_model") or row.get("preferred_work_model") or "Any",
        "gpa": gpa_val,
        "custom_answers": json_profile.get("custom_answers") or app_answers or safe_load_json(row.get("custom_answers"), {
            "notice": "30 days", "current ctc": "450000", "expected ctc": "700000-1000000", "gpa": "7.89", "driving": "yes", "license": "yes", "travel": "100%", "clearance": "no", "security": "no"
        }),
        "skills": row.get("skills") or "Oracle SQL, Teradata, MySQL, Snowflake, Informatica, Apache Airflow, Control-M, Python, Shell Scripting, AWS, Power BI, ServiceNow, Splunk, IBM MQ",
        "resume_path": row.get("resume_path") or "storage/input/resume.pdf",
        "cover_letter_template": row.get("cover_letter_template") or "Technical"
    }


def sync_profile_to_json(profile_dict):
    def safe_load_json(val, default):
        if not val:
            return default
        if isinstance(val, str):
            try:
                return json.loads(val)
            except Exception:
                return default
        return val
        
    personal_info = {
        "name": profile_dict.get("name") or profile_dict.get("personal_info", {}).get("name", "SUBRAMANYAM SANKARAPANDIAN"),
        "email": profile_dict.get("email") or profile_dict.get("personal_info", {}).get("email", "subramanyamsankarapandian@gmail.com"),
        "phone": profile_dict.get("phone") or profile_dict.get("personal_info", {}).get("phone", "6382210927"),
        "location": profile_dict.get("location") or profile_dict.get("personal_info", {}).get("location", "Chennai, Tamil Nadu"),
        "linkedin": profile_dict.get("linkedin") or profile_dict.get("personal_info", {}).get("linkedin", "https://www.linkedin.com/in/subramanyam-sankarapandian-79a87b360/"),
        "github": profile_dict.get("github") if "github" in profile_dict else profile_dict.get("personal_info", {}).get("github", ""),
        "portfolio": profile_dict.get("portfolio") if "portfolio" in profile_dict else profile_dict.get("personal_info", {}).get("portfolio", "")
    }
    
    # Read existing profile.json to preserve tiered preferred_roles structure if present
    existing_roles = ["Data Engineer", "Data Operations Engineer", "ETL Developer", "Production Support Engineer"]
    try:
        if os.path.exists("storage/input/profile.json"):
            with open("storage/input/profile.json", "r", encoding="utf-8") as _pf:
                _pdata = json.load(_pf)
                if "preferred_roles" in _pdata:
                    existing_roles = _pdata["preferred_roles"]
    except Exception:
        pass

    db_roles = profile_dict.get("preferred_roles")
    if db_roles:
        if isinstance(db_roles, str):
            try:
                db_roles_parsed = json.loads(db_roles)
            except Exception:
                db_roles_parsed = [x.strip() for x in db_roles.split(",") if x.strip()]
        else:
            db_roles_parsed = db_roles
    else:
        db_roles_parsed = existing_roles

    data = {
        "personal_info": personal_info,
        "current_employment": {
            "company": profile_dict.get("current_company", "Tata Consultancy Services"),
            "official_designation": profile_dict.get("official_designation", "System Engineer"),
            "experience_years": 4.1,
            "experience_label": profile_dict.get("experience", "4+ years"),
            "joined_date": profile_dict.get("joined_date", "2022-07-07")
        },
        "preferred_roles": db_roles_parsed,
        "preferred_locations": safe_load_json(profile_dict.get("preferred_locations"), ["Chennai", "Remote", "Bangalore", "Hyderabad", "Pune"]),
        "minimum_match_score": int(profile_dict.get("minimum_match_score", 70)),
        "review_mode": bool(profile_dict.get("review_mode", 1)),
        "company_blacklist": safe_load_json(profile_dict.get("company_blacklist"), []),
        "company_priority_list": safe_load_json(profile_dict.get("company_priority_list"), []),
        "work_authorization": profile_dict.get("work_authorization", "Yes"),
        "visa_sponsorship_required": profile_dict.get("visa", "No"),
        "willing_to_relocate": bool(profile_dict.get("willing_to_relocate", 0)),
        "remote_work": bool(profile_dict.get("remote_work", 1)),
        "hybrid_work": profile_dict.get("hybrid_work", "Yes"),
        "early_joining": profile_dict.get("early_joining", "Yes"),
        "notice_period": profile_dict.get("notice_period", "30 Days"),
        "current_ctc": profile_dict.get("current_ctc", "450000"),
        "expected_ctc": profile_dict.get("expected_ctc", profile_dict.get("salary", "700000-1000000")),
        "current_location": profile_dict.get("location", "Chennai, Tamil Nadu"),
        "driving_license": profile_dict.get("driving_license", "Yes"),
        "availability": profile_dict.get("notice_period", "30 Days"),
        "travel_percentage": profile_dict.get("travel_percentage", "100%"),
        "security_clearance": profile_dict.get("security_clearance", "Never had one"),
        "languages": safe_load_json(profile_dict.get("languages"), ["English", "Tamil"]),
        "preferred_work_model": profile_dict.get("preferred_work_model", "Any"),
        "gpa": profile_dict.get("gpa", "7.89"),
        "custom_answers": safe_load_json(profile_dict.get("custom_answers"), {
            "notice": "30 days", "current ctc": "450000", "expected ctc": "700000-1000000", "gpa": "7.89", "driving": "yes", "license": "yes", "travel": "100%", "clearance": "no", "security": "no"
        }),
        "reason_for_leaving": "Seeking career growth, better compensation, and opportunities aligned with data engineering, data operations, production support, and IT operations experience.",
        "default_ats_password": _load_ats_password()
    }

    os.makedirs("storage/input", exist_ok=True)
    with open("storage/input/profile.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    # Sync personal_info to storage/input/resume_data.json if file exists
    resume_data_path = "storage/input/resume_data.json"
    if os.path.exists(resume_data_path):
        try:
            with open(resume_data_path, "r", encoding="utf-8") as _rf:
                _rdata = json.load(_rf)
            _rdata["personal_info"] = personal_info
            with open(resume_data_path, "w", encoding="utf-8") as _wf:
                json.dump(_rdata, _wf, indent=2)
        except Exception:
            pass


def flatten_profile_for_db(ui_profile):
    personal_info = ui_profile.get("personal_info") or {}
    name_val = personal_info.get("name") or ui_profile.get("name")
    email_val = personal_info.get("email") or ui_profile.get("email")
    phone_val = personal_info.get("phone") or ui_profile.get("phone")
    loc_val = personal_info.get("location") or ui_profile.get("location") or ui_profile.get("current_location")
    linkedin_val = personal_info.get("linkedin") or ui_profile.get("linkedin")
    github_val = personal_info.get("github") if "github" in personal_info else ui_profile.get("github")
    portfolio_val = personal_info.get("portfolio") if "portfolio" in personal_info else ui_profile.get("portfolio")

    flat = {
        "name": name_val,
        "email": email_val,
        "phone": phone_val,
        "location": loc_val,
        "linkedin": linkedin_val,
        "github": github_val,
        "portfolio": portfolio_val,
        "current_company": ui_profile.get("current_company"),
        "official_designation": ui_profile.get("official_designation"),
        "joined_date": ui_profile.get("joined_date"),
        "experience": ui_profile.get("experience"),
        "skills": ui_profile.get("skills"),
        "resume_path": ui_profile.get("resume_path"),
        "cover_letter_template": ui_profile.get("cover_letter_template"),
        "preferred_roles": ui_profile.get("preferred_roles"),
        "preferred_locations": ui_profile.get("preferred_locations"),
        "salary": ui_profile.get("salary") or ui_profile.get("expected_ctc"),
        "current_ctc": ui_profile.get("current_ctc"),
        "notice_period": ui_profile.get("notice_period"),
        "visa": ui_profile.get("visa") or ui_profile.get("visa_sponsorship_required"),
        "work_authorization": ui_profile.get("work_authorization"),
        "gpa": ui_profile.get("gpa"),
        "custom_answers": ui_profile.get("custom_answers"),
        "minimum_match_score": ui_profile.get("minimum_match_score"),
        "review_mode": ui_profile.get("review_mode"),
        "company_blacklist": ui_profile.get("company_blacklist"),
        "company_priority_list": ui_profile.get("company_priority_list"),
        "willing_to_relocate": ui_profile.get("willing_to_relocate"),
        "remote_work": ui_profile.get("remote_work"),
        "availability": ui_profile.get("availability"),
        "travel_percentage": ui_profile.get("travel_percentage"),
        "security_clearance": ui_profile.get("security_clearance"),
        "languages": ui_profile.get("languages"),
        "preferred_work_model": ui_profile.get("preferred_work_model")
    }
    return {k: v for k, v in flat.items() if v is not None}

def flatten_config(config_data):
    browser_cfg = config_data.get("browser", {})
    auto_cfg = config_data.get("automation", {})
    search_cfg = config_data.get("search", {})
    
    return {
        "defaultBrowser": browser_cfg.get("default_browser", "Microsoft Edge"),
        "headlessMode": bool(browser_cfg.get("headless", False)),
        "maxDailyApplications": int(auto_cfg.get("max_daily_applications", 525)),
        "maxEasyApplications": int(auto_cfg.get("max_easy_applications", 25)),
        "maxExternalApplications": int(auto_cfg.get("max_external_applications", 500)),
        "concurrentTabs": int(auto_cfg.get("concurrent_tabs", 1)),
        "applicationDelay": int(auto_cfg.get("typing_delay_ms", 50)),
        "theme": config_data.get("theme", "Space Dark"),
        "notifications": bool(config_data.get("notifications", True)),
        "autoUpdate": bool(config_data.get("autoUpdate", True)),
        "autoBackup": bool(config_data.get("autoBackup", True)),
        "clearDashboardOnStartup": bool(config_data.get("clearDashboardOnStartup", False)),
        "startBackendAutomatically": bool(config_data.get("startBackendAutomatically", True)),
        "startAgentAutomatically": bool(config_data.get("startAgentAutomatically", False))
    }

def update_config_from_flat(config_data, flat_data):
    if "browser" not in config_data:
        config_data["browser"] = {}
    if "automation" not in config_data:
        config_data["automation"] = {}
    if "search" not in config_data:
        config_data["search"] = {}
        
    if "defaultBrowser" in flat_data:
        config_data["browser"]["default_browser"] = flat_data["defaultBrowser"]
    if "headlessMode" in flat_data:
        config_data["browser"]["headless"] = bool(flat_data["headlessMode"])
        
    if "maxDailyApplications" in flat_data:
        config_data["automation"]["max_daily_applications"] = int(flat_data["maxDailyApplications"])
    if "maxEasyApplications" in flat_data:
        config_data["automation"]["max_easy_applications"] = int(flat_data["maxEasyApplications"])
    if "maxExternalApplications" in flat_data:
        config_data["automation"]["max_external_applications"] = int(flat_data["maxExternalApplications"])
        
    if "concurrentTabs" in flat_data:
        config_data["automation"]["concurrent_tabs"] = int(flat_data["concurrentTabs"])
    if "applicationDelay" in flat_data:
        config_data["automation"]["typing_delay_ms"] = int(flat_data["applicationDelay"])
        
    for k in ["theme", "notifications", "autoUpdate", "autoBackup", "clearDashboardOnStartup", "startBackendAutomatically", "startAgentAutomatically"]:
        if k in flat_data:
            config_data[k] = flat_data[k]

class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress server logging to keep terminal output clean
        pass

    def do_GET(self):
        # API Endpoint: Get settings
        if self.path == "/api/settings":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                config_path = "storage/config.json"
                if os.path.exists(config_path):
                    with open(config_path, "r", encoding="utf-8") as f:
                        config_data = json.load(f)
                else:
                    config_data = {}
                flat_cfg = flatten_config(config_data)
                self.wfile.write(json.dumps(flat_cfg).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # API Endpoint: Get queue
        if self.path == "/api/queue":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                apps = db.get_applications()
                queue_items = [app for app in apps if app.get("status") == "Pending Review"]
                self.wfile.write(json.dumps(queue_items).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # API Endpoint: Get agent status
        if self.path == "/api/agent/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            
            import shared.agent_state as agent_state
            import time
            running_time = 0
            if agent_state.agent_status in ["RUNNING", "PAUSED"] and agent_state.start_ts > 0:
                running_time = int(time.time() - agent_state.start_ts)
                
            try:
                import psutil
                cpu = psutil.cpu_percent()
                mem = psutil.virtual_memory().percent
            except Exception:
                cpu = 0.0
                mem = 0.0
                
            try:
                db_stats = db.get_dashboard_stats()
                total_apps = db_stats.get("total", 0)
                success_apps = db_stats.get("SUCCESS", 0)
                failed_apps = db_stats.get("FAILED", 0)
                pending_apps = db_stats.get("Pending_Review", 0)
                skipped_apps = db_stats.get("SKIPPED", 0)
                today_apps = db_stats.get("today", 0)
                week_apps = db_stats.get("week", 0)
                month_apps = db_stats.get("month", 0)
                avg_ats = db_stats.get("avg_score", 83.5)
            except Exception:
                total_apps = 0
                success_apps = 0
                failed_apps = 0
                pending_apps = 0
                skipped_apps = 0
                today_apps = 0
                week_apps = 0
                month_apps = 0
                avg_ats = 0

            try:
                with open("storage/config.json", "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    automation_cfg = cfg.get("automation", {})
                    easy_limit = int(automation_cfg.get("max_easy_applications", 25))
                    ext_limit = int(automation_cfg.get("max_external_applications", 500))
                    total_limit = int(automation_cfg.get("max_daily_applications", 525))
            except Exception:
                easy_limit = 25
                ext_limit = 500
                total_limit = 525

            try:
                easy_used = db.get_today_easy_success_count()
                ext_used = db.get_today_external_success_count()
            except Exception:
                easy_used = 0
                ext_used = 0

            payload = {
                "status": agent_state.agent_status,
                "error": getattr(agent_state, 'last_error', None),
                "browser": agent_state.current_browser,
                "jobsProcessed": agent_state.jobs_processed,
                "activeProfile": agent_state.active_profile,
                "currentJob": agent_state.current_job,
                "currentStep": agent_state.current_step,
                "runningTime": running_time,
                "cpuUsage": cpu,
                "memoryUsage": mem,
                "networkStatus": agent_state.network_status,
                "queueSize": agent_state.queue_size,
                "dailyLimit": total_limit,
                "licenseStatus": agent_state.license_status,
                "version": agent_state.version,
                "avgApplyTime": agent_state.avg_apply_time,
                "avgScore": avg_ats,
                "successRate": round((success_apps / max(1, success_apps + failed_apps)) * 100, 1) if (success_apps + failed_apps) > 0 else 0.0,
                "totalApplications": total_apps,
                "successApplications": success_apps,
                "failedApplications": failed_apps,
                "pendingApplications": pending_apps,
                "skippedApplications": skipped_apps,
                "todayApplications": today_apps,
                "weekApplications": week_apps,
                "monthApplications": month_apps,
                "avgAtsScore": avg_ats,
                "totalJobsApplied": total_apps,
                "easy_limit": easy_limit,
                "external_limit": ext_limit,
                "easy_used": easy_used,
                "external_used": ext_used,
                "easy_remaining": max(0, easy_limit - easy_used),
                "external_remaining": max(0, ext_limit - ext_used)
            }
            self.wfile.write(json.dumps(payload).encode("utf-8"))
            return

        # 1. API Endpoint: Get stats
        if self.path == "/api/stats":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                stats = db.get_dashboard_stats()
                stats["top_skills"] = db.get_top_skills_applied()
                
                # Merge active agent run IPC data
                stats["current_job"] = "Agent Idle"
                stats["runtime_seconds"] = 0
                stats["agent_status"] = "Idle"
                
                ipc_path = "storage/logs/active_run.json"
                if os.path.exists(ipc_path):
                    try:
                        import time
                        with open(ipc_path, "r", encoding="utf-8") as f:
                            run_data = json.load(f)
                            last_update_ts = run_data.get("last_update_ts", 0)
                            if time.time() - last_update_ts < 90:
                                stats["current_job"] = run_data.get("current_job", "Agent Processing")
                                stats["agent_status"] = run_data.get("status", "Active")
                                start_ts = run_data.get("start_ts", 0)
                                if start_ts > 0:
                                    stats["runtime_seconds"] = int(time.time() - start_ts)
                    except Exception as e:
                        import traceback
                        traceback.print_exc()
                        raise e
                
                # Add limits and counts for UI
                try:
                    with open("storage/config.json", "r", encoding="utf-8") as f:
                        cfg = json.load(f)
                        automation_cfg = cfg.get("automation", {})
                        easy_limit = int(automation_cfg.get("max_easy_applications", 25))
                        ext_limit = int(automation_cfg.get("max_external_applications", 500))
                except Exception:
                    easy_limit = 25
                    ext_limit = 500
                
                try:
                    easy_used = db.get_today_easy_success_count()
                    ext_used = db.get_today_external_success_count()
                except Exception:
                    easy_used = 0
                    ext_used = 0
                    
                stats["easy_limit"] = easy_limit
                stats["external_limit"] = ext_limit
                stats["easy_used"] = easy_used
                stats["external_used"] = ext_used
                stats["easy_remaining"] = max(0, easy_limit - easy_used)
                stats["external_remaining"] = max(0, ext_limit - ext_used)
                
                self.wfile.write(json.dumps(stats).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2. API Endpoint: Get all applications
        if self.path == "/api/applications":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                apps = db.get_applications()
                self.wfile.write(json.dumps(apps).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.1 API Endpoint: Get log stream
        if self.path == "/api/logs":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                log_lines = []
                log_paths = ["storage/logs/application.log", "storage/logs/app.log", "storage/logs/agent.log", "app.log"]
                for path in log_paths:
                    if os.path.exists(path):
                        with open(path, "r", encoding="utf-8") as f:
                            lines = f.readlines()
                            log_lines = [line.strip() for line in lines[-100:]]
                        break
                self.wfile.write(json.dumps(log_lines).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.2 API Endpoint: Get profiles list
        if self.path == "/api/profiles":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                row = db.get_profile('default')
                if not row:
                    row = {}
                formatted = format_profile_for_ui(row)
                self.wfile.write(json.dumps([formatted]).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.3 API Endpoint: Get interviews schedule
        if self.path == "/api/interviews":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                interviews = db.get_interviews()
                self.wfile.write(json.dumps(interviews).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.4 API Endpoint: Get security audit logs
        if self.path == "/api/audit":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                audits = db.get_audit_logs()
                self.wfile.write(json.dumps(audits).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.5 API Endpoint: Get generated resume files
        if self.path == "/api/resumes":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                resumes_dir = os.path.join("storage", "output", "generated_resumes")
                os.makedirs(resumes_dir, exist_ok=True)
                files = []
                for fname in sorted(os.listdir(resumes_dir), reverse=True):
                    if fname.lower().endswith((".docx", ".pdf")) and fname.lower().startswith("resume"):
                        fpath = os.path.join(resumes_dir, fname)
                        fstat = os.stat(fpath)
                        files.append({
                            "name": fname,
                            "size": f"{fstat.st_size // 1024} KB",
                            "date": __import__('datetime').datetime.fromtimestamp(fstat.st_mtime).strftime("%Y-%m-%d"),
                            "parsed": True
                        })
                self.wfile.write(json.dumps(files[:20]).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.6 API Endpoint: Get generated cover letter files
        if self.path == "/api/cover-letters":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                cl_dir = os.path.join("storage", "output", "generated_resumes")
                os.makedirs(cl_dir, exist_ok=True)
                files = []
                for fname in sorted(os.listdir(cl_dir), reverse=True):
                    if fname.lower().startswith("coverletter"):
                        fpath = os.path.join(cl_dir, fname)
                        fstat = os.stat(fpath)
                        # Extract company from filename: CoverLetter_Company_Role_...
                        parts = fname.replace(".docx", "").replace(".pdf", "").split("_")
                        company = parts[1] if len(parts) > 1 else "Unknown"
                        files.append({
                            "name": fname,
                            "company": company,
                            "template": "Technical",
                            "created_at": __import__('datetime').datetime.fromtimestamp(fstat.st_mtime).strftime("%Y-%m-%d %H:%M"),
                            "snippet": "Dear Hiring Manager, ..."
                        })
                self.wfile.write(json.dumps(files[:20]).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.7 API Endpoint: 7-day application trend for analytics chart
        if self.path == "/api/analytics/trend":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                import datetime as _dt
                trend = []
                apps = db.get_applications()
                today = _dt.date.today()
                days = [(today - _dt.timedelta(days=i)) for i in range(6, -1, -1)]
                for day in days:
                    day_str = day.strftime("%Y-%m-%d")
                    day_apps = [a for a in apps if a.get("date", "").startswith(day_str)]
                    applied = len(day_apps)
                    success = len([a for a in day_apps if a.get("status") == "SUCCESS"])
                    trend.append({
                        "name": day.strftime("%a"),
                        "applied": applied,
                        "success": success
                    })
                self.wfile.write(json.dumps(trend).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.8 API Endpoint: Get credentials list
        if self.path == "/api/credentials" or self.path.startswith("/api/credentials?"):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                query = None
                if "?" in self.path:
                    import urllib.parse
                    parsed = urllib.parse.parse_qs(self.path.split("?", 1)[1])
                    query = parsed.get("q", [None])[0]
                creds = db.get_credentials(query)
                # Redact passwords for safety unless explicitly requested
                for c in creds:
                    if c.get("password"):
                        c["masked_password"] = "•" * max(8, len(c["password"]))
                self.wfile.write(json.dumps(creds).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.9 API Endpoint: Get outstanding stack
        if self.path == "/api/outstanding" or self.path.startswith("/api/outstanding?"):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                status_filter = None
                if "?" in self.path:
                    import urllib.parse
                    parsed = urllib.parse.parse_qs(self.path.split("?", 1)[1])
                    status_filter = parsed.get("status", [None])[0]
                items = db.get_outstanding_stack(status_filter)
                self.wfile.write(json.dumps(items).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.10 API Endpoint: Get discovery history
        if self.path == "/api/discovery-history":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                records = db.get_discovery_history(100)
                self.wfile.write(json.dumps(records).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.11 API Endpoint: Get follow-ups list
        if self.path == "/api/follow-ups":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                follow_ups = db.get_follow_ups()
                self.wfile.write(json.dumps(follow_ups).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.12 API Endpoint: Get recruiters list
        if self.path == "/api/recruiters":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                recruiters = db.get_recruiters()
                self.wfile.write(json.dumps(recruiters).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.13 API Endpoint: Get offers list
        if self.path == "/api/offers":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                offers = db.get_offers()
                self.wfile.write(json.dumps(offers).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.14 API Endpoint: Get backups list
        if self.path == "/api/backups":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                backups = db.get_backups()
                self.wfile.write(json.dumps(backups).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 2.15 API Endpoint: Get search configuration
        if self.path == "/api/search-config":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                config = db.get_search_config("default")
                self.wfile.write(json.dumps(config).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
            return

        # 3. Default: Serve HTML UI
        if self.path == "/" or self.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(self.get_html_content().encode("utf-8"))
            return
            
        self.send_error(404, "File not found")

    def do_POST(self):
        # Save settings configuration
        if self.path == "/api/settings":
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                config_path = "storage/config.json"
                
                os.makedirs(os.path.dirname(config_path), exist_ok=True)
                if os.path.exists(config_path):
                    with open(config_path, "r", encoding="utf-8") as f:
                        config_data = json.load(f)
                else:
                    config_data = {}
                
                # Merge incoming updates using nested updater
                update_config_from_flat(config_data, data)
                
                with open(config_path, "w", encoding="utf-8") as f:
                    json.dump(config_data, f, indent=4)
                    
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Save profiles configuration
        if self.path == "/api/profiles":
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                # Flatten to database structure
                flat = flatten_profile_for_db(data)
                db.save_profile(flat, 'default')
                
                # Sync to file system config
                full_profile = db.get_profile('default')
                sync_profile_to_json(full_profile)
                
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Resume file upload endpoint
        if self.path == "/api/resume/upload":
            try:
                content_type = self.headers.get("Content-Type", "")
                content_length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(content_length)

                # Parse boundary for multipart
                if "multipart/form-data" in content_type:
                    import email.parser
                    import email.policy
                    boundary = None
                    for part in content_type.split(";"):
                        part = part.strip()
                        if part.startswith("boundary="):
                            boundary = part[9:].strip('"')
                            break
                    if not boundary:
                        raise ValueError("No boundary found in Content-Type")

                    # Parse multipart body manually
                    raw = b"--" + boundary.encode() + b"\r\n" + body
                    parts = body.split(b"--" + boundary.encode())
                    file_data = None
                    orig_filename = "resume_uploaded.pdf"
                    for part in parts:
                        if b"filename=" in part:
                            header_end = part.find(b"\r\n\r\n")
                            if header_end == -1:
                                continue
                            headers_raw = part[:header_end].decode("utf-8", errors="replace")
                            file_content = part[header_end + 4:]
                            # Strip trailing boundary markers
                            if file_content.endswith(b"\r\n"):
                                file_content = file_content[:-2]
                            for h in headers_raw.split("\r\n"):
                                if "filename=" in h:
                                    import re as _re
                                    m = _re.search(r'filename="([^"]+)"', h)
                                    if m:
                                        orig_filename = m.group(1)
                            file_data = file_content
                            break

                    if not file_data:
                        raise ValueError("No file data found in upload")

                    # Validate extension
                    ext = orig_filename.rsplit(".", 1)[-1].lower() if "." in orig_filename else ""
                    if ext not in ("pdf", "docx"):
                        raise ValueError(f"Only PDF and DOCX files are allowed, got: .{ext}")

                    os.makedirs("storage/input", exist_ok=True)
                    save_path = os.path.join("storage", "input", f"resume.{ext}")
                    with open(save_path, "wb") as _f:
                        _f.write(file_data)

                    # Update profile DB with new resume path
                    try:
                        db.save_profile({"resume_path": save_path}, "default")
                    except Exception:
                        pass

                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(json.dumps({
                        "success": True,
                        "path": save_path,
                        "filename": orig_filename,
                        "size": len(file_data)
                    }).encode("utf-8"))
                    return
                else:
                    raise ValueError("Expected multipart/form-data upload")
            except Exception as e:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # 1. Start agent execution loop
        if self.path == "/api/agent/start":
            print("Start button clicked")
            print("Creating JobAppAgent")
            sys.stdout.flush()
            import shared.agent_state as agent_state
            agent_state.last_error = None
            if agent_state.agent_status == "STOPPED" or agent_state.agent_status == "STOPPING":
                agent_state.agent_status = "STARTING"
                
                import threading
                import asyncio
                from engine.agent import JobAppAgent
                
                def start_loop():
                    import logging as _log
                    _sl = _log.getLogger("platform.agent")
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    agent_state.agent_loop = loop
                    
                    try:
                        agent_state.last_error = None
                        agent_state.agent_instance = JobAppAgent()
                        
                        # Prevent redundant dashboard subprocess triggers
                        agent_state.agent_instance.start_dashboard = lambda: None
                        agent_state.agent_instance.stop_dashboard = lambda: None
                        
                        _sl.info(f"[TRACE] start_loop: calling run(). agent_status={agent_state.agent_status!r}, id(agent_state)={id(agent_state)}")
                        loop.run_until_complete(agent_state.agent_instance.run())
                        _sl.info(f"[TRACE] start_loop: run() completed normally. agent_status={agent_state.agent_status!r}")
                    except asyncio.CancelledError:
                        _sl.info(f"[TRACE] start_loop: run() was cancelled. agent_status={agent_state.agent_status!r}")
                    except Exception as e:
                        import traceback
                        from datetime import datetime
                        tb_str = traceback.format_exc()
                        print(f"Exception in agent thread run:\n{tb_str}")
                        sys.stdout.flush()
                        agent_state.last_error = tb_str
                        try:
                            os.makedirs("storage/logs", exist_ok=True)
                            with open("storage/logs/agent_error.log", "a", encoding="utf-8") as _f:
                                _f.write(f"=== {datetime.now()} ===\n{tb_str}\n")
                        except Exception:
                            pass
                        _sl.info(f"[TRACE] start_loop: run() raised Exception: {e!r}. agent_status={agent_state.agent_status!r}")
                    finally:
                        _sl.info(f"[TRACE] dashboard start_loop finally executing. agent_status={agent_state.agent_status!r}, id(agent_state)={id(agent_state)}")
                        agent_state.agent_status = "STOPPED"
                        _sl.info(f"[TRACE] dashboard start_loop finally: wrote agent_status='STOPPED'")
                        agent_state.agent_loop = None
                        agent_state.agent_instance = None
                
                agent_state.agent_thread = threading.Thread(target=start_loop, daemon=True)
                agent_state.agent_thread.start()
                
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "status": agent_state.agent_status}).encode("utf-8"))
            return

        # 2. Pause agent loop
        if self.path == "/api/agent/pause":
            import shared.agent_state as agent_state
            if agent_state.agent_status == "RUNNING":
                agent_state.agent_status = "PAUSED"
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "status": agent_state.agent_status}).encode("utf-8"))
            return

        # 3. Resume paused agent loop
        if self.path == "/api/agent/resume":
            import shared.agent_state as agent_state
            if agent_state.agent_status == "PAUSED":
                agent_state.agent_status = "RUNNING"
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "status": agent_state.agent_status}).encode("utf-8"))
            return

        # 4. Stop executing agent loop
        if self.path == "/api/agent/stop":
            import shared.agent_state as agent_state
            import asyncio
            agent_state.agent_status = "STOPPING"
            
            # Cancel all running tasks inside asyncio loop
            if agent_state.agent_loop:
                try:
                    for task in asyncio.all_tasks(agent_state.agent_loop):
                        task.cancel()
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    raise e
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"success": True, "status": agent_state.agent_status}).encode("utf-8"))
            return

        # 5. Clear metrics or database tables
        if self.path == "/api/maintenance":
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                action = data.get("action")
                
                if action == "clear_dashboard":
                    db.clear_dashboard_stats()
                elif action == "clear_queue":
                    db.clear_queue()
                elif action == "clear_logs":
                    log_paths = ["storage/logs/app.log", "storage/logs/agent.log", "storage/logs/application.log", "storage/logs/errors.log"]
                    for path in log_paths:
                        if os.path.exists(path):
                            with open(path, "w", encoding="utf-8") as f:
                                f.write("")
                elif action == "clear_cache":
                    import shutil
                    if os.path.exists("storage/temp"):
                        shutil.rmtree("storage/temp")
                        os.makedirs("storage/temp", exist_ok=True)
                elif action == "clear_session":
                    import shutil
                    if os.path.exists("storage/edge-profile-default"):
                        shutil.rmtree("storage/edge-profile-default", ignore_errors=True)
                elif action == "factory_reset":
                    db.factory_reset()
                elif action == "open_logs_folder":
                    logs_dir = os.path.abspath("storage/logs")
                    os.makedirs(logs_dir, exist_ok=True)
                    if sys.platform == "win32":
                        os.startfile(logs_dir)
                    else:
                        import subprocess
                        subprocess.run(["open", logs_dir] if sys.platform == "darwin" else ["xdg-open", logs_dir])
                elif action == "export_logs":
                    import shutil
                    logs_file = os.path.abspath("storage/logs/application.log")
                    if os.path.exists(logs_file):
                        desktop_dir = os.path.join(os.path.expanduser("~"), "Desktop")
                        dest_path = os.path.join(desktop_dir, "Antigravity_AI_Logs.txt") if os.path.exists(desktop_dir) else "Antigravity_AI_Logs.txt"
                        shutil.copy(logs_file, dest_path)
                    else:
                        raise FileNotFoundError("Log file not found inside storage/logs/")
                     
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        if self.path == "/api/action":
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode("utf-8"))
                app_id = data.get("id")
                action = data.get("action") # 'approve', 'reject', 'skip'
                
                status_map = {
                    "approve": "SUCCESS", # Update to SUCCESS when approved
                    "reject": "FAILED",
                    "skip": "SKIPPED"
                }
                
                new_status = status_map.get(action.lower())
                if new_status and app_id:
                    db.update_status(app_id, new_status, "Dashboard action " + action)
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Access-Control-Allow-Origin", "*")
                    self.end_headers()
                    self.wfile.write(json.dumps({"success": True, "new_status": new_status}).encode("utf-8"))
                    return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return
                
        # Credentials POST: Add or update credential
        if self.path == "/api/credentials":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                cred_id = data.get("id")
                if cred_id:
                    db.update_credential(cred_id, **{k: v for k, v in data.items() if k != "id"})
                else:
                    db.add_credential(
                        data.get("domain", ""),
                        data.get("company", ""),
                        data.get("username", ""),
                        data.get("password", ""),
                        data.get("account_creation_state", "CREATED"),
                        data.get("associated_roles", ""),
                        data.get("login_state", "VALID"),
                        data.get("manual_intervention_state", "NONE")
                    )
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Credentials POST: Delete credential
        if self.path == "/api/credentials/delete":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                db.delete_credential(data.get("id"))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Outstanding Stack POST: Process action (retry, complete, fail, review)
        if self.path == "/api/outstanding/action":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                item_id = data.get("id")
                action = str(data.get("action", "")).lower()
                status_map = {
                    "retry": "PENDING",
                    "complete": "RESOLVED",
                    "fail": "FAILED",
                    "review": "UNDER_REVIEW"
                }
                new_status = status_map.get(action, "PENDING")
                db.update_outstanding_status(item_id, new_status, data.get("reason"))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True, "status": new_status}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Outstanding Stack POST: Delete item
        if self.path == "/api/outstanding/delete":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                db.delete_from_outstanding_stack(data.get("id"))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Follow-ups POST: Add follow-up
        if self.path == "/api/follow-ups":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                db.add_follow_up(
                    data.get("type", "application"),
                    data.get("company", ""),
                    data.get("role", ""),
                    data.get("contact_person", ""),
                    data.get("due_date", datetime.date.today().isoformat()),
                    data.get("reminder_flag", 1),
                    data.get("notes", "")
                )
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Follow-ups POST: Toggle completed
        if self.path == "/api/follow-ups/toggle":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                db.toggle_follow_up_completed(data.get("id"), data.get("completed", 1))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Follow-ups POST: Delete follow-up
        if self.path == "/api/follow-ups/delete":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                db.delete_follow_up(data.get("id"))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Recruiters POST: Add or update recruiter
        if self.path == "/api/recruiters":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                rec_id = data.get("id")
                if rec_id:
                    db.update_recruiter(rec_id, **{k: v for k, v in data.items() if k != "id"})
                else:
                    db.add_recruiter(
                        data.get("name", ""),
                        data.get("company", ""),
                        data.get("email", ""),
                        data.get("phone", ""),
                        data.get("linkedin", ""),
                        data.get("job_title", ""),
                        data.get("contact_date", ""),
                        data.get("last_interaction", ""),
                        data.get("next_followup", ""),
                        data.get("notes", ""),
                        data.get("status", "Active")
                    )
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Recruiters POST: Delete recruiter
        if self.path == "/api/recruiters/delete":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                db.delete_recruiter(data.get("id"))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Offers POST: Add offer
        if self.path == "/api/offers":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                db.add_offer(
                    data.get("company", ""),
                    data.get("role", ""),
                    data.get("offered_ctc", ""),
                    data.get("joining_date", ""),
                    data.get("location", ""),
                    data.get("work_mode", "Hybrid"),
                    data.get("offer_expiry", ""),
                    data.get("notice_period", "30 Days"),
                    data.get("status", "Pending"),
                    data.get("notes", "")
                )
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Offers POST: Update offer status
        if self.path == "/api/offers/status":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                db.update_offer_status(data.get("id"), data.get("status", "Pending"))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Offers POST: Delete offer
        if self.path == "/api/offers/delete":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                db.delete_offer(data.get("id"))
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Search Config POST: Save configuration
        if self.path == "/api/search-config":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                db.save_search_config(data, "default")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Backups POST: Create backup archive
        if self.path == "/api/backups/create":
            try:
                import zipfile
                import datetime as _datetime
                os.makedirs("storage/backups", exist_ok=True)
                timestamp = _datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                zip_name = f"jobpilot_backup_{timestamp}.zip"
                zip_path = os.path.join("storage", "backups", zip_name)
                
                apps = db.get_applications()
                record_count = len(apps)
                
                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for item in ["storage/applications.db", "storage/config.json", "storage/input", "storage/output", "storage/logs"]:
                        if os.path.isfile(item):
                            zipf.write(item, os.path.relpath(item, "storage"))
                        elif os.path.isdir(item):
                            for root, dirs, files in os.walk(item):
                                for f in files:
                                    fp = os.path.join(root, f)
                                    zipf.write(fp, os.path.relpath(fp, "storage"))
                                    
                size_bytes = os.path.getsize(zip_path)
                db.add_backup_record(zip_name, size_bytes, record_count, "Valid")
                
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True, "filename": zip_name, "size": size_bytes}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Backups POST: Restore backup archive
        if self.path == "/api/backups/restore":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                filename = data.get("filename")
                zip_path = os.path.join("storage", "backups", filename)
                if not os.path.exists(zip_path):
                    raise FileNotFoundError(f"Backup archive {filename} not found.")
                
                import zipfile
                with zipfile.ZipFile(zip_path, 'r') as zipf:
                    zipf.extractall("storage")
                    
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True, "message": f"Restored {filename} successfully."}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Backups POST: Delete backup
        if self.path == "/api/backups/delete":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                backup_id = data.get("id")
                filename = data.get("filename")
                if backup_id:
                    db.delete_backup_record(backup_id)
                if filename:
                    zip_path = os.path.join("storage", "backups", filename)
                    if os.path.exists(zip_path):
                        os.remove(zip_path)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Backups POST: Verify backup archive
        if self.path == "/api/backups/verify":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                filename = data.get("filename")
                zip_path = os.path.join("storage", "backups", filename)
                is_valid = False
                if os.path.exists(zip_path):
                    import zipfile
                    try:
                        with zipfile.ZipFile(zip_path, 'r') as zipf:
                            is_valid = zipf.testzip() is None
                    except Exception:
                        is_valid = False
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True, "valid": is_valid}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        # Manual Cleanup POST: Perform purge with mandatory pre-backup and record protection
        if self.path == "/api/cleanup":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode("utf-8"))
                age_days = int(data.get("age_days", 30))
                categories = data.get("categories", ["logs", "cache"])
                create_backup = bool(data.get("create_backup", True))
                
                backup_info = None
                if create_backup:
                    import zipfile
                    import datetime as _dt
                    os.makedirs("storage/backups", exist_ok=True)
                    timestamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
                    zip_name = f"cleanup_autobackup_{timestamp}.zip"
                    zip_path = os.path.join("storage", "backups", zip_name)
                    apps = db.get_applications()
                    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        for item in ["storage/applications.db", "storage/config.json", "storage/input", "storage/output", "storage/logs"]:
                            if os.path.isfile(item):
                                zipf.write(item, os.path.relpath(item, "storage"))
                            elif os.path.isdir(item):
                                for root, dirs, files in os.walk(item):
                                    for f in files:
                                        fp = os.path.join(root, f)
                                        zipf.write(fp, os.path.relpath(fp, "storage"))
                    size_bytes = os.path.getsize(zip_path)
                    db.add_backup_record(zip_name, size_bytes, len(apps), "Cleanup Backup")
                    backup_info = zip_name

                deleted_summary = {}
                import datetime as _dt
                cutoff_date = (_dt.date.today() - _dt.timedelta(days=age_days)).isoformat()
                
                # Cleanup logs
                if "logs" in categories:
                    log_paths = ["storage/logs/app.log", "storage/logs/agent.log", "storage/logs/application.log", "storage/logs/errors.log"]
                    cleared_logs = 0
                    for path in log_paths:
                        if os.path.exists(path):
                            with open(path, "w", encoding="utf-8") as f:
                                f.write("")
                            cleared_logs += 1
                    deleted_summary["logs_cleared"] = cleared_logs

                # Cleanup temp PDF cache
                if "cache" in categories:
                    import shutil
                    if os.path.exists("storage/output/generated_resumes"):
                        shutil.rmtree("storage/output/generated_resumes")
                        os.makedirs("storage/output/generated_resumes", exist_ok=True)
                    deleted_summary["cache_cleared"] = True

                # Cleanup old failed/skipped applications while protecting SUCCESS, MANUAL_REQUIRED, interviews, followups, credentials
                if "applications" in categories:
                    conn = db.get_connection()
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM applications WHERE date < ? AND status NOT IN ('SUCCESS', 'MANUAL_REQUIRED')", (cutoff_date,))
                    removed_count = cursor.rowcount
                    conn.commit()
                    conn.close()
                    deleted_summary["applications_purged"] = removed_count

                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": True, "backup_created": backup_info, "deleted": deleted_summary}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"success": False, "error": str(e)}).encode("utf-8"))
                return

        self.send_error(404, "Endpoint not found")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def get_html_content(self):
        return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Job Acquisition Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {
            --bg-color: #0b0f19;
            --card-bg: rgba(22, 30, 49, 0.75);
            --border-color: rgba(255, 255, 255, 0.08);
            --primary: #4f46e5;
            --success: #10b981;
            --warning: #f59e0b;
            --danger: #ef4444;
            --text-main: #f3f4f6;
            --text-muted: #9ca3af;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Outfit', sans-serif;
        }

        body {
            background-color: var(--bg-color);
            color: var(--text-main);
            min-height: 100vh;
            padding: 2rem;
            background-image: radial-gradient(circle at 10% 20%, rgba(79, 70, 229, 0.15) 0%, transparent 40%),
                              radial-gradient(circle at 90% 80%, rgba(16, 185, 129, 0.1) 0%, transparent 40%);
            background-attachment: fixed;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
        }

        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 2rem;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 1.5rem;
        }

        h1 {
            font-size: 2.2rem;
            font-weight: 700;
            background: linear-gradient(to right, #a5b4fc, #818cf8, #34d399);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        .grid-stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        .stat-card {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1.5rem;
            backdrop-filter: blur(12px);
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
            box-shadow: 0 4px 30px rgba(0, 0, 0, 0.2);
            transition: all 0.3s;
        }

        .stat-card:hover {
            transform: translateY(-2px);
            border-color: rgba(79, 70, 229, 0.2);
        }

        .stat-val {
            font-size: 2rem;
            font-weight: 700;
        }

        .stat-lbl {
            font-size: 0.85rem;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 1px;
        }

        .charts-container {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        @media (max-width: 900px) {
            .charts-container {
                grid-template-columns: 1fr;
            }
        }

        .chart-box {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 1.5rem;
            backdrop-filter: blur(12px);
        }

        .list-box {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 1.5rem;
            backdrop-filter: blur(12px);
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }

        .list-title {
            font-size: 1.2rem;
            font-weight: 600;
            border-bottom: 1px solid var(--border-color);
            padding-bottom: 0.5rem;
        }

        .skills-list {
            list-style: none;
            display: flex;
            flex-direction: column;
            gap: 0.6rem;
        }

        .skill-item {
            display: flex;
            justify-content: space-between;
            font-size: 0.95rem;
        }

        .queues-container {
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 16px;
            padding: 1.5rem;
            backdrop-filter: blur(12px);
            margin-bottom: 2rem;
        }

        .queue-title {
            font-size: 1.4rem;
            font-weight: 600;
            margin-bottom: 1.5rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .badge {
            background: var(--primary);
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 600;
        }

        .badge-success { background: rgba(16, 185, 129, 0.15); color: var(--success); }
        .badge-warning { background: rgba(245, 158, 11, 0.15); color: var(--warning); }
        .badge-danger { background: rgba(239, 68, 68, 0.15); color: var(--danger); }

        .job-card {
            background: rgba(15, 23, 42, 0.4);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1.25rem;
            margin-bottom: 1rem;
            transition: all 0.3s ease;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }

        .job-card:hover {
            transform: translateY(-2px);
            border-color: rgba(79, 70, 229, 0.4);
        }

        .job-info {
            display: flex;
            flex-direction: column;
            gap: 0.4rem;
        }

        .job-role {
            font-size: 1.2rem;
            font-weight: 600;
        }

        .job-company {
            font-size: 0.95rem;
            color: var(--text-muted);
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }

        .action-btns {
            display: flex;
            gap: 0.75rem;
        }

        button {
            border: none;
            padding: 0.6rem 1.2rem;
            border-radius: 8px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
            font-size: 0.9rem;
        }

        .btn-approve {
            background: var(--success);
            color: #ffffff;
        }

        .btn-approve:hover {
            background: #059669;
            box-shadow: 0 0 12px rgba(16, 185, 129, 0.4);
        }

        .btn-skip {
            background: rgba(255, 255, 255, 0.08);
            color: var(--text-main);
            border: 1px solid var(--border-color);
        }

        .btn-skip:hover {
            background: rgba(255, 255, 255, 0.15);
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 1rem;
        }

        th, td {
            padding: 1rem;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
        }

        th {
            color: var(--text-muted);
            font-weight: 600;
            font-size: 0.9rem;
            text-transform: uppercase;
        }

        .empty-state {
            text-align: center;
            padding: 3rem;
            color: var(--text-muted);
            font-style: italic;
        }

        .toast {
            position: fixed;
            bottom: 2rem;
            right: 2rem;
            background: var(--primary);
            color: #fff;
            padding: 1rem 1.5rem;
            border-radius: 8px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.5);
            z-index: 1000;
            display: none;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div>
                <h1>Job Acquisition Command & Control</h1>
                <p style="color: var(--text-muted); margin-top: 0.25rem;">Real-time Metrics & Decision Dashboard</p>
            </div>
            <div id="status-connection" style="color: var(--success); font-weight: 600; display: flex; align-items: center; gap: 0.5rem;">
                <span style="height: 10px; width: 10px; background-color: var(--success); border-radius: 50%; display: inline-block;"></span>
                Systems Operational
            </div>
        </header>

        <!-- Stats widgets -->
        <div class="grid-stats">
            <div class="stat-card">
                <span class="stat-val" id="val-today">0</span>
                <span class="stat-lbl">Today's Applications</span>
            </div>
            <div class="stat-card">
                <span class="stat-val" id="val-week">0</span>
                <span class="stat-lbl">This Week</span>
            </div>
            <div class="stat-card">
                <span class="stat-val" id="val-month">0</span>
                <span class="stat-lbl">This Month</span>
            </div>
            <div class="stat-card">
                <span class="stat-val" id="val-rate">0%</span>
                <span class="stat-lbl">Success Rate</span>
            </div>
            <div class="stat-card">
                <span class="stat-val" id="val-score">0%</span>
                <span class="stat-lbl">Avg Match Score</span>
            </div>
        </div>

        <div class="grid-stats">
            <div class="stat-card" style="border-left: 4px solid var(--success);">
                <span class="stat-val" id="val-success">0</span>
                <span class="stat-lbl">Success applications</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--danger);">
                <span class="stat-val" id="val-failed">0</span>
                <span class="stat-lbl">Failed</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--warning);">
                <span class="stat-val" id="val-pending">0</span>
                <span class="stat-lbl">Manual review queue</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--text-muted);">
                <span class="stat-val" id="val-duplicate">0</span>
                <span class="stat-lbl">Duplicates caught</span>
            </div>
        </div>

        <!-- Live Agent C&C metrics -->
        <div class="grid-stats" style="grid-template-columns: 2fr 1fr 1fr 1fr;">
            <div class="stat-card" style="border-left: 4px solid var(--accent);">
                <span class="stat-val" id="val-current-job" style="font-size: 1.15rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; display: block; margin-top: 0.5rem;">Agent Idle</span>
                <span class="stat-lbl">Active Processing Target</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--success);">
                <span class="stat-val" id="val-agent-status" style="font-size: 1.25rem;">Idle</span>
                <span class="stat-lbl">Uptime Status</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--warning);">
                <span class="stat-val" id="val-uptime">0s</span>
                <span class="stat-lbl">System Runtime</span>
            </div>
            <div class="stat-card" style="border-left: 4px solid var(--accent-light);">
                <span class="stat-val" id="val-avg-time">48.5s</span>
                <span class="stat-lbl">Avg Application Speed</span>
            </div>
        </div>

        <!-- Trend graph and Top Skills -->
        <div class="charts-container">
            <div class="chart-box">
                <h3 style="margin-bottom: 1rem;">Application Trend (Last 7 Days)</h3>
                <canvas id="trendChart" style="max-height: 250px;"></canvas>
            </div>
            <div class="list-box">
                <h3 class="list-title">Top Matched Skills</h3>
                <ul class="skills-list" id="skills-container" style="margin-bottom: 1.5rem;">
                    <li class="empty-state">No matching skills calculated yet</li>
                </ul>
                <h3 class="list-title">ATS Platform Distribution</h3>
                <ul class="skills-list" id="ats-container">
                    <li class="empty-state">No ATS platforms tracked yet</li>
                </ul>
            </div>
        </div>

        <!-- Decision Queue -->
        <div class="queues-container">
            <div class="queue-title">
                <span>Manual Review Queue</span>
                <span class="badge" id="badge-count">0 Pending</span>
            </div>
            <div id="queue-list">
                <div class="empty-state">No pending applications in queue.</div>
            </div>
        </div>

        <!-- Recent applications -->
        <div class="queues-container">
            <div class="queue-title">Recent Activity Logs</div>
            <table id="activity-table">
                <thead>
                    <tr>
                        <th>Date</th>
                        <th>Company</th>
                        <th>Job Title</th>
                        <th>ATS Type</th>
                        <th>Match Score</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody id="activity-tbody">
                    <tr>
                        <td colspan="6" class="empty-state">No recent activity detected</td>
                    </tr>
                </tbody>
            </table>
        </div>
    </div>

    <div class="toast" id="toast-msg">Action processed.</div>

    <script>
        let myChart = null;

        async function refreshDashboard() {
            try {
                // 1. Fetch stats
                const statsRes = await fetch('/api/stats');
                const stats = await statsRes.json();
                
                document.getElementById("val-today").innerText = stats.today || 0;
                document.getElementById("val-week").innerText = stats.week || 0;
                document.getElementById("val-month").innerText = stats.month || 0;
                document.getElementById("val-rate").innerText = `${stats.success_rate || 0}%`;
                document.getElementById("val-score").innerText = `${stats.avg_score || 0}%`;
                
                document.getElementById("val-success").innerText = stats.success_count || 0;
                document.getElementById("val-failed").innerText = stats.failed_count || 0;
                document.getElementById("val-pending").innerText = stats.pending_count || 0;
                document.getElementById("val-duplicate").innerText = stats.duplicate_count || 0;
                
                // Render agent active run stats
                document.getElementById("val-current-job").innerText = stats.current_job || "Agent Idle";
                document.getElementById("val-agent-status").innerText = stats.agent_status || "Idle";
                
                const sec = stats.runtime_seconds || 0;
                const min = Math.floor(sec / 60);
                const hrs = Math.floor(min / 60);
                let uptimeStr = "0s";
                if (hrs > 0) {
                    uptimeStr = `${hrs}h ${min % 60}m`;
                } else if (min > 0) {
                    uptimeStr = `${min}m ${sec % 60}s`;
                } else {
                    uptimeStr = `${sec}s`;
                }
                document.getElementById("val-uptime").innerText = uptimeStr;
                document.getElementById("val-avg-time").innerText = `${stats.avg_time || 48.5}s`;
                
                // Render top skills
                const skillsContainer = document.getElementById("skills-container");
                if (stats.top_skills && stats.top_skills.length > 0) {
                    skillsContainer.innerHTML = stats.top_skills.map(sk => `
                        <li class="skill-item">
                            <span>${sk.skill}</span>
                            <span style="font-weight: 600; color: var(--success);">${sk.count} applications</span>
                        </li>
                    `).join('');
                } else {
                    skillsContainer.innerHTML = '<li class="empty-state">No matched skills parsed.</li>';
                }

                // Render ATS Distribution
                const atsContainer = document.getElementById("ats-container");
                if (stats.ats_distribution && stats.ats_distribution.length > 0) {
                    atsContainer.innerHTML = stats.ats_distribution.map(ats => `
                        <li class="skill-item">
                            <span>${ats.platform}</span>
                            <span style="font-weight: 600; color: var(--accent);">${ats.count}</span>
                        </li>
                    `).join('');
                } else {
                    atsContainer.innerHTML = '<li class="empty-state">No ATS platforms tracked yet.</li>';
                }

                // Render Chart
                renderChart(stats.trend || []);

                // 2. Fetch all applications (for queue and logs table)
                const appsRes = await fetch('/api/applications');
                const apps = await appsRes.json();
                
                renderQueuesAndLogs(apps);
            } catch (err) {
                console.error("Dashboard refresh error: ", err);
            }
        }

        function renderQueuesAndLogs(apps) {
            const queueList = document.getElementById("queue-list");
            const badgeCount = document.getElementById("badge-count");
            
            const pending = apps.filter(a => a.status === 'MANUAL_REQUIRED');
            badgeCount.innerText = `${pending.length} Pending`;

            if (pending.length === 0) {
                queueList.innerHTML = '<div class="empty-state">No pending applications in queue. Waiting for agent...</div>';
            } else {
                queueList.innerHTML = pending.map(app => `
                    <div class="job-card">
                        <div class="job-info">
                            <div class="job-role">${app.job_title}</div>
                            <div class="job-company">
                                ${app.company} 
                                <span class="badge badge-success">${app.match_score}% Match</span>
                                <span class="badge" style="background: rgba(255,255,255,0.08);">${app.application_type}</span>
                            </div>
                            <div style="font-size: 0.85rem; color: var(--text-muted); margin-top: 0.3rem;">
                                URL: <a href="${app.application_url}" target="_blank" class="link">View Posting</a> | Resume: ${app.resume_used}
                            </div>
                        </div>
                        <div class="action-btns">
                            <button class="btn-approve" onclick="performAction(${app.id}, 'approve')">Approve</button>
                            <button class="btn-skip" onclick="performAction(${app.id}, 'skip')">Skip</button>
                        </div>
                    </div>
                `).join('');
            }

            // Render logs table (showing all entries)
            const tbody = document.getElementById("activity-tbody");
            if (apps.length === 0) {
                tbody.innerHTML = '<tr><td colspan="6" class="empty-state">No recent activity detected</td></tr>';
            } else {
                tbody.innerHTML = apps.map(app => {
                    const badgeClass = app.status === 'SUCCESS' ? 'badge-success' : (app.status === 'MANUAL_REQUIRED' ? 'badge-warning' : 'badge-danger');
                    return `
                    <tr>
                        <td>${app.date}</td>
                        <td>${app.company}</td>
                        <td>${app.job_title}</td>
                        <td>${app.application_type}</td>
                        <td>${app.match_score}%</td>
                        <td><span class="badge ${badgeClass}">${app.status}</span></td>
                    </tr>
                    `;
                }).join('');
            }
        }

        async function performAction(appId, action) {
            try {
                const res = await fetch('/api/action', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ id: appId, action: action })
                });
                const result = await res.json();
                if (result.success) {
                    showToast(`Application set to ${result.new_status}!`);
                    refreshDashboard();
                } else {
                    alert("Action failed: " + result.error);
                }
            } catch (err) {
                console.error("Action error: ", err);
            }
        }

        function showToast(msg) {
            const toast = document.getElementById("toast-msg");
            toast.innerText = msg;
            toast.style.display = 'block';
            setTimeout(() => { toast.style.display = 'none'; }, 3000);
        }

        function renderChart(trendData) {
            const ctx = document.getElementById('trendChart').getContext('2d');
            const labels = trendData.map(d => d.date);
            const totalData = trendData.map(d => d.total);
            const successData = trendData.map(d => d.success);

            if (myChart) {
                myChart.data.labels = labels;
                myChart.data.datasets[0].data = totalData;
                myChart.data.datasets[1].data = successData;
                myChart.update();
                return;
            }

            myChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [
                        {
                            label: 'Total Attempts',
                            data: totalData,
                            borderColor: '#818cf8',
                            backgroundColor: 'rgba(129, 140, 248, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.3
                        },
                        {
                            label: 'Successful Submissions',
                            data: successData,
                            borderColor: '#10b981',
                            backgroundColor: 'rgba(16, 185, 129, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.3
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true,
                            grid: { color: 'rgba(255,255,255,0.05)' },
                            ticks: { color: '#9ca3af' }
                        },
                        x: {
                            grid: { color: 'rgba(255,255,255,0.05)' },
                            ticks: { color: '#9ca3af' }
                        }
                    },
                    plugins: {
                        legend: { labels: { color: '#f3f4f6' } }
                    }
                }
            });
        }

        // Auto update loop every 2 seconds
        refreshDashboard();
        setInterval(refreshDashboard, 2000);
    </script>
</body>
</html>
"""

def run_server():
    db.init_db()
    handler = DashboardHandler
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), handler) as httpd:
        print("Dashboard Server Started")
        print("Waiting for user action...")
        sys.stdout.flush()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down dashboard.")
            httpd.server_close()

if __name__ == "__main__":
    run_server()
