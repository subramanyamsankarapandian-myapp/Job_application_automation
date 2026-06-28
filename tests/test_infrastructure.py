import os
import sys
import unittest
import tempfile
import json
import logging
import sqlite3

# Adjust paths to import from directories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)
sys.path.insert(0, os.path.join(root_dir, 'shared'))
sys.path.insert(0, os.path.join(root_dir, 'shared', 'infrastructure'))
sys.path.insert(0, os.path.join(root_dir, 'database'))

# Import infrastructure modules
import env_loader
from settings_manager import SettingsManager
import logger
from error_handler import ErrorHandler
from db_infra import DatabaseEngine
from ipc_contracts import ActiveRunContract
from di_container import DIContainer

class TestInfrastructure(unittest.TestCase):
    def setUp(self):
        # Setup temporary workspace directory
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = self.temp_dir.name

    def tearDown(self):
        # Close and remove any active logging handlers to release file locks on Windows
        root_logger = logging.getLogger()
        for handler in list(root_logger.handlers):
            handler.close()
            root_logger.removeHandler(handler)
        self.temp_dir.cleanup()

    def test_env_loader(self):
        env_content = """
        TEST_STR=Hello
        TEST_INT=42
        TEST_FLOAT=3.14
        TEST_BOOL=True
        TEST_LIST=item1, item2, item3
        # Comment line
        """
        env_path = os.path.join(self.workspace, ".env")
        with open(env_path, "w", encoding="utf-8") as f:
            f.write(env_content)

        # Load environment
        loaded = env_loader.load_env(env_path)
        self.assertTrue(loaded)

        # Cast assertions
        self.assertEqual(env_loader.get_env("TEST_STR"), "Hello")
        self.assertEqual(env_loader.get_env("TEST_INT", cast_type=int), 42)
        self.assertEqual(env_loader.get_env("TEST_FLOAT", cast_type=float), 3.14)
        self.assertEqual(env_loader.get_env("TEST_BOOL", cast_type=bool), True)
        self.assertEqual(env_loader.get_env("TEST_LIST", cast_type=list), ["item1", "item2", "item3"])
        self.assertIsNone(env_loader.get_env("NON_EXISTENT"))
        self.assertEqual(env_loader.get_env("NON_EXISTENT", default="DefaultVal"), "DefaultVal")

    def test_settings_manager(self):
        config_data = {
            "browser": {"debugging_port": 9222, "debugging_host": "127.0.0.1"},
            "search": {"max_pages": 5}
        }
        profile_data = {
            "personal_info": {"name": "Test User"},
            "preferred_roles": ["Engineer"],
            "preferred_locations": ["Chennai"],
            "minimum_match_score": 70
        }

        cfg_path = os.path.join(self.workspace, "config.json")
        prof_path = os.path.join(self.workspace, "profile.json")

        with open(cfg_path, "w", encoding="utf-8") as f:
            json.dump(config_data, f)
        with open(prof_path, "w", encoding="utf-8") as f:
            json.dump(profile_data, f)

        # SettingsManager run
        sm = SettingsManager()
        sm.load_config(cfg_path)
        sm.load_profile(prof_path)

        # Validate path mapping
        self.assertEqual(sm.get_config_val("browser.debugging_port"), 9222)
        self.assertEqual(sm.get_config_val("browser.debugging_host"), "127.0.0.1")
        self.assertEqual(sm.get_profile_val("personal_info.name"), "Test User")
        self.assertEqual(sm.get_profile_val("preferred_roles"), ["Engineer"])
        self.assertIsNone(sm.get_config_val("browser.invalid_key"))
        self.assertEqual(sm.get_config_val("browser.invalid_key", default="Fallback"), "Fallback")

        # Validate schemas
        is_valid, errors = sm.validate_schema()
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)

    def test_logger(self):
        # Override log locations inside temp workspace
        logger.LOG_DIR = os.path.join(self.workspace, "logs")
        logger.APP_LOG_PATH = os.path.join(logger.LOG_DIR, "application.log")
        logger.ERR_LOG_PATH = os.path.join(logger.LOG_DIR, "errors.log")

        logger.setup_logging()
        test_log = logger.get_logger("test")
        
        test_log.info("Info log details")
        test_log.error("Error log details")

        # Confirm files are created
        self.assertTrue(os.path.exists(logger.APP_LOG_PATH))
        self.assertTrue(os.path.exists(logger.ERR_LOG_PATH))

        # Check logs contain matching entries
        with open(logger.APP_LOG_PATH, "r", encoding="utf-8") as f:
            content = f.read()
            self.assertIn("Info log details", content)
            self.assertIn("Error log details", content)

    def test_error_handler(self):
        err_log = os.path.join(self.workspace, "logs", "errors.log")
        handler = ErrorHandler(log_path=err_log)

        try:
            raise ValueError("Test error exception execution")
        except Exception as e:
            classified = handler.handle_exception(e, context="Test Context")
            
        self.assertTrue(os.path.exists(err_log))
        with open(err_log, "r", encoding="utf-8") as f:
            content = f.read()
            self.assertIn("Test error exception execution", content)
            self.assertIn("Test Context", content)
            self.assertIn("ValueError", content)

    def test_db_infra(self):
        db_path = os.path.join(self.workspace, "test.db")
        db = DatabaseEngine(db_path=db_path)

        # Setup Table
        db.execute_query("""
            CREATE TABLE IF NOT EXISTS test_table (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL
            )
        """)

        # Execute inserts
        db.execute_query("INSERT INTO test_table (name) VALUES (?)", ("Alice",))
        db.execute_query("INSERT INTO test_table (name) VALUES (?)", ("Bob",))

        # Read Table
        rows = db.execute_query("SELECT * FROM test_table ORDER BY name")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["name"], "Alice")
        self.assertEqual(rows[1]["name"], "Bob")

        # Transaction rollback test
        try:
            db.execute_transaction([
                ("INSERT INTO test_table (name) VALUES (?)", ("Charlie",)),
                ("INSERT INTO test_table (invalid_column) VALUES (?)", ("David",)) # Fails
            ])
        except Exception:
            pass

        # Verify Charlie is NOT present (transaction rolled back)
        charlie_rows = db.execute_query("SELECT * FROM test_table WHERE name = ?", ("Charlie",))
        self.assertEqual(len(charlie_rows), 0)

    def test_ipc_contracts(self):
        ipc_file = os.path.join(self.workspace, "active_run.json")
        contract = ActiveRunContract(status="Processing", current_job="Job A", start_ts=100.0, last_update_ts=200.0)

        # Serialize
        contract.write_to_file(ipc_file)
        self.assertTrue(os.path.exists(ipc_file))

        # Deserialize and Validate
        loaded = ActiveRunContract.read_from_file(ipc_file)
        self.assertEqual(loaded.status, "Processing")
        self.assertEqual(loaded.current_job, "Job A")
        self.assertEqual(loaded.start_ts, 100.0)
        self.assertEqual(loaded.last_update_ts, 200.0)

    def test_di_container(self):
        container = DIContainer()

        # Register instance singleton
        sm = SettingsManager()
        container.register_singleton("settings", sm)

        # Register provider callable
        container.register_provider("db", lambda c: DatabaseEngine(db_path=os.path.join(self.workspace, "app.db")))

        self.assertTrue(container.has("settings"))
        self.assertTrue(container.has("db"))

        # Resolve
        resolved_sm = container.resolve("settings")
        self.assertIs(resolved_sm, sm)

        resolved_db1 = container.resolve("db")
        resolved_db2 = container.resolve("db")
        # Assert provider caching acts as singleton on resolve
        self.assertIs(resolved_db1, resolved_db2)

if __name__ == "__main__":
    unittest.main()
