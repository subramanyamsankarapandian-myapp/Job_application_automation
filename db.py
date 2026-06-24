import sqlite3
import os
import datetime

DB_PATH = "applications.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_url TEXT UNIQUE,
        company TEXT,
        role TEXT,
        ats_platform TEXT,
        resume_used TEXT,
        cover_letter_used TEXT,
        date_applied TEXT,
        status TEXT,
        match_score INTEGER,
        match_explanation TEXT
    )
    """)
    conn.commit()
    conn.close()

def add_application(job_url, company, role, ats_platform, resume_used, cover_letter_used, status, match_score, match_explanation):
    conn = get_connection()
    cursor = conn.cursor()
    date_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        cursor.execute("""
        INSERT INTO applications (job_url, company, role, ats_platform, resume_used, cover_letter_used, date_applied, status, match_score, match_explanation)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(job_url) DO UPDATE SET
            status=excluded.status,
            date_applied=excluded.date_applied,
            match_score=excluded.match_score,
            match_explanation=excluded.match_explanation
        """, (job_url, company, role, ats_platform, resume_used, cover_letter_used, date_str, status, match_score, match_explanation))
        conn.commit()
    except Exception as e:
        print(f"Database error: {e}")
    finally:
        conn.close()

def is_duplicate(job_url, company, role):
    # Normalize company and role
    c_norm = company.strip().lower()
    r_norm = role.strip().lower()
    
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check by exact URL/jobId
    cursor.execute("SELECT status FROM applications WHERE job_url = ?", (job_url,))
    row = cursor.fetchone()
    if row:
        status = row[0].lower()
        if status in ['submitted', 'pending review', 'applied', 'needs review']:
            conn.close()
            return True
            
    # Check by company and role
    cursor.execute("SELECT status FROM applications WHERE LOWER(company) = ? AND LOWER(role) = ?", (c_norm, r_norm))
    rows = cursor.fetchall()
    for row in rows:
        status = row[0].lower()
        if status in ['submitted', 'pending review', 'applied', 'needs review']:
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

def update_status(app_id, status):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE applications SET status = ? WHERE id = ?", (status, app_id))
    conn.commit()
    conn.close()
