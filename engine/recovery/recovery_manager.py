import os
import logging

logger = logging.getLogger("platform.recovery")

class RecoveryManager:
    """
    Handles system health checks and recovery operations for SQLite databases,
    detached browser loops, profile alignments, and pipeline task crash states.
    """
    def __init__(self, db_engine=None, browser_manager=None, scheduler=None, profile_manager=None):
        self.db_engine = db_engine
        self.browser_manager = browser_manager
        self.scheduler = scheduler
        self.profile_manager = profile_manager

    def check_database_health(self):
        """Runs SQLite PRAGMA checks to verify database integrity."""
        if not self.db_engine:
            return False
        try:
            rows = self.db_engine.execute_query("PRAGMA integrity_check")
            if rows and rows[0]["integrity_check"] == "ok":
                logger.info("Database health validation: OK")
                return True
            logger.warning("Database corruption detected in integrity check!")
        except Exception as e:
            logger.error(f"Database health check failed with error: {e}")
        return False

    def recover_browser_session(self):
        """Attempts self-healing reconnect checks to Browser CDP ports."""
        if not self.browser_manager:
            return False
        try:
            logger.info("Initiating browser session self-healing reconnect...")
            page = self.browser_manager.ensure_page_active(None) # None forces internal client recovery
            if page:
                logger.info("Browser session successfully recovered.")
                return True
        except Exception as e:
            logger.error(f"Browser recovery attempt failed: {e}")
        return False

    def recover_jobs_queue(self):
        """Reloads non-finalized job records from database back to the scheduling queue."""
        if not self.db_engine or not self.scheduler:
            return 0
        try:
            # Fetch jobs that were discovered but not final (SUCCESS, FAILED, SKIPPED)
            query = """
                SELECT job_id, job_title, company, location, match_score 
                FROM applications 
                WHERE status NOT IN ('SUCCESS', 'FAILED', 'SKIPPED')
            """
            rows = self.db_engine.execute_query(query)
            count = 0
            for r in rows:
                job_task = {
                    "job_id": r["job_id"],
                    "title": r["job_title"],
                    "company": r["company"],
                    "location": r["location"],
                    "match_score": r["match_score"]
                }
                # Re-enqueue
                priority = r["match_score"]
                self.scheduler.add_job(job_task, priority=priority)
                count += 1
            logger.info(f"Re-enqueued {count} uncompleted job records to scheduling queue.")
            return count
        except Exception as e:
            logger.error(f"Queue recovery failure: {e}")
            return 0

    def recover_profile(self, profile_name):
        """Ensures filesystem directories and assets align to the target candidate profile."""
        if not self.profile_manager:
            return False
        try:
            logger.info(f"Re-verifying assets integration for profile: {profile_name}")
            # Verify paths
            success = self.profile_manager.switch_profile(profile_name)
            if success:
                logger.info(f"Profile configurations verified and recovered: {profile_name}")
                return True
        except Exception as e:
            logger.error(f"Profile recovery failed: {e}")
        return False

    def recover_crash_state(self, job_id):
        """
        Inspects historical state transitions of a job application and returns
        the last recoverable state identifier.
        """
        if not self.db_engine:
            return "DISCOVERED"
            
        query = """
            SELECT from_state, to_state 
            FROM state_transitions 
            WHERE job_id = ? 
            ORDER BY id DESC 
            LIMIT 1
        """
        try:
            rows = self.db_engine.execute_query(query, (str(job_id),))
            if rows:
                last_state = rows[0]["to_state"]
                logger.info(f"Resolved last recorded state '{last_state}' for job {job_id}")
                
                # Rollback safety: if crash occurred during critical upload/answer steps, 
                # return matching fallback to repeat action safely.
                if last_state in ["RESUME_GENERATED", "RESUME_UPLOADED"]:
                    return "OPENED" # Repeat upload safely
                elif last_state == "QUESTIONS_ANSWERED":
                    return "QUESTIONS_ANSWERED" # Ready for review
                return last_state
        except Exception as e:
            logger.error(f"Crash state recovery failure for job {job_id}: {e}")
            
        return "DISCOVERED"
