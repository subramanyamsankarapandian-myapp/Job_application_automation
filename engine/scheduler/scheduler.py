import datetime
import time
import logging

logger = logging.getLogger("platform.scheduler")

class JobScheduler:
    """
    Manages task queues, priority scheduling, daily limit checkpoints,
    working hour windows, task pause/resume states, and automatic retry attempts.
    """
    def __init__(self, start_hour=9, end_hour=18, max_daily_limit=25, retry_limit=3):
        self.start_hour = start_hour
        self.end_hour = end_hour
        self.max_daily_limit = max_daily_limit
        self.retry_limit = retry_limit
        
        self.queue = []
        self.is_paused = False
        self.failure_counts = {}
        self._job_counter = 0

    def add_job(self, job_data, priority=2):
        """
        Adds a job to the queue.
        priority: 1 (High), 2 (Medium), 3 (Low)
        """
        self._job_counter += 1
        job_entry = {
            "id": job_data.get("job_id") or f"job_{self._job_counter}",
            "data": job_data,
            "priority": int(priority),
            "queued_at": time.time(),
            "counter": self._job_counter
        }
        self.queue.append(job_entry)
        # Sort queue: higher priority first (1 is higher than 2, etc.), then by arrival order
        self.queue.sort(key=lambda x: (x["priority"], x["counter"]))
        logger.info(f"Queued job {job_entry['id']} with priority {priority}")
        return job_entry["id"]

    def get_next_job(self):
        """
        Returns the next eligible job task from the queue.
        Returns None if queue is empty or paused.
        """
        if self.is_paused:
            logger.info("Scheduler is paused. Awaiting resume signal.")
            return None
        if not self.queue:
            return None
            
        entry = self.queue.pop(0)
        return entry["data"]

    def is_within_working_hours(self, current_time=None):
        """
        Verifies if the current hour is within the allowed working window.
        """
        if current_time is None:
            current_time = datetime.datetime.now()
            
        hour = current_time.hour
        # Handle wraparounds (e.g. overnight shifts 22:00 to 06:00)
        if self.start_hour <= self.end_hour:
            return self.start_hour <= hour < self.end_hour
        else:
            return hour >= self.start_hour or hour < self.end_hour

    def pause(self):
        """Pauses the scheduler dispatcher."""
        self.is_paused = True
        logger.info("Scheduler execution paused.")

    def resume(self):
        """Resumes the scheduler dispatcher."""
        self.is_paused = False
        logger.info("Scheduler execution resumed.")

    def record_failure(self, job_id):
        """Increments and returns failure count for a job."""
        count = self.failure_counts.get(job_id, 0) + 1
        self.failure_counts[job_id] = count
        return count

    def should_retry(self, job_id):
        """Checks if a job can be retried under limit constraints."""
        count = self.failure_counts.get(job_id, 0)
        return count < self.retry_limit

    def get_queue_length(self):
        """Returns active count of queued jobs."""
        return len(self.queue)

    def clear(self):
        """Clears all jobs in the queue."""
        self.queue.clear()
        self.failure_counts.clear()
