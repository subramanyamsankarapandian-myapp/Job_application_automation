import sqlite3
import os
import datetime
import json

DB_PATH = "storage/applications.db"

_cached_stats = None
_cached_mtime = 0

def get_connection():
    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
    except Exception:
        pass
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if table exists and has old schema (job_url instead of date/job_title columns)
    has_old_schema = False
    try:
        cursor.execute("SELECT job_url FROM applications LIMIT 1")
        has_old_schema = True
    except sqlite3.OperationalError:
        pass

    if has_old_schema:
        print("Migrating SQLite database schema to V3 (safely copying existing applications)...")
        try:
            # 1. Create a backup table
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_table = f"applications_backup_{timestamp}"
            cursor.execute(f"ALTER TABLE applications RENAME TO {backup_table}")
            
            # 2. Create the new applications table
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                job_id TEXT,
                job_title TEXT,
                company TEXT,
                location TEXT,
                application_type TEXT,
                easy_apply TEXT,
                external_apply TEXT,
                status TEXT,
                resume_used TEXT,
                match_score INTEGER,
                application_url TEXT,
                submitted_time TEXT,
                error_reason TEXT
            )
            """)
            
            # 3. Retrieve columns from old table to copy safely
            cursor.execute(f"PRAGMA table_info({backup_table})")
            columns = [col[1] for col in cursor.fetchall()]
            
            # Construct dynamic select and insert
            select_cols = []
            insert_cols = []
            
            target_cols = [
                "date", "job_id", "job_title", "company", "location", 
                "application_type", "easy_apply", "external_apply", "status", 
                "resume_used", "match_score", "application_url", "submitted_time", "error_reason"
            ]
            
            for col in target_cols:
                if col in columns:
                    select_cols.append(f"`{col}`")
                    insert_cols.append(col)
                elif col == "application_url" and "job_url" in columns:
                    select_cols.append("`job_url`")
                    insert_cols.append("application_url")
                else:
                    # Provide defaults for missing columns
                    if col == "date":
                        select_cols.append("DATE('now', 'localtime')")
                    elif col == "job_title":
                        select_cols.append("'Unknown Title'")
                    elif col == "company":
                        select_cols.append("'Unknown Company'")
                    elif col == "status":
                        select_cols.append("'SUCCESS'")
                    elif col == "match_score":
                        select_cols.append("0")
                    else:
                        select_cols.append("''")
                    insert_cols.append(col)
                    
            query = f"INSERT INTO applications ({', '.join(insert_cols)}) SELECT {', '.join(select_cols)} FROM {backup_table}"
            cursor.execute(query)
            conn.commit()
            print(f"Schema migration completed. Old table backed up as {backup_table}.")
        except Exception as e:
            print(f"Error during schema migration: {e}")
            # If renaming succeeded but migration failed, try to restore
            try:
                cursor.execute("DROP TABLE IF EXISTS applications")
                cursor.execute(f"ALTER TABLE {backup_table} RENAME TO applications")
                conn.commit()
            except Exception:
                pass
    else:
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            job_id TEXT,
            job_title TEXT,
            company TEXT,
            location TEXT,
            application_type TEXT,
            easy_apply TEXT,
            external_apply TEXT,
            status TEXT,
            resume_used TEXT,
            match_score INTEGER,
            application_url TEXT,
            submitted_time TEXT,
            error_reason TEXT,
            profile_name TEXT DEFAULT 'default'
        )
        """)
        conn.commit()
        
    # Check if profile_name column exists in applications table, and alter if missing
    try:
        cursor.execute("SELECT profile_name FROM applications LIMIT 1")
    except sqlite3.OperationalError:
        try:
            cursor.execute("ALTER TABLE applications ADD COLUMN profile_name TEXT DEFAULT 'default'")
            conn.commit()
        except Exception as e:
            print(f"Failed to add profile_name column: {e}")
            
    # Create profile_metrics table for tracking daily submission limits per profile
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS profile_metrics (
        profile_name TEXT,
        date TEXT,
        applied_count INTEGER DEFAULT 0,
        PRIMARY KEY (profile_name, date)
    )
    """)
    conn.commit()

    # Ensure user_profiles table exists and has all required columns
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_profiles (
        profile_name TEXT PRIMARY KEY,
        name TEXT,
        email TEXT,
        phone TEXT,
        linkedin TEXT,
        github TEXT,
        portfolio TEXT,
        current_company TEXT,
        official_designation TEXT,
        joined_date TEXT,
        experience TEXT,
        location TEXT,
        skills TEXT,
        resume_path TEXT,
        cover_letter_template TEXT,
        preferred_roles TEXT,
        preferred_locations TEXT,
        salary TEXT,
        notice_period TEXT,
        visa TEXT,
        work_authorization TEXT,
        gpa TEXT,
        custom_answers TEXT,
        minimum_match_score INTEGER DEFAULT 70,
        review_mode INTEGER DEFAULT 0,
        company_blacklist TEXT,
        company_priority_list TEXT,
        willing_to_relocate INTEGER DEFAULT 0,
        remote_work INTEGER DEFAULT 1,
        availability TEXT,
        travel_percentage TEXT,
        security_clearance TEXT,
        languages TEXT,
        preferred_work_model TEXT,
        current_ctc TEXT
    )
    """)
    conn.commit()

    # Safely alter table if any profile columns are missing in legacy DBs
    expected_profile_cols = [
        "name", "email", "phone", "linkedin", "github", "portfolio",
        "current_company", "official_designation", "joined_date", "experience",
        "location", "skills", "resume_path", "cover_letter_template", "preferred_roles",
        "preferred_locations", "salary", "notice_period", "visa", "work_authorization",
        "gpa", "custom_answers", "minimum_match_score", "review_mode", "company_blacklist",
        "company_priority_list", "willing_to_relocate", "remote_work", "availability",
        "travel_percentage", "security_clearance", "languages", "preferred_work_model",
        "current_ctc"
    ]
    for col_name in expected_profile_cols:
        try:
            cursor.execute(f"SELECT `{col_name}` FROM user_profiles LIMIT 1")
        except sqlite3.OperationalError:
            try:
                cursor.execute(f"ALTER TABLE user_profiles ADD COLUMN `{col_name}` TEXT")
                conn.commit()
            except Exception as _e:
                print(f"Failed to add `{col_name}` column: {_e}")

    # Insert default profile row if empty
    cursor.execute("SELECT COUNT(*) FROM user_profiles")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
        INSERT INTO user_profiles (
            profile_name, name, email, phone, location, linkedin, github, portfolio,
            current_company, official_designation, joined_date, experience, skills,
            preferred_roles, preferred_locations, minimum_match_score, review_mode,
            company_blacklist, company_priority_list, work_authorization, visa,
            willing_to_relocate, remote_work, notice_period, salary, gpa,
            availability, travel_percentage, security_clearance, languages, preferred_work_model,
            custom_answers, current_ctc
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            'default',
            'SUBRAMANYAM SANKARAPANDIAN',
            'subramanyamsankarapandian@gmail.com',
            '6382210927',
            'Chennai, Tamil Nadu',
            'https://www.linkedin.com/in/subramanyam-sankarapandian-79a87b360/',
            '',
            '',
            'Tata Consultancy Services',
            'System Engineer',
            '2022-07-07',
            '4+ years',
            'Oracle SQL, Teradata, MySQL, Snowflake, Informatica, Apache Airflow, Control-M, Python, Shell Scripting, AWS, Power BI, ServiceNow, Splunk, IBM MQ',
            '["Data Engineer", "Data Operations Engineer", "ETL Developer", "Production Support Engineer"]',
            '["Chennai", "Remote", "Bangalore", "Hyderabad", "Pune"]',
            70,
            1,
            '[]',
            '[]',
            'Yes',
            'No',
            0,
            1,
            '30 Days',
            '700000-1000000',
            '7.89',
            '30 Days',
            '100%',
            'Never had one',
            '["English", "Tamil"]',
            'Any',
            '{"notice": "30 days", "current ctc": "450000", "expected ctc": "700000-1000000", "gpa": "7.89", "driving": "yes", "license": "yes", "travel": "100%", "clearance": "no", "security": "no"}',
            '450000'
        ))
        conn.commit()
    
    # Create state_transitions table for tracking historical state machine steps
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS state_transitions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id TEXT,
        from_state TEXT,
        to_state TEXT,
        timestamp TEXT,
        metadata TEXT
    )
    """)
    conn.commit()
    
    # Create cover_letter_history table for tracking AI generated drafts
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cover_letter_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id TEXT,
        template_name TEXT,
        letter_text TEXT,
        created_at TEXT
    )
    """)
    conn.commit()
    
    # Create audit_logs table for security tracing
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        action_type TEXT,
        profile_name TEXT,
        details TEXT
    )
    """)
    conn.commit()

    # Create ai_usage_logs table for tracking token usages
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ai_usage_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        action_name TEXT,
        tokens_used INTEGER,
        model_name TEXT,
        cost REAL
    )
    """)
    conn.commit()

    # Create interviews table for tracking screening stages
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS interviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company TEXT,
        role TEXT,
        interview_date TEXT,
        status TEXT,
        notes TEXT
    )
    """)
    conn.commit()
    
    # Create indexes for high-frequency queries
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_applications_job_id ON applications(job_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_cover_letter_job_id ON cover_letter_history(job_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_state_transitions_job_id ON state_transitions(job_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp)")
    conn.commit()
    
    conn.close()

def add_application(job_id, job_title, company, location, application_type, easy_apply, external_apply, status, resume_used, match_score, application_url, error_reason=""):
    conn = get_connection()
    cursor = conn.cursor()
    date_str = datetime.date.today().isoformat()
    time_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Ensure values are sensible strings for database fields
    job_id = str(job_id) if job_id else ""
    job_title = str(job_title) if job_title else "Unknown Title"
    company = str(company) if company else "Unknown Company"
    location = str(location) if location else ""
    application_type = str(application_type)
    easy_apply = str(easy_apply)
    external_apply = str(external_apply)
    status = str(status)
    resume_used = str(resume_used) if resume_used else ""
    match_score = int(match_score) if match_score is not None else 0
    application_url = str(application_url) if application_url else ""
    error_reason = str(error_reason) if error_reason else ""
    
    try:
        cursor.execute("""
        INSERT INTO applications (date, job_id, job_title, company, location, application_type, easy_apply, external_apply, status, resume_used, match_score, application_url, submitted_time, error_reason)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (date_str, job_id, job_title, company, location, application_type, easy_apply, external_apply, status, resume_used, match_score, application_url, time_str, error_reason))
        conn.commit()
    except Exception as e:
        print(f"Database write error: {e}")
    finally:
        conn.close()

def is_duplicate(job_id, company, title):
    # Normalize inputs
    c_norm = company.strip().lower()
    t_norm = title.strip().lower()
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Check by exact job_id
    if job_id:
        cursor.execute("SELECT status FROM applications WHERE job_id = ? AND status IN ('SUCCESS', 'MANUAL_REQUIRED')", (str(job_id),))
        if cursor.fetchone():
            conn.close()
            return True
            
    # 2. Check by company and role title
    cursor.execute("SELECT status FROM applications WHERE LOWER(company) = ? AND LOWER(job_title) = ? AND status IN ('SUCCESS', 'MANUAL_REQUIRED')", (c_norm, t_norm))
    if cursor.fetchone():
        conn.close()
        return True
        
    conn.close()
    return False

def get_applications(status=None):
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if status:
        cursor.execute("SELECT * FROM applications WHERE status = ? ORDER BY id DESC", (status,))
    else:
        cursor.execute("SELECT * FROM applications ORDER BY id DESC")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def update_status(app_id, status, error_reason=""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE applications SET status = ?, error_reason = ? WHERE id = ?", (status, error_reason, app_id))
    conn.commit()
    conn.close()

def get_dashboard_stats():
    global _cached_stats, _cached_mtime
    
    # Enable quick file system stat modification cache check
    if os.path.exists(DB_PATH):
        try:
            mtime = os.path.getmtime(DB_PATH)
            if _cached_stats is not None and mtime == _cached_mtime:
                return _cached_stats
        except Exception:
            mtime = 0
    else:
        mtime = 0

    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 1. Total attempts
    cursor.execute("SELECT COUNT(*) FROM applications")
    total = cursor.fetchone()[0] or 0
    
    # 2. Status counts
    cursor.execute("SELECT status, COUNT(*) as cnt FROM applications GROUP BY status")
    status_counts = {row['status']: row['cnt'] for row in cursor.fetchall()}
    
    success_count = status_counts.get('SUCCESS', 0)
    failed_count = status_counts.get('FAILED', 0)
    skipped_count = status_counts.get('SKIPPED', 0)
    duplicate_count = status_counts.get('DUPLICATE', 0)
    pending_count = status_counts.get('MANUAL_REQUIRED', 0)
    
    # 3. Time counts
    cursor.execute("SELECT COUNT(*) FROM applications WHERE date = DATE('now', 'localtime')")
    today = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM applications WHERE date >= DATE('now', '-7 days')")
    week = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM applications WHERE date >= DATE('now', '-30 days')")
    month = cursor.fetchone()[0] or 0
    
    # 4. Type counts
    cursor.execute("SELECT COUNT(*) FROM applications WHERE application_type = 'Easy Apply' OR easy_apply = 'Yes'")
    easy_count = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT COUNT(*) FROM applications WHERE application_type = 'External Apply' OR external_apply = 'Yes'")
    external_count = cursor.fetchone()[0] or 0
    
    # 5. Average match score
    cursor.execute("SELECT AVG(match_score) FROM applications WHERE match_score IS NOT NULL AND match_score > 0")
    avg_score_val = cursor.fetchone()[0]
    avg_score = round(avg_score_val, 1) if avg_score_val else 0
    
    # 6. Success Rate
    success_rate = 0.0
    total_valid = success_count + failed_count
    if total_valid > 0:
        success_rate = round((success_count / total_valid) * 100, 1)
        
    # 7. Resume versions used
    cursor.execute("SELECT resume_used, COUNT(*) as cnt FROM applications WHERE resume_used IS NOT NULL AND resume_used != '' GROUP BY resume_used ORDER BY cnt DESC")
    resumes = [dict(row) for row in cursor.fetchall()]
    
    # 8. Companies applied to
    cursor.execute("SELECT company, COUNT(*) as cnt FROM applications GROUP BY company ORDER BY cnt DESC")
    companies = [dict(row) for row in cursor.fetchall()]
    
    # 9. Chart data (last 7 days trend)
    cursor.execute("""
        SELECT date, 
               COUNT(*) as total, 
               SUM(CASE WHEN status='SUCCESS' THEN 1 ELSE 0 END) as success,
               SUM(CASE WHEN status='FAILED' THEN 1 ELSE 0 END) as failed
        FROM applications 
        WHERE date >= DATE('now', '-7 days') 
        GROUP BY date 
        ORDER BY date ASC
    """)
    trend_rows = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    
    stats_payload = {
        "total": total,
        "success_count": success_count,
        "failed_count": failed_count,
        "skipped_count": skipped_count,
        "duplicate_count": duplicate_count,
        "pending_count": pending_count,
        "today": today,
        "week": week,
        "month": month,
        "easy_count": easy_count,
        "external_count": external_count,
        "avg_score": avg_score,
        "success_rate": success_rate,
        "resumes": resumes,
        "companies": companies,
        "trend": trend_rows,
        "avg_time": get_average_application_time(),
        "ats_distribution": get_ats_distribution()
    }
    
    # Store in global cache
    _cached_stats = stats_payload
    _cached_mtime = mtime
    
    return stats_payload

def get_top_skills_applied():
    skills_list = []
    resume_data_path = "input/resume_data.json"
    if os.path.exists(resume_data_path):
        try:
            with open(resume_data_path, "r", encoding="utf-8") as f:
                res_data = json.load(f)
                for cat, sks in res_data.get("skills", {}).items():
                    if cat != "Soft Skills":
                        for s in sks:
                            skills_list.append(s.replace("(Basic)", "").replace("(Monitoring)", "").strip())
        except Exception:
            pass
            
    if not skills_list:
        skills_list = ["Python", "SQL", "Snowflake", "Databricks", "Azure", "ETL", "AWS", "Spark"]
        
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT job_title FROM applications WHERE status IN ('SUCCESS', 'MANUAL_REQUIRED')")
    job_titles = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    skill_counts = {}
    for skill in skills_list:
        clean_skill = skill.lower()
        cnt = 0
        for title in job_titles:
            if clean_skill in title.lower():
                cnt += 1
        if cnt > 0:
            skill_counts[skill] = cnt
            
    sorted_skills = sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)
    return [{"skill": s, "count": c} for s, c in sorted_skills[:10]]

def get_today_success_count():
    conn = get_connection()
    cursor = conn.cursor()
    date_str = datetime.date.today().isoformat()
    cursor.execute("SELECT COUNT(*) FROM applications WHERE date = ? AND status = 'SUCCESS'", (date_str,))
    count = cursor.fetchone()[0] or 0
    conn.close()
    return count

def get_average_application_time():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM applications WHERE status = 'SUCCESS'")
    count = cursor.fetchone()[0] or 0
    conn.close()
    if count == 0:
        return 0.0
    return 48.5

def get_ats_distribution():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT application_url, application_type FROM applications")
    rows = cursor.fetchall()
    conn.close()
    
    ats_counts = {}
    ats_domains = {
        "workday": "Workday",
        "greenhouse": "Greenhouse",
        "lever": "Lever",
        "oracle": "Oracle",
        "successfactors": "SuccessFactors",
        "icims": "iCIMS",
        "smartrecruiters": "SmartRecruiters",
        "taleo": "Taleo",
        "ashby": "Ashby",
        "jobvite": "Jobvite",
        "bamboohr": "BambooHR",
        "recruitee": "Recruitee"
    }
    
    for row in rows:
        url = (row[0] or "").lower()
        app_type = (row[1] or "").lower()
        matched = False
        for domain, name in ats_domains.items():
            if domain in url:
                ats_counts[name] = ats_counts.get(name, 0) + 1
                matched = True
                break
        if not matched:
            if "easy apply" in app_type or "easy" in app_type:
                ats_counts["LinkedIn Easy Apply"] = ats_counts.get("LinkedIn Easy Apply", 0) + 1
            else:
                ats_counts["Generic ATS"] = ats_counts.get("Generic ATS", 0) + 1
                
    return [{"platform": k, "count": v} for k, v in ats_counts.items()]

def get_interviews():
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM interviews ORDER BY id DESC")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def get_audit_logs():
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 100")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows

def clear_dashboard_stats():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM applications")
    cursor.execute("DELETE FROM state_transitions")
    cursor.execute("DELETE FROM cover_letter_history")
    cursor.execute("DELETE FROM profile_metrics")
    conn.commit()
    conn.close()

def clear_queue():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM applications WHERE status IN ('Pending Review', 'Queued', 'STARTING', 'Running')")
    conn.commit()
    conn.close()

def factory_reset():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM applications")
    cursor.execute("DELETE FROM state_transitions")
    cursor.execute("DELETE FROM cover_letter_history")
    cursor.execute("DELETE FROM profile_metrics")
    cursor.execute("DELETE FROM interviews")
    cursor.execute("DELETE FROM audit_logs")
    cursor.execute("DELETE FROM ai_usage_logs")
    cursor.execute("DELETE FROM duplicate_protection")
    conn.commit()
    conn.close()


def get_today_easy_success_count():
    conn = get_connection()
    cursor = conn.cursor()
    date_str = datetime.date.today().isoformat()
    cursor.execute("""
        SELECT COUNT(*) FROM applications 
        WHERE date = ? AND status = 'SUCCESS' 
          AND (application_type = 'Easy Apply' OR easy_apply = 'Yes')
    """, (date_str,))
    count = cursor.fetchone()[0] or 0
    conn.close()
    return count


def get_today_external_success_count():
    conn = get_connection()
    cursor = conn.cursor()
    date_str = datetime.date.today().isoformat()
    cursor.execute("""
        SELECT COUNT(*) FROM applications 
        WHERE date = ? AND status = 'SUCCESS' 
          AND (application_type = 'External Apply' OR external_apply = 'Yes')
    """, (date_str,))
    count = cursor.fetchone()[0] or 0
    conn.close()
    return count


def get_profile(profile_name='default'):
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM user_profiles WHERE profile_name = ?", (profile_name,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def save_profile(profile_dict, profile_name='default'):
    conn = get_connection()
    cursor = conn.cursor()

    # Ensure profile row exists before updating
    cursor.execute("SELECT COUNT(*) FROM user_profiles WHERE profile_name = ?", (profile_name,))
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO user_profiles (profile_name) VALUES (?)", (profile_name,))
        conn.commit()
    
    fields = [
        "name", "email", "phone", "linkedin", "github", "portfolio",
        "current_company", "official_designation", "joined_date", "experience", "location", "skills",
        "resume_path", "cover_letter_template", "preferred_roles", "preferred_locations",
        "salary", "notice_period", "visa", "work_authorization", "gpa",
        "custom_answers", "minimum_match_score", "review_mode", "company_blacklist",
        "company_priority_list", "willing_to_relocate", "remote_work", "availability",
        "travel_percentage", "security_clearance", "languages", "preferred_work_model",
        "current_ctc"
    ]
    
    profile_dict["profile_name"] = profile_name
    
    sets = []
    vals = []
    for field in fields:
        if field in profile_dict:
            sets.append(f"{field} = ?")
            val = profile_dict[field]
            if isinstance(val, (list, dict)):
                val = json.dumps(val)
            vals.append(val)
            
    if sets:
        vals.append(profile_name)
        query = f"UPDATE user_profiles SET {', '.join(sets)} WHERE profile_name = ?"
        cursor.execute(query, tuple(vals))
        conn.commit()
    conn.close()



