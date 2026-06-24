import os
import shutil
import datetime

def reset_workspace():
    print("="*60)
    print("WORKSPACE RESET UTILITY")
    print("="*60)
    print("This will archive all logs, screenshots, reports, and generated resumes.")
    print("Your input/ profile and resume configurations will be preserved.")
    print("="*60)
    
    confirm = input("Are you sure you want to reset and archive the workspace? (y/n): ").strip().lower()
    if confirm != 'y':
        print("Reset cancelled.")
        return
        
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_dir = os.path.join("archive", f"reset_{timestamp}")
    os.makedirs(archive_dir, exist_ok=True)
    print(f"Created archive directory: {archive_dir}")
    
    # Paths to archive
    paths_to_archive = [
        ("logs", "logs"),
        ("screenshots", "screenshots"),
        (os.path.join("output", "generated_resumes"), "generated_resumes"),
        (os.path.join("output", "reports"), "reports")
    ]
    
    for src_dir, dest_name in paths_to_archive:
        if os.path.exists(src_dir):
            dest_dir = os.path.join(archive_dir, dest_name)
            os.makedirs(dest_dir, exist_ok=True)
            files = os.listdir(src_dir)
            moved_count = 0
            for f in files:
                src_path = os.path.join(src_dir, f)
                dest_path = os.path.join(dest_dir, f)
                if os.path.isfile(src_path):
                    shutil.move(src_path, dest_path)
                    moved_count += 1
            print(f"Archived {moved_count} files from '{src_dir}' to '{dest_dir}'")
            
    print("\nWorkspace successfully reset and archived.")
    print("Required configurations (input/profile.json, config.json, input/resume.pdf) were preserved.")
    print("="*60)

if __name__ == "__main__":
    reset_workspace()
