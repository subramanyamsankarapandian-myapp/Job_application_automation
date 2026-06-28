# 15 Coding Standards - Job Acquisition Platform v2.0

## 1. Style & Formatting Conventions

### 1.1 Python Code Style
* **PEP 8 Compliance**: Follow the standard PEP 8 style guide. 
* **Indentation**: Standardize on 4 spaces per indentation level.
* **Typing**: Use static type annotations for core public functions where possible (e.g. `async def fill_inputs(page: Page, profile: dict) -> None`).
* **Console Encoding**: Ensure console inputs and outputs support Unicode characters on Windows systems:
  ```python
  sys.stdout.reconfigure(encoding='utf-8')
  sys.stderr.reconfigure(encoding='utf-8')
  ```

### 1.2 Naming Conventions
* **Classes**: CamelCase (e.g., `JobAppAgent`, `StressTestSimulator`).
* **Variables & Functions**: snake_case (e.g., `is_duplicate()`, `get_connection()`).
* **Constants**: UPPER_CASE_SNAKE (e.g., `DB_PATH`, `COLOR_PRIMARY`).

---

## 2. Resource Management & Cleanup Rules
Because the platform interacts with browser page processes and Microsoft Word COM handles, memory leaks can easily crash the execution environment. Developers must enforce strict resource release guidelines:
* **Garbage Collection**: Reclaim browser memory by ensuring that finished pages are closed properly using try-finally structures.
* **Word COM Process Isolation**: Microsoft Word dispatching can freeze background processes. Wrap all document conversion routines in error catch blocks to ensure that processes exit cleanly even on exception states:
  ```python
  word = None
  try:
      word = win32com.client.Dispatch("Word.Application")
      # Execute conversion...
  finally:
      if word:
          word.Quit()
  ```

---

## 3. Exception Handling Design
Do not implement generic `except: pass` catches. All exceptions must map to specific types or log descriptive reasons:
* **Custom Exceptions**: Use definitions from `errors.py` (e.g., `LinkedInError`, `EasyApplyError`, `ExternalApplyError`, `ResumeError`, `UploadError`).
* **Failsafe Operations**: When an automation page fails, catch the error, write screenshots/HTML dumps of the failing DOM to `html_snapshots/` and `screenshots/`, and log the result as `FAILED` before exiting to the next job in the queue.

---

## 4. Logging Policies
The platform maintains two logs folders inside the `logs/` directory:
1. **Application Log (`logs/application.log`)**: Standard logs (INFO level) describing current pipeline progression (e.g., "Connected to Edge", "Scraping page 2", "Job match evaluated: 82%").
2. **Error Log (`logs/errors.log`)**: Detailed traces of failures (ERROR level), capturing timestamps, job descriptions, company details, URLs, and traceback errors to facilitate troubleshooting:
    ```text
    2026-06-28 15:57:37 - ERROR - Type: EasyApplyError - Msg: Locator click intercepted - Job: Data Engineer at TCS - URL: https://linkedin.com/...
    ```

---

## 5. Infrastructure Layer Standards
When extending or interacting with the infrastructure layer, developers must adhere to the following rules:

* **Environment Context**: Avoid direct access to `os.environ`. Always route environment requests through `shared.infrastructure.env_loader.get_env()` to enforce type casting (e.g. booleans, lists) and capture defaults.
* **Observability (Logging)**: Do not create local standard logging configurations. Always use `shared.infrastructure.logger.get_logger(__name__)` to fetch configured loggers and ensure output is routed to both console and standard logs.
* **Database Commands**: Do not initialize direct `sqlite3.connect` calls in components. Use `database.db_infra.DatabaseEngine` execution methods (`execute_query`, `execute_transaction`) to handle parameters, commits/rollbacks, and WAL parameters automatically.
* **Dependency Registry**: Ensure that shared utilities and engines register and resolve singleton objects through the `DIContainer`, maintaining decoupling of components.

