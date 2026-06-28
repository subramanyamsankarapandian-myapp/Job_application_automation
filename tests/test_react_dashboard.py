import os
import sys
import json
import unittest

# Adjust paths to import from directories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)

class TestReactDashboardAssets(unittest.TestCase):
    def setUp(self):
        self.dashboard_dir = os.path.join(root_dir, "desktop")

    def test_project_structure(self):
        # Verify core react + electron paths exist
        self.assertTrue(os.path.exists(self.dashboard_dir))
        self.assertTrue(os.path.exists(os.path.join(self.dashboard_dir, "package.json")))
        self.assertTrue(os.path.exists(os.path.join(self.dashboard_dir, "main.cjs")))
        self.assertTrue(os.path.exists(os.path.join(self.dashboard_dir, "tailwind.config.js")))
        self.assertTrue(os.path.exists(os.path.join(self.dashboard_dir, "postcss.config.js")))
        self.assertTrue(os.path.exists(os.path.join(self.dashboard_dir, "src", "App.jsx")))
        self.assertTrue(os.path.exists(os.path.join(self.dashboard_dir, "src", "index.css")))

    def test_package_json_configuration(self):
        with open(os.path.join(self.dashboard_dir, "package.json"), "r", encoding="utf-8") as f:
            data = json.load(f)
            
        self.assertEqual(data.get("main"), "main.cjs")
        self.assertIn("start", data.get("scripts", {}))
        self.assertIn("vite", data.get("scripts", {}).get("dev", ""))

if __name__ == "__main__":
    unittest.main()
