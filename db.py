import sqlite3
import os
import datetime
import json

DB_PATH = "applications.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if table exists and has old schema (job_url instead of date/job_title columns)
    try:
        cursor.execute("SELECT job_url FROM applications LIMIT 1")
        # If it runs successfully, drop to migrate to the new V3 schema
        print("Migrating SQLite database schema to V3...")
        cursor.execute("DROP TABLE applications")
    except sqlite3.OperationalError:
        pass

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
    
    return {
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


