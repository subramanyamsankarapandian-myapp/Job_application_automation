import os
import sys
import json
import socket
from playwright.sync_api import sync_playwright
import win32com.client

def check_directories():
    print("Checking directory layout...")
    dirs = [
        "input",
        "output",
        "output/generated_resumes",
        "output/reports",
        "logs",
        "screenshots",
        "archive"
    ]
    all_ok = True
    for d in dirs:
        exists = os.path.exists(d)
        status = "[ OK ]" if exists else "[FAIL]"
        print(f"  {status} Directory: {d}")
        if not exists:
            all_ok = False
    return all_ok

def check_files():
    print("\nChecking required files...")
    files = {
        "input/profile.json": "Profile settings and search criteria",
        "config.json": "System-wide parameters",
        "applications.db": "SQLite application memory database",
    }
    all_ok = True
    for path, desc in files.items():
        exists = os.path.exists(path)
        status = "[ OK ]" if exists else "[FAIL]"
        print(f"  {status} File: {path} ({desc})")
        if not exists:
            all_ok = False
            
    # Check resume file (pdf or docx)
    resume_pdf = os.path.exists("input/resume.pdf")
    resume_docx = os.path.exists("input/resume.docx")
    if resume_pdf or resume_docx:
        resume_file = "input/resume.pdf" if resume_pdf else "input/resume.docx"
        print(f"  [ OK ] File: {resume_file} (Candidate Base Resume)")
    else:
        print("  [FAIL] File: input/resume.pdf or input/resume.docx (Candidate Base Resume NOT found)")
        all_ok = False
        
    # Check ATS modules directory
    ats_dir = "ats"
    if os.path.exists(ats_dir) and os.path.isdir(ats_dir):
        # List files in ats
        ats_files = [f for f in os.listdir(ats_dir) if f.endswith(".py")]
        print(f"  [ OK ] Directory: {ats_dir} (Modular ATS scripts detected: {len(ats_files)} files)")
    else:
        print("  [FAIL] Directory: ats (Modular ATS automation directory NOT found)")
        all_ok = False
        
    return all_ok

def check_json_syntax(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            json.load(f)
        return True
    except Exception as e:
        print(f"  [FAIL] Invalid JSON syntax in {path}: {e}")
        return False

def check_configs():
    print("\nChecking configuration syntax...")
    all_ok = True
    if os.path.exists("input/profile.json"):
        if not check_json_syntax("input/profile.json"):
            all_ok = False
        else:
            print("  [ OK ] Profile syntax: input/profile.json is valid.")
            
    if os.path.exists("config.json"):
        if not check_json_syntax("config.json"):
            all_ok = False
        else:
            print("  [ OK ] Config syntax: config.json is valid.")
            
    return all_ok

def is_port_open(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        try:
            s.connect((host, port))
            return True
        except (socket.timeout, ConnectionRefusedError):
            return False

def check_edge_connection():
    print("\nChecking Edge CDP connection status...")
    config_path = "config.json"
    if not os.path.exists(config_path):
        print("  [FAIL] config.json missing. Cannot check connection.")
        return False
        
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        host = cfg["browser"]["debugging_host"]
        port = cfg["browser"]["debugging_port"]
    except Exception as e:
        print(f"  [FAIL] Could not parse config.json to find host/port: {e}")
        return False
        
    if not is_port_open(host, port):
        print(f"  [FAIL] Edge is NOT listening on {host}:{port}. Run launch_edge.py first.")
        return False
        
    print(f"  [ OK ] Port {port} is open. Attaching Playwright over CDP...")
    try:
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(f"http://{host}:{port}")
            context = browser.contexts[0]
            pages = context.pages
            print(f"  [ OK ] CDP Connection established! Open tabs: {len(pages)}")
            for i, page in enumerate(pages):
                print(f"         Tab {i+1}: {page.title()} ({page.url[:60]})")
        return True
    except Exception as e:
        print(f"  [FAIL] Playwright connection to CDP failed: {e}")
        return False

def check_word_com():
    print("\nChecking Microsoft Word COM generation status...")
    word = None
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        print("  [ OK ] Microsoft Word COM interface is active and accessible.")
        return True
    except Exception as e:
        print(f"  [FAIL] Microsoft Word COM interface failed: {e}")
        return False
    finally:
        try:
            if word:
                word.Quit()
        except Exception:
            pass

def run_health_check():
    print("="*60)
    print("JOB AUTOMATION PLATFORM HEALTH CHECK")
    print("="*60)
    
    dir_ok = check_directories()
    files_ok = check_files()
    cfg_ok = check_configs()
    edge_ok = check_edge_connection()
    word_ok = check_word_com()
    
    print("\n" + "="*60)
    print("HEALTH SUMMARY")
    print("="*60)
    overall_status = "SUCCESS" if (dir_ok and files_ok and cfg_ok and edge_ok and word_ok) else "WARNINGS/ERRORS DETECTED"
    print(f"Status: {overall_status}")
    print(f"  - Directory Structure: {'[ OK ]' if dir_ok else '[FAIL]'}")
    print(f"  - Required Files:      {'[ OK ]' if files_ok else '[FAIL]'}")
    print(f"  - Config Syntax:       {'[ OK ]' if cfg_ok else '[FAIL]'}")
    print(f"  - Edge Connection:     {'[ OK ]' if edge_ok else '[FAIL]'}")
    print(f"  - Word COM Access:     {'[ OK ]' if word_ok else '[FAIL]'}")
    print("="*60)
    
    if overall_status == "SUCCESS":
        print("\nAll systems are fully functional. You are ready to run: python agent.py")
    else:
        print("\nPlease fix the [FAIL] indications before running the agent.")
        
    return overall_status == "SUCCESS"

if __name__ == "__main__":
    run_health_check()
