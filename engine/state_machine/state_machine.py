import datetime
import json
import logging

logger = logging.getLogger("platform.state_machine")

class ApplicationStateMachine:
    """
    Manages the job application pipeline lifecycle states,
    validates transitions, logs historical steps, and aids recovery.
    """
    # Define States
    DISCOVERED = "DISCOVERED"
    OPENED = "OPENED"
    RESUME_GENERATED = "RESUME_GENERATED"
    RESUME_UPLOADED = "RESUME_UPLOADED"
    QUESTIONS_ANSWERED = "QUESTIONS_ANSWERED"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"
    READY_TO_SUBMIT = "READY_TO_SUBMIT"
    SUBMITTED = "SUBMITTED"
    VERIFIED = "VERIFIED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    CANCELLED = "CANCELLED"

    # Define Allowed Transition Paths
    ALLOWED_TRANSITIONS = {
        None: {DISCOVERED, SKIPPED, FAILED},  # Initial entry state
        DISCOVERED: {OPENED, SKIPPED, FAILED, CANCELLED},
        OPENED: {RESUME_GENERATED, FAILED, CANCELLED},
        RESUME_GENERATED: {RESUME_UPLOADED, FAILED, CANCELLED},
        RESUME_UPLOADED: {QUESTIONS_ANSWERED, READY_TO_SUBMIT, FAILED, CANCELLED},
        QUESTIONS_ANSWERED: {REVIEW_REQUIRED, READY_TO_SUBMIT, FAILED, CANCELLED},
        REVIEW_REQUIRED: {READY_TO_SUBMIT, FAILED, CANCELLED},
        READY_TO_SUBMIT: {SUBMITTED, FAILED, CANCELLED},
        SUBMITTED: {VERIFIED, COMPLETED, FAILED},
        VERIFIED: {COMPLETED, FAILED},
        COMPLETED: set(),
        FAILED: set(),
        SKIPPED: set(),
        CANCELLED: set()
    }

    def __init__(self, db_engine=None):
        self.db_engine = db_engine

    def get_state(self, job_id):
        """
        Retrieves the current state of a job application from the database.
        Returns None if not found.
        """
        if not self.db_engine:
            return None
            
        query = "SELECT status FROM applications WHERE job_id = ?"
        rows = self.db_engine.execute_query(query, (str(job_id),))
        if rows:
            # Map status back to corresponding state
            status = rows[0]["status"]
            # Convert status safely (e.g. SUCCESS -> COMPLETED)
            if status == "SUCCESS":
                return self.COMPLETED
            if status == "SKIPPED":
                return self.SKIPPED
            if status == "FAILED":
                return self.FAILED
            if status == "Pending Review":
                return self.REVIEW_REQUIRED
            
            # Check if it matches a standard state name
            upper_status = status.upper().replace(" ", "_")
            if upper_status in self.ALLOWED_TRANSITIONS:
                return upper_status
            return status
            
        return None

    def can_transition(self, from_state, to_state):
        """Checks if transition pathway is valid."""
        allowed = self.ALLOWED_TRANSITIONS.get(from_state, set())
        return to_state in allowed

    def transition(self, job_id, to_state, metadata=None):
        """
        Validates transition, inserts state_transitions log entry,
        and updates current applications table status.
        """
        from_state = self.get_state(job_id)
        
        # Validate pathway
        if not self.can_transition(from_state, to_state):
            msg = f"Invalid state transition attempted: '{from_state}' -> '{to_state}' for job_id '{job_id}'"
            logger.warning(msg)
            # Allow anyway to prevent runtime halts, but log warning
            
        # Update database if engine is available
        if self.db_engine:
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            meta_str = json.dumps(metadata) if metadata else "{}"
            
            # 1. Log transition step
            query_log = """
                INSERT INTO state_transitions (job_id, from_state, to_state, timestamp, metadata)
                VALUES (?, ?, ?, ?, ?)
            """
            self.db_engine.execute_query(query_log, (
                str(job_id),
                str(from_state) if from_state else "None",
                str(to_state),
                timestamp,
                meta_str
            ))
            
            # 2. Update applications status
            # Map state to database status nomenclature
            status_map = {
                self.COMPLETED: "SUCCESS",
                self.SKIPPED: "SKIPPED",
                self.FAILED: "FAILED",
                self.REVIEW_REQUIRED: "Pending Review"
            }
            db_status = status_map.get(to_state, to_state)
            
            # Check if application row exists first
            query_exists = "SELECT 1 FROM applications WHERE job_id = ?"
            if self.db_engine.execute_query(query_exists, (str(job_id),)):
                query_update = "UPDATE applications SET status = ? WHERE job_id = ?"
                self.db_engine.execute_query(query_update, (db_status, str(job_id)))
            else:
                # Add application record if entry state is DISCOVERED
                query_insert = """
                    INSERT INTO applications (date, job_id, job_title, company, location, status, submitted_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """
                date_str = datetime.date.today().isoformat()
                self.db_engine.execute_query(query_insert, (
                    date_str,
                    str(job_id),
                    metadata.get("job_title", "Unknown Job") if metadata else "Unknown Job",
                    metadata.get("company", "Unknown Company") if metadata else "Unknown Company",
                    metadata.get("location", "Remote") if metadata else "Remote",
                    db_status,
                    timestamp
                ))
                
        logger.info(f"Transitioned job_id {job_id}: {from_state} -> {to_state}")
        return True
