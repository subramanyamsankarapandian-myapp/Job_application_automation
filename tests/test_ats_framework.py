import os
import sys
import unittest
import asyncio

# Adjust paths to import from directories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)
sys.path.insert(0, os.path.join(root_dir, 'engine'))
sys.path.insert(0, os.path.join(root_dir, 'engine', 'ats'))

from ats_framework import ATSRouter

class TestATSHandlerRouting(unittest.TestCase):
    def setUp(self):
        self.router = ATSRouter()

    def test_platform_url_detection(self):
        # Greenhouse detection
        self.assertEqual(self.router.detect_platform("https://boards.greenhouse.io/stripe/jobs/401"), "greenhouse")
        
        # Lever detection
        self.assertEqual(self.router.detect_platform("https://jobs.lever.co/figma/301"), "lever")
        
        # Workday detection
        self.assertEqual(self.router.detect_platform("https://company.myworkdayjobs.com/en-US/Careers"), "workday")
        
        # Fallback Generic detection
        self.assertEqual(self.router.detect_platform("https://example.com/jobs"), "generic")

    def test_dynamic_handler_loading(self):
        # Load Lever
        handler = self.router.get_handler("lever")
        self.assertIsNotNone(handler)
        self.assertTrue(hasattr(handler, "apply"))
        self.assertTrue(callable(handler.apply))

        # Load Greenhouse
        handler = self.router.get_handler("greenhouse")
        self.assertIsNotNone(handler)
        self.assertTrue(hasattr(handler, "apply"))
        
        # Load Workday
        handler = self.router.get_handler("workday")
        self.assertIsNotNone(handler)
        self.assertTrue(hasattr(handler, "apply"))

    def test_missing_handler_fallback(self):
        # Querying an invalid/non-existent platform name should fallback to 'generic' handler
        handler = self.router.get_handler("invalid_ats_name")
        self.assertIsNotNone(handler)
        self.assertTrue(hasattr(handler, "apply"))

if __name__ == "__main__":
    unittest.main()
