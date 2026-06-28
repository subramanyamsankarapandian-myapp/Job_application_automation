import os
import time
import shutil
import logging

logger = logging.getLogger("platform.cleanup")

class CleanupAgent:
    """
    Automates disk space conservation by purging temporary resume files,
    cover letters, log files older than 90 days, screenshots, and browser cache.
    """
    def __init__(self, temp_dir="storage/temp", logs_dir="storage/logs", screen_dir="storage/screenshots"):
        self.temp_dir = temp_dir
        self.logs_dir = logs_dir
        self.screen_dir = screen_dir
        
        # Ensure directories exist
        os.makedirs(self.temp_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)
        os.makedirs(self.screen_dir, exist_ok=True)

    def delete_temporary_resumes(self, max_age_days=7):
        """Wipes tailored resume docx/pdf files exceeding age settings."""
        return self._delete_files_by_age(self.temp_dir, max_age_days, suffix=".pdf") + \
               self._delete_files_by_age(self.temp_dir, max_age_days, suffix=".docx")

    def delete_cover_letters(self, max_age_days=7):
        """Wipes compiled cover letters exceeding age settings."""
        # Matches Cover_Letter_ prefix if structured
        return self._delete_files_by_age(self.temp_dir, max_age_days, prefix="Cover_Letter_")

    def delete_screenshots_and_snapshots(self, max_age_days=14):
        """Wipes browser action screens and DOM snapshots."""
        return self._delete_files_by_age(self.screen_dir, max_age_days)

    def delete_old_logs(self, max_age_days=90):
        """Wipes standard log files older than 90 days."""
        return self._delete_files_by_age(self.logs_dir, max_age_days, suffix=".log")

    def clean_browser_cache(self, user_context_parent="storage"):
        """Clears browser cache folders inside isolated Edge context directories."""
        cleaned_dirs = 0
        if not os.path.exists(user_context_parent):
            return 0
            
        for name in os.listdir(user_context_parent):
            if name.startswith("edge-profile-"):
                cache_path = os.path.join(user_context_parent, name, "Default", "Cache")
                if os.path.exists(cache_path):
                    try:
                        shutil.rmtree(cache_path)
                        cleaned_dirs += 1
                    except Exception as e:
                        logger.warning(f"Could not purge cache directory {cache_path}: {e}")
        logger.info(f"Purged {cleaned_dirs} isolated browser profile cache instances.")
        return cleaned_dirs

    def on_startup(self):
        """Triggered immediately when the application launches."""
        logger.info("Running Startup Cleanup Routine...")
        deleted_res = self.delete_temporary_resumes(max_age_days=7)
        deleted_logs = self.delete_old_logs(max_age_days=90)
        logger.info(f"Startup Cleanup done. Removed {deleted_res} temp files and {deleted_logs} old logs.")
        return deleted_res + deleted_logs

    def hourly_maintenance(self):
        """Triggered periodically in background loops."""
        logger.info("Running Periodic Hourly Cleanup...")
        deleted_scr = self.delete_screenshots_and_snapshots(max_age_days=14)
        deleted_res = self.delete_temporary_resumes(max_age_days=7)
        return deleted_scr + deleted_res

    def on_shutdown(self):
        """Triggered when the agent loop exits."""
        logger.info("Running Shutdown Cleanup Routine...")
        # Clear temporary folders and cache directories
        deleted_res = self.delete_temporary_resumes(max_age_days=0) # Clears all temp resumes
        deleted_cls = self.delete_cover_letters(max_age_days=0)
        cleaned_caches = self.clean_browser_cache()
        logger.info("Shutdown Cleanup completed successfully.")
        return deleted_res + deleted_cls + cleaned_caches

    # Internal File Deletion Logic

    def _delete_files_by_age(self, directory, max_age_days, prefix=None, suffix=None):
        if not os.path.exists(directory):
            return 0
            
        deleted_count = 0
        now = time.time()
        max_age_seconds = max_age_days * 86400

        for root, dirs, files in os.walk(directory):
            for file in files:
                # Filter rules
                if prefix and not file.startswith(prefix):
                    continue
                if suffix and not file.endswith(suffix):
                    continue
                    
                filepath = os.path.join(root, file)
                try:
                    mtime = os.path.getmtime(filepath)
                    if (now - mtime) >= max_age_seconds:
                        os.remove(filepath)
                        deleted_count += 1
                except Exception as e:
                    logger.warning(f"Failed to delete {filepath}: {e}")
        return deleted_count
