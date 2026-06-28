# 05 State Machine - Job Acquisition Platform v2.0

## 1. Pipeline States List
The job application flow is managed by the `ApplicationStateMachine` class inside `shared/state_machine.py`. It uses the following concrete states:

* **`DISCOVERED`**: Job lead has been scraped and added to the database.
* **`OPENED`**: Job description page is loaded successfully in Edge.
* **`RESUME_GENERATED`**: Profile resume/cover letter has been tailored for the job.
* **`RESUME_UPLOADED`**: PDF document uploaded successfully to the ATS interface.
* **`QUESTIONS_ANSWERED`**: Screening form fields filled and resolved.
* **`REVIEW_REQUIRED`**: Paused for manual review on the Glassmorphic Dashboard.
* **`READY_TO_SUBMIT`**: Form validations pass and final submit button is located.
* **`SUBMITTED`**: Submission action clicked.
* **`VERIFIED`**: Success receipt/email confirmation detected.
* **`COMPLETED`**: Overall execution successful and logged to DB (status `SUCCESS`).
* **`FAILED`**: Exception or timeout intercepted (status `FAILED`).
* **`SKIPPED`**: Candidate did not qualify or role was duplicate (status `SKIPPED`).
* **`CANCELLED`**: Application manually aborted by the candidate.

---

## 2. Allowed Transition Matrix
To prevent unexpected skips or illegal process transitions, every change is validated against the following allowed paths:

```text
From State             -->  Allowed To States
--------------------------------------------------------------------------
None (Entry)           -->  [DISCOVERED, SKIPPED, FAILED]
DISCOVERED             -->  [OPENED, SKIPPED, FAILED, CANCELLED]
OPENED                 -->  [RESUME_GENERATED, FAILED, CANCELLED]
RESUME_GENERATED       -->  [RESUME_UPLOADED, FAILED, CANCELLED]
RESUME_UPLOADED        -->  [QUESTIONS_ANSWERED, READY_TO_SUBMIT, FAILED, CANCELLED]
QUESTIONS_ANSWERED     -->  [REVIEW_REQUIRED, READY_TO_SUBMIT, FAILED, CANCELLED]
REVIEW_REQUIRED        -->  [READY_TO_SUBMIT, FAILED, CANCELLED]
READY_TO_SUBMIT        -->  [SUBMITTED, FAILED, CANCELLED]
SUBMITTED              -->  [VERIFIED, COMPLETED, FAILED]
VERIFIED               -->  [COMPLETED, FAILED]
```

---

## 3. SQLite Persistence & Recovery
Every transition is logged to SQLite in the `state_transitions` table:

```sql
CREATE TABLE IF NOT EXISTS state_transitions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT,
    from_state TEXT,
    to_state TEXT,
    timestamp TEXT,
    metadata TEXT
);
```

### Recovery Mechanism
If the application pipeline is interrupted (e.g., due to computer restart, network loss, browser freeze, or dashboard server crash), the agent checks `state_machine.get_state(job_id)` on startup:
1. If the job ID has a logged state like `RESUME_UPLOADED`, the parser skips loading and rebuilding files, proceeding directly to form completion.
2. This minimizes redundant OpenAI/Gemini API calls and prevents duplicate document generations.
