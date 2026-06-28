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

from state_machine import ApplicationStateMachine
from db_infra import DatabaseEngine

class TestStateMachine(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_sm.db")
        self.db_engine = DatabaseEngine(db_path=self.db_path)
        
        # Initialize SQLite tables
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
        
        self.db_engine.execute_query("""
            CREATE TABLE IF NOT EXISTS state_transitions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT,
                from_state TEXT,
                to_state TEXT,
                timestamp TEXT,
                metadata TEXT
            )
        """)
        
        self.sm = ApplicationStateMachine(db_engine=self.db_engine)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_transition_validations(self):
        self.assertTrue(self.sm.can_transition(None, "DISCOVERED"))
        self.assertTrue(self.sm.can_transition("DISCOVERED", "OPENED"))
        self.assertTrue(self.sm.can_transition("OPENED", "RESUME_GENERATED"))
        self.assertTrue(self.sm.can_transition("QUESTIONS_ANSWERED", "REVIEW_REQUIRED"))
        
        # Invalid transitions
        self.assertFalse(self.sm.can_transition("DISCOVERED", "COMPLETED"))
        self.assertFalse(self.sm.can_transition("COMPLETED", "OPENED"))

    def test_state_transitions_and_persistence(self):
        job_id = "test_job_123"
        metadata = {"job_title": "Software Engineer", "company": "Tech Corp", "location": "Remote"}
        
        # 1. Initial Transition (None -> DISCOVERED)
        self.sm.transition(job_id, "DISCOVERED", metadata)
        self.assertEqual(self.sm.get_state(job_id), "DISCOVERED")
        
        # 2. Next Transition (DISCOVERED -> OPENED)
        self.sm.transition(job_id, "OPENED")
        self.assertEqual(self.sm.get_state(job_id), "OPENED")
        
        # 3. Transition to COMPLETED (Mapped to SUCCESS status in database)
        self.sm.transition(job_id, "COMPLETED")
        self.assertEqual(self.sm.get_state(job_id), "COMPLETED")
        
        # 4. Check transition log database entries
        rows = self.db_engine.execute_query("SELECT * FROM state_transitions WHERE job_id = ? ORDER BY id", (job_id,))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["from_state"], "None")
        self.assertEqual(rows[0]["to_state"], "DISCOVERED")
        self.assertEqual(rows[1]["from_state"], "DISCOVERED")
        self.assertEqual(rows[1]["to_state"], "OPENED")
        self.assertEqual(rows[2]["from_state"], "OPENED")
        self.assertEqual(rows[2]["to_state"], "COMPLETED")

if __name__ == "__main__":
    unittest.main()
