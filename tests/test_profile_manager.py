import os
import sys
import unittest
import tempfile
import json
import sqlite3

# Adjust paths to import from directories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)
sys.path.insert(0, os.path.join(root_dir, 'shared'))
sys.path.insert(0, os.path.join(root_dir, 'database'))

from profile_manager import ProfileManager
from db_infra import DatabaseEngine

class TestProfileManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.profiles_dir = os.path.join(self.temp_dir.name, "profiles")
        self.db_path = os.path.join(self.temp_dir.name, "test_pm.db")
        self.db_engine = DatabaseEngine(db_path=self.db_path)
        
        # Initialize schemas
        self.db_engine.execute_query("""
            CREATE TABLE IF NOT EXISTS profile_metrics (
                profile_name TEXT,
                date TEXT,
                applied_count INTEGER DEFAULT 0,
                PRIMARY KEY (profile_name, date)
            )
        """)
        
        self.pm = ProfileManager(db_engine=self.db_engine, profiles_dir=self.profiles_dir)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_import_export_profile(self):
        profile_data = {
            "personal_info": {"name": "Bob Programmer"},
            "preferred_roles": ["Developer"],
            "minimum_match_score": 80
        }
        
        # Import
        self.pm.import_profile("bob", profile_data)
        
        # Export
        exported = self.pm.export_profile("bob")
        self.assertEqual(exported["personal_info"]["name"], "Bob Programmer")
        self.assertEqual(exported["minimum_match_score"], 80)

    def test_switch_profile_and_paths(self):
        profile_data = {
            "personal_info": {"name": "Alice Code"},
            "preferred_roles": ["Architect"]
        }
        self.pm.import_profile("alice", profile_data)
        
        # Switch
        self.pm.switch_profile("alice")
        
        self.assertEqual(self.pm.get_active_profile_name(), "alice")
        
        # Verify custom resume path
        expected_resume = os.path.join(self.profiles_dir, "alice_resume.pdf")
        self.assertEqual(self.pm.get_active_resume_path(), expected_resume)
        
        # Verify custom browser path
        self.assertEqual(self.pm.get_active_browser_profile_path(), "storage/edge-profile-alice")

    def test_daily_limits_and_db_counters(self):
        profile_name = "test_limit_profile"
        
        # 1. Under limit (current = 0, limit = 3)
        self.assertTrue(self.pm.check_daily_limit(profile_name, max_limit=3))
        
        # 2. Increment count to 1
        self.pm.increment_daily_count(profile_name)
        self.assertTrue(self.pm.check_daily_limit(profile_name, max_limit=3))
        
        # 3. Increment to 2, then 3
        self.pm.increment_daily_count(profile_name)
        self.pm.increment_daily_count(profile_name)
        
        # At count = 3, check_daily_limit(limit=3) should return False
        self.assertFalse(self.pm.check_daily_limit(profile_name, max_limit=3))
        
        # check_daily_limit(limit=5) should still return True
        self.assertTrue(self.pm.check_daily_limit(profile_name, max_limit=5))

if __name__ == "__main__":
    unittest.main()
