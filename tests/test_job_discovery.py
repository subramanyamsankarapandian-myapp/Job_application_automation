import os
import sys
import unittest
import tempfile

# Adjust paths to import from directories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)
sys.path.insert(0, os.path.join(root_dir, 'engine'))
sys.path.insert(0, os.path.join(root_dir, 'database'))

from job_discovery import (
    JobDiscoveryEngine,
    NormalizedJob,
    BaseDiscoveryProvider,
    MockLinkedInProvider,
    MockWorkdayProvider,
    MockLeverProvider,
    MockGreenhouseProvider,
    MockCareerPagesProvider
)
from db_infra import DatabaseEngine

class TestJobDiscovery(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_discovery.db")
        self.db_engine = DatabaseEngine(db_path=self.db_path)
        
        # Create applications table
        self.db_engine.execute_query("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                job_id TEXT,
                job_title TEXT,
                company TEXT,
                location TEXT,
                status TEXT,
                submitted_time TEXT
            )
        """)
        
        self.engine = JobDiscoveryEngine(db_engine=self.db_engine)
        
        # Register mock providers
        self.engine.register_provider("linkedin", MockLinkedInProvider())
        self.engine.register_provider("workday", MockWorkdayProvider())
        self.engine.register_provider("lever", MockLeverProvider())
        self.engine.register_provider("greenhouse", MockGreenhouseProvider())
        self.engine.register_provider("careerpages", MockCareerPagesProvider())

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_provider_registration(self):
        self.assertIn("linkedin", self.engine.providers)
        self.assertIn("workday", self.engine.providers)
        self.assertIn("lever", self.engine.providers)
        self.assertIn("greenhouse", self.engine.providers)
        self.assertIn("careerpages", self.engine.providers)

        # Confirm registering invalid provider throws type error
        with self.assertRaises(TypeError):
            self.engine.register_provider("invalid", "NotAProviderInstance")

    def test_normalization_schemes(self):
        # 1. Test standard LinkedIn naming convention
        raw_li = {"job_id": "li_99", "role": "Engineer", "company_name": "OpenAI", "location": "SF"}
        norm_li = self.engine.normalize(raw_li, "linkedin")
        self.assertEqual(norm_li.job_id, "li_99")
        self.assertEqual(norm_li.title, "Engineer")
        self.assertEqual(norm_li.company, "OpenAI")
        self.assertEqual(norm_li.location, "SF")
        self.assertEqual(norm_li.provider, "linkedin")

        # 2. Test Workday naming convention (id, title, company)
        raw_wd = {"id": "wd_88", "title": "Developer", "company": "Workday", "link": "https://workday.com"}
        norm_wd = self.engine.normalize(raw_wd, "workday")
        self.assertEqual(norm_wd.job_id, "wd_88")
        self.assertEqual(norm_wd.title, "Developer")
        self.assertEqual(norm_wd.company, "Workday")
        self.assertEqual(norm_wd.url, "https://workday.com")

    def test_duplicate_filtering(self):
        # Insert a pre-existing application
        self.db_engine.execute_query("""
            INSERT INTO applications (date, job_id, job_title, company, location, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ("2026-06-28", "li_101", "Python Engineer", "OpenAI", "San Francisco", "SUCCESS"))
        
        # Test discovery on LinkedIn
        # MockLinkedInProvider returns 'li_101' (duplicate) and 'li_102' (new)
        jobs = self.engine.discover_jobs("linkedin", "Python", "San Francisco")
        
        # Verified that only li_102 is returned, li_101 was filtered out as duplicate
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0].job_id, "li_102")
        self.assertEqual(jobs[0].company, "Google")

if __name__ == "__main__":
    unittest.main()
