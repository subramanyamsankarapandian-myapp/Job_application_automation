import os
import sys
import unittest
import tempfile
import time

# Adjust paths to import from directories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)
sys.path.insert(0, os.path.join(root_dir, 'shared'))
sys.path.insert(0, os.path.join(root_dir, 'shared', 'infrastructure'))
sys.path.insert(0, os.path.join(root_dir, 'database'))
sys.path.insert(0, os.path.join(root_dir, 'engine'))

from db_infra import DatabaseEngine
from analytics_engine import AnalyticsEngine
from recovery_manager import RecoveryManager
from cleanup_agent import CleanupAgent
from security_manager import SecurityManager
from notification_hub import NotificationHub

class TestProductionSuite(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_prod.db")
        self.db_engine = DatabaseEngine(db_path=self.db_path)
        
        # Initialize schema tables
        self.db_engine.execute_query("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT,
                job_title TEXT,
                company TEXT,
                location TEXT,
                status TEXT,
                match_score INTEGER,
                date TEXT,
                error_reason TEXT
            )
        """)
        self.db_engine.execute_query("""
            CREATE TABLE IF NOT EXISTS cover_letter_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT,
                template_name TEXT,
                letter_text TEXT,
                created_at TEXT
            )
        """)
        self.db_engine.execute_query("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                action_type TEXT,
                profile_name TEXT,
                details TEXT
            )
        """)
        self.db_engine.execute_query("""
            CREATE TABLE IF NOT EXISTS ai_usage_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                action_name TEXT,
                tokens_used INTEGER,
                model_name TEXT,
                cost REAL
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

    def tearDown(self):
        # Explicitly close connections and handlers before removing folder to prevent Windows locks
        self.db_engine = None
        self.temp_dir.cleanup()

    def test_analytics_engine(self):
        engine = AnalyticsEngine(self.db_engine)
        
        # Seed test applications
        self.db_engine.execute_query("""
            INSERT INTO applications (job_id, status, match_score, date, error_reason)
            VALUES ('j1', 'SUCCESS', 90, '2026-06-28', '')
        """)
        self.db_engine.execute_query("""
            INSERT INTO applications (job_id, status, match_score, date, error_reason)
            VALUES ('j2', 'FAILED', 60, '2026-06-28', 'Selector Timeout')
        """)
        
        # Seed AI usage
        engine.log_ai_usage("Tailoring", 200, "gemini-1.5-flash", 0.005)
        
        # Assert math
        stats = engine.get_application_stats()
        self.assertEqual(stats["total"], 2)
        self.assertEqual(stats["SUCCESS"], 1)
        self.assertEqual(stats["FAILED"], 1)
        
        self.assertEqual(engine.get_success_rate(), 50.0)
        
        scores = engine.get_score_metrics()
        self.assertEqual(scores["avg_score"], 75.0)
        
        fails = engine.get_failures_breakdown()
        self.assertEqual(fails["Selector Timeout"], 1)
        
        ai = engine.get_ai_usage_stats()
        self.assertEqual(ai["total_tokens"], 200)

    def test_security_operations(self):
        sec = SecurityManager(self.db_engine, key="test_secret_key")
        
        # Obfuscation checks
        secret = "super_secret_api_key_123"
        enc = sec.encrypt_value(secret)
        self.assertNotEqual(secret, enc)
        self.assertEqual(sec.decrypt_value(enc), secret)
        
        # Hash checks
        pin_hash = sec.hash_pin("1234")
        self.assertTrue(sec.verify_profile_pin(pin_hash, "1234"))
        self.assertFalse(sec.verify_profile_pin(pin_hash, "5555"))
        
        # Audit checks
        sec.log_audit("LOGIN", "test_profile", "Authenticated successfully")
        rows = self.db_engine.execute_query("SELECT COUNT(*) as cnt FROM audit_logs")
        self.assertEqual(rows[0]["cnt"], 1)

    def test_recovery_scenarios(self):
        recovery = RecoveryManager(db_engine=self.db_engine)
        
        # Integrity checks
        self.assertTrue(recovery.check_database_health())
        
        # Transitions state recovery check
        self.db_engine.execute_query("""
            INSERT INTO state_transitions (job_id, from_state, to_state, timestamp)
            VALUES ('j10', 'DISCOVERED', 'RESUME_UPLOADED', '2026-06-28 12:00:00')
        """)
        # Interrupted at RESUME_UPLOADED -> Should fallback to OPENED to rerun safely
        state = recovery.recover_crash_state("j10")
        self.assertEqual(state, "OPENED")

    def test_cleanup_agent(self):
        temp_workspace = os.path.join(self.temp_dir.name, "temp_data")
        logs_workspace = os.path.join(self.temp_dir.name, "logs_data")
        screen_workspace = os.path.join(self.temp_dir.name, "screen_data")
        
        agent = CleanupAgent(temp_dir=temp_workspace, logs_dir=logs_workspace, screen_dir=screen_workspace)
        
        # Write dummy files
        dummy_res = os.path.join(temp_workspace, "temp_cv.pdf")
        with open(dummy_res, "w") as f:
            f.write("mock")
            
        dummy_log = os.path.join(logs_workspace, "app.log")
        with open(dummy_log, "w") as f:
            f.write("mock")
            
        # Age dummy log file back (95 days ago)
        ninety_five_days_ago = time.time() - (95 * 86400)
        os.utime(dummy_log, (ninety_five_days_ago, ninety_five_days_ago))
        
        # Run cleanup actions
        deleted_res = agent.delete_temporary_resumes(max_age_days=1)
        deleted_logs = agent.delete_old_logs(max_age_days=90)
        
        # Dummy CV is age 0, shouldn't be deleted. Old log should be deleted.
        self.assertEqual(deleted_res, 0)
        self.assertEqual(deleted_logs, 1)
        self.assertTrue(os.path.exists(dummy_res))
        self.assertFalse(os.path.exists(dummy_log))

    def test_notifications_dispatch(self):
        hub = NotificationHub({
            "desktop": {"enabled": True},
            "slack": {"enabled": False, "webhook_url": "http://mock-slack"}
        })
        
        channels = hub.send_notification("Test Alert", "Job search completed successfully.")
        self.assertIn("desktop", channels)
        self.assertNotIn("slack", channels)

if __name__ == "__main__":
    unittest.main()
