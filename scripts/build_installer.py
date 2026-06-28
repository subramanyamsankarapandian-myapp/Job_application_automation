import os
import shutil
import subprocess
import sys

# Adjust path to include the project root
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def run_command(cmd, cwd=None):
    print(f"Running: {cmd} in {cwd or 'root'}")
    res = subprocess.run(cmd, shell=True, cwd=cwd)
    if res.returncode != 0:
        print(f"Command failed: {cmd}")
        sys.exit(1)

def build_production_distribution():
    print("==========================================================")
    print("PRODUCTION BUILD AND PACKAGING ENGINE v3.0")
    print("==========================================================")
    
    react_dir = os.path.join(root_dir, "desktop")
    dist_dir = os.path.join(root_dir, "dist-release")
    
    # 1. Clear previous release directories
    if os.path.exists(dist_dir):
        print(f"Clearing old release folder: {dist_dir}")
        shutil.rmtree(dist_dir)
    os.makedirs(dist_dir, exist_ok=True)
    
    # 2. Build React bundles
    print("\nStep 1: Compiling React + Tailwind assets via Vite...")
    run_command("npm run build", cwd=react_dir)
    
    # 3. Copy built artifacts to dist-release
    print("\nStep 2: Copying compiled static web assets to distribution folder...")
    shutil.copytree(os.path.join(react_dir, "dist"), os.path.join(dist_dir, "frontend"))
    
    # 4. Copy Electron main wrappers
    shutil.copy(os.path.join(react_dir, "main.cjs"), dist_dir)
    shutil.copy(os.path.join(react_dir, "package.json"), dist_dir)
    
    # 4.1 Copy branding assets
    shutil.copytree(os.path.join(root_dir, "assets"), os.path.join(dist_dir, "assets"))
    
    # 5. Create basic runtime launchers
    launcher_path = os.path.join(dist_dir, "launch_dashboard.bat")
    with open(launcher_path, "w") as f:
        f.write("@echo off\n")
        f.write("echo Launching Antigravity Job Application Dashboard...\n")
        f.write("npm install --production\n")
        f.write("npx electron .\n")
        
    print("\nStep 3: Creating launcher scripts...")
    print(f"Distribution build completed successfully at: {dist_dir}")
    print("To test the packaged launcher: run launch_dashboard.bat inside dist-release.")
    print("==========================================================")

if __name__ == "__main__":
    build_production_distribution()
