import os
import sys
import unittest
import tempfile
import sqlite3

# Adjust paths to import from directories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)
sys.path.insert(0, os.path.join(root_dir, 'shared'))
sys.path.insert(0, os.path.join(root_dir, 'database'))

from cover_letter_manager import CoverLetterManager
from db_infra import DatabaseEngine
from resume_intelligence import ResumeIntelligence

class TestCoverLetterManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_workspace = os.path.join(self.temp_dir.name, "letters")
        self.db_path = os.path.join(self.temp_dir.name, "test_clm.db")
        self.db_engine = DatabaseEngine(db_path=self.db_path)
        
        # Initialize schema tables
        self.db_engine.execute_query("""
            CREATE TABLE IF NOT EXISTS cover_letter_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT,
                template_name TEXT,
                letter_text TEXT,
                created_at TEXT
            )
        """)
        
        self.intel = ResumeIntelligence(provider="gemini")
        self.clm = CoverLetterManager(
            db_engine=self.db_engine,
            intel_engine=self.intel,
            temp_dir=self.temp_workspace
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_letter_generation_and_history(self):
        job_id = "cl_job_99"
        resume_data = {"name": "Test Name"}
        jd = "Data Developer role"
        
        # 1. First generation (saves to history)
        text1 = self.clm.generate_letter(job_id, resume_data, jd, template_name="formal")
        self.assertIn("Dear Hiring Manager", text1)
        
        # 2. Check SQLite history count
        rows = self.db_engine.execute_query("SELECT COUNT(*) as cnt FROM cover_letter_history WHERE job_id = ?", (job_id,))
        self.assertEqual(rows[0]["cnt"], 1)

        # 3. Retrieve preview
        preview = self.clm.get_preview(job_id)
        self.assertEqual(preview, text1)

    def test_document_export(self):
        job_id = "cl_export_88"
        resume_data = {"name": "Bob"}
        jd = "Cloud engineer"
        
        self.clm.generate_letter(job_id, resume_data, jd)
        
        # Export DOCX
        export_path = self.clm.export_letter(job_id, template_name="formal")
        self.assertTrue(os.path.exists(export_path))
        self.assertTrue(export_path.endswith(".docx"))

if __name__ == "__main__":
    unittest.main()
