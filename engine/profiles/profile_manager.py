import os
import json
import datetime
import logging

logger = logging.getLogger("platform.profile_manager")

class ProfileManager:
    """
    Manages candidate profiles, master resumes, browser profiles,
    daily limits, and profile switching operations.
    """
    def __init__(self, db_engine=None, profiles_dir="storage/input/profiles"):
        self.db_engine = db_engine
        self.profiles_dir = profiles_dir
        self.active_profile = "default"
        self.active_data = {}
        os.makedirs(self.profiles_dir, exist_ok=True)

    def import_profile(self, profile_name, profile_data):
        """
        Saves candidate preference data as a JSON profile file
        inside storage/input/profiles/.
        """
        if not isinstance(profile_data, dict):
            raise TypeError("Profile configuration must be a dictionary.")
        
        filepath = os.path.join(self.profiles_dir, f"{profile_name}.json")
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(profile_data, f, indent=2)
        logger.info(f"Imported profile: {profile_name} to {filepath}")
        return filepath

    def export_profile(self, profile_name):
        """
        Reads candidate configuration from target profile JSON.
        """
        filepath = os.path.join(self.profiles_dir, f"{profile_name}.json")
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Profile not found: {profile_name}")
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)

    def switch_profile(self, profile_name):
        """
        Loads profile configurations, setting resume paths and browser profile folders.
        """
        filepath = os.path.join(self.profiles_dir, f"{profile_name}.json")
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Profile configuration not found: {profile_name}")
        
        with open(filepath, "r", encoding="utf-8") as f:
            self.active_data = json.load(f)
            
        self.active_profile = profile_name
        logger.info(f"Switched active candidate profile to: {profile_name}")
        return self.active_data

    def get_active_profile_name(self):
        """Returns name of active profile."""
        return self.active_profile

    def get_active_resume_path(self):
        """Returns standard master resume path for active profile."""
        return os.path.join(self.profiles_dir, f"{self.active_profile}_resume.pdf")

    def get_active_browser_profile_path(self):
        """Returns isolated browser debugging profile folder path."""
        return f"storage/edge-profile-{self.active_profile}"

    def check_daily_limit(self, profile_name, max_limit):
        """
        Queries SQLite profile_metrics to verify if the profile has
        exceeded its daily submission limits.
        """
        if not self.db_engine:
            # Fallback for testing when DB engine is unconfigured
            return True
            
        date_str = datetime.date.today().isoformat()
        query = "SELECT applied_count FROM profile_metrics WHERE profile_name = ? AND date = ?"
        rows = self.db_engine.execute_query(query, (profile_name, date_str))
        if rows:
            return rows[0]["applied_count"] < max_limit
        return True

    def increment_daily_count(self, profile_name):
        """
        Increments the daily applied counts in SQLite for the profile.
        """
        if not self.db_engine:
            return
            
        date_str = datetime.date.today().isoformat()
        # Try inserting or updating
        query_check = "SELECT applied_count FROM profile_metrics WHERE profile_name = ? AND date = ?"
        rows = self.db_engine.execute_query(query_check, (profile_name, date_str))
        
        if rows:
            query_update = "UPDATE profile_metrics SET applied_count = applied_count + 1 WHERE profile_name = ? AND date = ?"
            self.db_engine.execute_query(query_update, (profile_name, date_str))
        else:
            query_insert = "INSERT INTO profile_metrics (profile_name, date, applied_count) VALUES (?, ?, 1)"
            self.db_engine.execute_query(query_insert, (profile_name, date_str))
        logger.info(f"Incremented daily metrics counter for profile: {profile_name}")
