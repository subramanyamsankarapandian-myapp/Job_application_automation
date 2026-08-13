import os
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

def prepare_assets():
    print("==========================================================")
    print("ANTIGRAVITY BUILD PREPARATION ENGINE v3.0")
    print("==========================================================")

    react_dir = os.path.join(root_dir, "desktop")
    build_dir = os.path.join(root_dir, "build")

    # 1. Compile React frontend using Vite
    print("\nStep 1: Compiling React + Tailwind assets via Vite...")
    run_command("npm run build", cwd=react_dir)

    # 2. Compile Python binary to build/dashboard
    print("\nStep 2: Compiling Python backend binary to build/dashboard...")
    pyinstaller_bin = os.path.join(root_dir, "venv", "Scripts", "pyinstaller.exe")
    if not os.path.exists(pyinstaller_bin):
        pyinstaller_bin = "pyinstaller"

    hidden_imports = [
        "engine.ats.workday", "engine.ats.greenhouse", "engine.ats.lever",
        "engine.ats.oracle", "engine.ats.successfactors", "engine.ats.icims",
        "engine.ats.smartrecruiters", "engine.ats.taleo", "engine.ats.ashby",
        "engine.ats.jobvite", "engine.ats.bamboohr", "engine.ats.recruitee",
        "engine.ats.generic"
    ]
    hidden_args = " ".join([f'--hidden-import "{x}"' for x in hidden_imports])

    cmd = (
        f'"{pyinstaller_bin}" --onedir --clean --noconfirm --name dashboard '
        f'{hidden_args} '
        f'--workpath "{os.path.join(root_dir, "build", "work")}" '
        f'--paths "{os.path.join(root_dir, "database")}" '
        f'--paths "{os.path.join(root_dir, "shared")}" '
        f'--paths "{os.path.join(root_dir, "engine")}" '
        f'--paths "{os.path.join(root_dir, "desktop")}" '
        f'--paths "{root_dir}" '
        f'--distpath "{build_dir}" "{os.path.join(react_dir, "dashboard.py")}"'
    )
    run_command(cmd, cwd=root_dir)

    print("\nStep 3: Build preparation completed successfully!")
    print("All assets are prepared under desktop/dist and build/dashboard.")
    print("==========================================================")

if __name__ == "__main__":
    prepare_assets()
