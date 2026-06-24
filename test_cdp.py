import os
import sys
import socket
import time
import subprocess
from playwright.sync_api import sync_playwright

def is_port_open(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        try:
            s.connect((host, port))
            return True
        except (socket.timeout, ConnectionRefusedError):
            return False

def launch_edge_debug():
    port = 9222
    host = "127.0.0.1"
    
    if is_port_open(host, port):
        print(f"Edge remote debugging is already active on port {port}.")
        return True
        
    print("Edge remote debugging is not active. Attempting to relaunch Edge with debugging enabled...")
    print("WARNING: This will close current Edge windows to apply the debugging configuration.")
    print("Press Enter to continue, or close Edge manually and press Enter...")
    input("[Press ENTER to proceed]")
    
    # Kill Edge
    print("Closing msedge.exe processes...")
    subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    
    # Relaunch Edge
    edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    if not os.path.exists(edge_path):
        print(f"Error: Edge executable not found at {edge_path}")
        return False
        
    print(f"Launching Edge from: {edge_path}")
    # Launch in background and return immediately
    subprocess.Popen([
        edge_path,
        f"--remote-debugging-port={port}",
        "--restore-last-session"
    ])
    
    # Wait for the port to open
    for _ in range(10):
        time.sleep(1)
        if is_port_open(host, port):
            print("Edge remote debugging successfully started.")
            return True
            
    print("Error: Failed to launch Edge with remote debugging port enabled.")
    return False

def test_connection():
    if not launch_edge_debug():
        print("Could not start or connect to Edge debugging session.")
        return
        
    print("Connecting Playwright over CDP...")
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            print("Successfully connected to Edge via CDP!")
            print(f"Number of open browser contexts: {len(browser.contexts)}")
            
            # List open tabs
            context = browser.contexts[0]
            pages = context.pages
            print(f"Total open tabs: {len(pages)}")
            for i, page in enumerate(pages):
                print(f"Tab {i+1}: {page.title()} ({page.url[:60]})")
                
            # Let the context manager handle the connection cleanup
            pass
        except Exception as e:
            print(f"Error connecting over CDP: {e}")

if __name__ == "__main__":
    test_connection()
