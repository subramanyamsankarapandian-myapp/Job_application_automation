import os
import sys
import unittest
import tempfile
import asyncio

# Adjust paths to import from directories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)
sys.path.insert(0, os.path.join(root_dir, 'engine'))

from browser_manager import BrowserManager

class TestBrowserManager(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.profile_path = os.path.join(self.temp_dir.name, "edge-profile")
        self.manager = BrowserManager(host="127.0.0.1", port=9999, profile_path=self.profile_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_initialization_properties(self):
        self.assertEqual(self.manager.host, "127.0.0.1")
        self.assertEqual(self.manager.port, 9999)
        self.assertEqual(self.manager.profile_path, self.profile_path)
        self.assertIsNone(self.manager.playwright)
        self.assertIsNone(self.manager.browser)
        self.assertIsNone(self.manager.edge_process)

    def test_health_check_offline(self):
        # Health check on an inactive port (9999) should return False
        is_healthy = asyncio.run(self.manager.health_check())
        self.assertFalse(is_healthy)

    def test_session_validation_mock_failure(self):
        # Session check should return False when no page is provided or page navigation fails
        class DummyPage:
            def __init__(self):
                self.url = "https://www.linkedin.com/login"
            def on(self, event, handler):
                pass
            async def goto(self, url, wait_until=None, timeout=None):
                pass
        
        dummy = DummyPage()
        is_valid = asyncio.run(self.manager.validate_session(dummy))
        self.assertFalse(is_valid)

if __name__ == "__main__":
    unittest.main()
