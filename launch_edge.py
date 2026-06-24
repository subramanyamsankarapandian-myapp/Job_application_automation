import os
import subprocess

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if os.path.exists(edge_path):
    print("Launching Microsoft Edge with remote debugging (detached)...")
    # 0x00000008 is the Windows API flag for DETACHED_PROCESS
    # 0x00000010 is CREATE_NEW_CONSOLE
    # We will use DETACHED_PROCESS to run in background independently
    subprocess.Popen(
        [edge_path, "--remote-debugging-port=9222", "--restore-last-session"],
        creationflags=0x00000008
    )
    print("Launch command sent successfully.")
else:
    print(f"Error: Edge not found at {edge_path}")
