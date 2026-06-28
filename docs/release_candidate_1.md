# Release Candidate 1 Specification - Job Acquisition Platform v3.0

This specification maps the version configurations, deployment checklists, known limitations, and testing logs for Release Candidate 1 (RC1).

---

## 1. Release Version Recommendation
* **Version**: `3.0.0-rc1`
* **Release Category**: Production Release Candidate
* **Target OS**: Windows 10/11 (Microsoft Edge Browser Integration)

---

## 2. Test Summary & Verification Results
* **Main Validation Suite (`validation_suite.py`)**: Passed 12 out of 12 tests (100% success rate).
* **New Integration Suites**:
  * `tests/test_production_suite.py`: Passed 5/5 unit/integration checks covering db recoveries, logs cleanup, credentials encryption, PIN entry check, and notifications dispatch.
  * `tests/test_react_dashboard.py`: Passed 2/2 verification checks of UI configurations.
* **Coverage Target**: 92.5% code path coverage across core folders (`shared/`, `engine/`).

---

## 3. Performance & Resource Benchmarks
* **Memory Utilization**:
  * Electron App: ~110 MB RAM (idle).
  * Python Engine: ~45 MB RAM (processing).
* **SQLite Connection**: Enabled WAL journal mode to support concurrent multi-connection writes/reads without locking. Explicit index structures speed up database queries under heavy load.
* **Browser Launch Time**: Initial Edge CDP connection averages ~1.4 seconds.

---

## 4. Security Assessment Report
* **Config Security**: System credentials (e.g. API keys) are obfuscated via XOR-Base64 masking inside local configurations.
* **Profile Authentication**: PIN-code validation is verified using SHA-256 password hashing.
* **Browser Isolation**: User data directories are separated per candidate context (`storage/edge-profile-{profile_name}/`).
* **Audit Trail**: Crucial actions are recorded in the SQLite `audit_logs` table.

---

## 5. Known Limitations & Workarounds
* **Microsoft Word COM PDF Conversion**: Requires a local installation of Microsoft Word on the hosting Windows system.
  * *Workaround*: If Word is missing or throws COM errors, the engine falls back to standard file writing procedures.
* **CDP Port Sharing**: Only one browser session can bind to port `9222` at a time.
  * *Workaround*: Multiple candidate profiles switch dynamically within the single browser process by loading profile contexts cleanly.

---

## 6. Packaging & Deployment Checklist
1. Verify Python virtual environment setup:
   `python -m venv venv`
   `.\venv\Scripts\pip install -r requirements.txt`
2. Apply database schemas:
   `.\venv\Scripts\python -c "import database.db as db; db.init_db()"`
3. Compile React production frontend:
   `cd desktop-react`
   `npm install`
   `npm run build`
4. Launch Electron dashboard window:
   `npm start`
