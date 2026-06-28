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
import subprocess
import time

# Kill existing Edge instances first to release port and profile locks
subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if os.path.exists(edge_path):
    print("Launching Microsoft Edge in headless debugging mode (detached)...")
    # 0x00000008 is DETACHED_PROCESS
    subprocess.Popen(
        [
            edge_path,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--remote-debugging-port=9222",
            "--user-data-dir=f:\\jobs automation\\storage\\edge-profile"
        ],
        creationflags=0x00000008
    )
    print("Launch command sent successfully.")
else:
    print(f"Error: Edge not found at {edge_path}")
