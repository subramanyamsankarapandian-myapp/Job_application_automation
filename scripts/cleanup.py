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
import sys
import glob
import time
import shutil
import sqlite3
import zipfile
import datetime

def get_dir_size(path):
    total = 0
    for root, dirs, files in os.walk(path):
        for f in files:
            fp = os.path.join(root, f)
            if os.path.exists(fp):
                total += os.path.getsize(fp)
    return total

def run_cleanup():
    print("============================================================")
    print("RUNNING WORKSPACE CLEANUP & DATABASE OPTIMIZATION")
    print("============================================================")
    
    start_time = time.time()
    
    # Retention bounds (7 days for files)
    retention_days = 7
    cutoff_timestamp = time.time() - (retention_days * 24 * 60 * 60)
    
    stats = {
        "deleted_resumes": 0,
        "archived_resumes": 0,
        "deleted_storage/screenshots": 0,
        "deleted_html": 0,
        "deleted_temp": 0,
        "size_saved_bytes": 0,
        "db_optimized": False,
        "db_integrity": "UNKNOWN"
    }
    
    # Ensure directories exist
    os.makedirs("storage/archive", exist_ok=True)
    os.makedirs("storage/storage/archive/resumes", exist_ok=True)
    os.makedirs("storage/archive/logs", exist_ok=True)
    os.makedirs("storage/output/generated_resumes", exist_ok=True)
    os.makedirs("storage/storage/screenshots", exist_ok=True)
    os.makedirs("storage/html_snapshots", exist_ok=True)
    
    # 1. Fetch active references from SQLite Database
    active_resumes = set()
    failed_storage/screenshots = set()
    latest_success_storage/screenshots = set()
    
    db_path = "storage/applications.db"
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Fetch active resumes referenced
            cursor.execute("SELECT DISTINCT resume_used FROM applications WHERE resume_used IS NOT NULL AND resume_used != ''")
            active_resumes = {row[0] for row in cursor.fetchall()}
            
            # Fetch failed storage/screenshots referenced (or we scan screenshot directory)
            # Find FAILED applications and keep storage/screenshots that match their company/role or timestamps
            conn.close()
        except Exception as e:
            print(f"Error querying database for references: {e}")

    # 2. Cleanup Resumes and Cover Letters in output/generated_resumes
    # Keep master resume, active resumes referenced, and resumes newer than 7 days
    resume_dir = "storage/output/generated_resumes"
    for item in glob.glob(os.path.join(resume_dir, "*")):
        if os.path.isdir(item):
            continue
            
        fname = os.path.basename(item)
        
        # Protect master resume templates or files
        if "master" in fname.lower() or fname in active_resumes or "fallback" in fname.lower():
            continue
            
        mtime = os.path.getmtime(item)
        if mtime < cutoff_timestamp:
            sz = os.path.getsize(item)
            # Archive pdf, delete docx
            if item.endswith(".pdf"):
                shutil.move(item, os.path.join("storage/archive/resumes", fname))
                stats["archived_resumes"] += 1
            else:
                os.remove(item)
                stats["deleted_resumes"] += 1
            stats["size_saved_bytes"] += sz

    # 3. Cleanup Screenshots
    # Retention period: 7 days. Keep failures.
    for root, dirs, files in os.walk("storage/screenshots"):
        for f in files:
            fp = os.path.join(root, f)
            # Protect failures or recent storage/screenshots
            if "fail" in f.lower() or "error" in f.lower() or "submit" in f.lower():
                continue
            mtime = os.path.getmtime(fp)
            if mtime < cutoff_timestamp:
                sz = os.path.getsize(fp)
                os.remove(fp)
                stats["deleted_storage/screenshots"] += 1
                stats["size_saved_bytes"] += sz

    # 4. Cleanup HTML Snapshots
    # Keep failures, delete others older than 7 days
    for fp in glob.glob("storage/html_snapshots/*"):
        if os.path.isdir(fp):
            continue
        fname = os.path.basename(fp)
        if "fail" in fname.lower() or "error" in fname.lower():
            continue
        mtime = os.path.getmtime(fp)
        if mtime < cutoff_timestamp:
            sz = os.path.getsize(fp)
            os.remove(fp)
            stats["deleted_html"] += 1
            stats["size_saved_bytes"] += sz

    # 5. Cleanup temporary files and caches
    # __pycache__, *.pyc, failed downloads, browser profile lockfiles
    for root, dirs, files in os.walk("."):
        # Skip virtual environment or git
        if "venv" in root or ".git" in root or "edge-profile" in root:
            continue
        for d in dirs:
            if d == "__pycache__":
                pycache_path = os.path.join(root, d)
                sz = get_dir_size(pycache_path)
                shutil.rmtree(pycache_path)
                stats["deleted_temp"] += 1
                stats["size_saved_bytes"] += sz
        for f in files:
            if f.endswith(".pyc") or f.endswith(".pyo") or f.endswith(".tmp"):
                fp = os.path.join(root, f)
                sz = os.path.getsize(fp)
                os.remove(fp)
                stats["deleted_temp"] += 1
                stats["size_saved_bytes"] += sz

    # 6. Database Cleanup (Vacuum & Analyze)
    if os.path.exists(db_path):
        try:
            conn = sqlite3.connect(db_path)
            conn.execute("PRAGMA foreign_keys = ON")
            
            # Remove duplicates (keep earliest row for identical job_id, company, title)
            conn.execute("""
            DELETE FROM applications 
            WHERE id NOT IN (
                SELECT MIN(id) 
                FROM applications 
                GROUP BY job_id, company, job_title
            )
            """)
            conn.commit()
            
            # Check integrity
            cursor = conn.cursor()
            cursor.execute("PRAGMA integrity_check")
            stats["db_integrity"] = cursor.fetchone()[0]
            
            # Vacuum & Analyze
            conn.execute("VACUUM")
            conn.execute("ANALYZE")
            stats["db_optimized"] = True
            conn.close()
        except Exception as e:
            print(f"Error optimizing database: {e}")
            stats["db_integrity"] = f"ERROR: {e}"

    # Calculate final space saved
    saved_mb = stats["size_saved_bytes"] / (1024 * 1024)
    duration = time.time() - start_time
    
    # 7. Generate cleanup_report.md
    report_path = "storage/cleanup_report.md"
    try:
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("# Workspace Cleanup & Optimization Report\n\n")
            f.write(f"**Date**: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**Uptime duration**: {duration:.2f} seconds\n\n")
            f.write("## Cleanup Statistics\n\n")
            f.write(f"- **Deleted Resumes**: {stats['deleted_resumes']}\n")
            f.write(f"- **Archived Resumes**: {stats['archived_resumes']}\n")
            f.write(f"- **Deleted Screenshots**: {stats['deleted_storage/screenshots']}\n")
            f.write(f"- **Deleted HTML Snapshots**: {stats['deleted_html']}\n")
            f.write(f"- **Deleted Temporary Files**: {stats['deleted_temp']}\n")
            f.write(f"- **Total Disk Space Saved**: **{saved_mb:.2f} MB**\n\n")
            f.write("## Database Status\n\n")
            f.write(f"- **SQLite Database Optimized**: {'YES' if stats['db_optimized'] else 'NO'}\n")
            f.write(f"- **SQLite Database Integrity Check**: `{stats['db_integrity']}`\n")
        print(f"Cleanup report successfully generated at {report_path}")
    except Exception as e:
        print(f"Failed to generate cleanup report: {e}")
        
    print("============================================================")
    print("CLEANUP COMPLETED SUCCESSFULLY")
    print("============================================================")

if __name__ == "__main__":
    run_cleanup()
