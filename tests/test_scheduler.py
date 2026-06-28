import os
import sys
import unittest
import datetime

# Adjust paths to import from directories
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)
sys.path.insert(0, os.path.join(root_dir, 'engine'))

from scheduler import JobScheduler

class TestScheduler(unittest.TestCase):
    def setUp(self):
        # Setup scheduler with 9:00 - 18:00 working window
        self.scheduler = JobScheduler(start_hour=9, end_hour=18, max_daily_limit=5, retry_limit=2)

    def test_priority_queue_sorting(self):
        # Add jobs in random priority order
        self.scheduler.add_job({"job_id": "job_low", "title": "Low Priority"}, priority=3)
        self.scheduler.add_job({"job_id": "job_high", "title": "High Priority"}, priority=1)
        self.scheduler.add_job({"job_id": "job_med", "title": "Med Priority"}, priority=2)

        self.assertEqual(self.scheduler.get_queue_length(), 3)

        # Retrieve and verify priority order (1 -> 2 -> 3)
        first = self.scheduler.get_next_job()
        self.assertEqual(first["job_id"], "job_high")

        second = self.scheduler.get_next_job()
        self.assertEqual(second["job_id"], "job_med")

        third = self.scheduler.get_next_job()
        self.assertEqual(third["job_id"], "job_low")

        self.assertEqual(self.scheduler.get_queue_length(), 0)

    def test_pause_and_resume(self):
        self.scheduler.add_job({"job_id": "job_1"}, priority=2)
        
        # Pause
        self.scheduler.pause()
        self.assertTrue(self.scheduler.is_paused)
        self.assertIsNone(self.scheduler.get_next_job())

        # Resume
        self.scheduler.resume()
        self.assertFalse(self.scheduler.is_paused)
        job = self.scheduler.get_next_job()
        self.assertEqual(job["job_id"], "job_1")

    def test_working_hours(self):
        # 1. Test standard daylight window (9:00 - 18:00)
        dt_inside = datetime.datetime(2026, 6, 28, 12, 0, 0)  # 12:00
        dt_outside = datetime.datetime(2026, 6, 28, 20, 0, 0) # 20:00
        
        self.assertTrue(self.scheduler.is_within_working_hours(dt_inside))
        self.assertFalse(self.scheduler.is_within_working_hours(dt_outside))

        # 2. Test overnight shift window (22:00 - 06:00)
        overnight_scheduler = JobScheduler(start_hour=22, end_hour=6)
        dt_night = datetime.datetime(2026, 6, 28, 23, 30, 0) # 23:30 (inside)
        dt_morning = datetime.datetime(2026, 6, 28, 5, 0, 0)  # 05:00 (inside)
        dt_day = datetime.datetime(2026, 6, 28, 14, 0, 0)     # 14:00 (outside)

        self.assertTrue(overnight_scheduler.is_within_working_hours(dt_night))
        self.assertTrue(overnight_scheduler.is_within_working_hours(dt_morning))
        self.assertFalse(overnight_scheduler.is_within_working_hours(dt_day))

    def test_retry_limits(self):
        job_id = "failed_job_99"
        
        # Limit is 2 retries
        self.assertTrue(self.scheduler.should_retry(job_id))
        
        # Record 1st failure
        self.scheduler.record_failure(job_id)
        self.assertTrue(self.scheduler.should_retry(job_id))
        
        # Record 2nd failure
        self.scheduler.record_failure(job_id)
        self.assertFalse(self.scheduler.should_retry(job_id))

if __name__ == "__main__":
    unittest.main()
