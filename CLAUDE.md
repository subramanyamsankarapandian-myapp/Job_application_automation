# CLAUDE.md — Developer Guidelines & Commands

This document contains standard development commands, test scripts, and coding style guidelines for the Job Acquisition Platform.

## 1. Quick Start & Execution Commands

### Environment Setup
The project uses a virtual environment under `venv`. To set up or activate, run:
```powershell
# Setup virtual environment
.\setup_env.ps1

# Activate virtual environment
.\venv\Scripts\Activate.ps1
```

### Running the System
* **Run Platform Agent (Automated Job Apply Engine):**
  ```powershell
  python agent.py
  ```
* **Run Glassmorphic Control Portal (Dashboard on port 5000):**
  ```powershell
  python dashboard.py
  ```
* **Run System Diagnostics (Health Check):**
  ```powershell
  python health_check.py
  ```
* **Clean & Archive Logs/Output Files:**
  ```powershell
  python reset_workspace.py
  ```

### Testing & Validation
* **Run Validation / Integration Test Suite:**
  ```powershell
  python validation_suite.py
  ```
* **Run System Stress Tests:**
  ```powershell
  python stress_test_simulator.py
  ```

---

## 2. Coding Guidelines & Standards

### Python Style & Architecture
* **Code Formatting**: Adhere to PEP 8 standards. Use 4 spaces for indentation.
* **Type Annotations**: Provide type annotations for function signatures where feasible (e.g., `async def connect_browser(agent: JobAppAgent) -> Page`).
* **Asynchronous Design**: Use `asyncio` for Playwright browser interactions, dashboard HTTP serving, and long delays.
* **Error Handling**: Use the custom exceptions defined in `errors.py` (e.g., `LinkedInError`, `EasyApplyError`). Avoid catching bare exceptions; log errors with traceback using `logger.exception()`.
* **Logging**: Standard logging should output to `logs/application.log` and console. Structural failures (exceptions, bad responses) must be logged to `logs/errors.log`.

### Directory & Output Structure
* **Configuration Inputs**: `input/profile.json` (candidate criteria) and `config.json` (system params).
* **Output Paths**: All customized cover letters/resumes go to `output/generated_resumes/`. Application logs and historical stats are saved to `applications.csv` and `applications.db`.
* **ATS Sub-Handlers**: Add any new platform auto-filling modules into the `ats/` folder as a separate module (e.g., `ats/my_new_ats.py`) and import them dynamically in `agent.py`.
