import os
import sys
import unittest
import tempfile
import time

# Adjust paths to import from directories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)
sys.path.insert(0, os.path.join(root_dir, 'shared'))

from resume_intelligence import ResumeIntelligence

class TestResumeIntelligence(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.intel = ResumeIntelligence(provider="gemini")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_provider_initialization(self):
        self.assertEqual(self.intel.provider, "gemini")
        
        intel_claude = ResumeIntelligence(provider="claude", api_key="test_key")
        self.assertEqual(intel_claude.provider, "claude")
        self.assertEqual(intel_claude.api_key, "test_key")

    def test_mock_fallback_methods(self):
        resume_data = {"skills": ["Python", "SQL"]}
        jd = "Wanted Spark and Kafka data engineer"
        
        # Test ATS Score (expected return type is integer)
        score = self.intel.calculate_ats_score(resume_data, jd)
        self.assertIsInstance(score, int)
        self.assertTrue(0 <= score <= 100)
        
        # Test keywords optimization
        keywords = self.intel.optimize_keywords(resume_data, jd)
        self.assertIn("Spark", keywords)
        
        # Test skill gap analysis
        gap = self.intel.analyze_skill_gap(resume_data, jd)
        self.assertIn("AWS", gap)
        
        # Test resume optimization text
        optimized = self.intel.optimize_resume(resume_data, jd)
        self.assertIn("Tailored Summary", optimized)

    def test_temporary_files_rotation(self):
        # Create temp folder
        temp_workspace = os.path.join(self.temp_dir.name, "temp_resumes")
        os.makedirs(temp_workspace, exist_ok=True)
        
        # 1. Create a "new" file (age = 0)
        new_file = os.path.join(temp_workspace, "new_resume.pdf")
        with open(new_file, "w") as f:
            f.write("New CV content")
            
        # 2. Create an "old" file (age = 10 days)
        old_file = os.path.join(temp_workspace, "old_resume.pdf")
        with open(old_file, "w") as f:
            f.write("Old CV content")
            
        # Modify old file timestamp back to 10 days ago (10 * 86400 seconds)
        ten_days_ago = time.time() - (10 * 86400)
        os.utime(old_file, (ten_days_ago, ten_days_ago))
        
        # Run cleanup (limit = 7 days)
        deleted = self.intel.cleanup_temporary_files(temp_workspace, max_age_days=7)
        
        # Verify that only the old file was deleted
        self.assertEqual(deleted, 1)
        self.assertTrue(os.path.exists(new_file))
        self.assertFalse(os.path.exists(old_file))

if __name__ == "__main__":
    unittest.main()
