# Repository Refactoring Migration Notes — v2.0-Restructured

This document outlines the structural reorganization of the Job Acquisition Platform repository, mapping old file paths to new directories, explaining import resolutions, and providing an updated run guide.

---

## 1. Directory Structure Mapping

To improve system modularity, all files have been migrated from the root directory into logical subdirectories matching the enterprise architecture:

```text
├── database/
│   └── db.py                    <- Database connection, SQLite schema setup & queries
├── desktop/
│   └── dashboard.py             <- Glassmorphic local control web server portal
├── engine/
│   ├── agent.py                 <- Core automation orchestrator run loops
│   ├── browser_manager.py       <- Playwright CDP connection & self-healing Edge process
│   ├── question_engine.py       <- Fuzzy text matching classification for form screening
│   └── ats/                     <- Modular ATS sub-handlers (Greenhouse, Workday, Lever, etc.)
├── scripts/
│   ├── cleanup.py               <- Log/report rotation and DB vacuum optimization
│   ├── launch_edge.py           <- Detached browser remote debugging command helper
│   └── setup_env.ps1            <- Virtual environment initialization
├── shared/
│   ├── errors.py                <- Custom exceptions definitions
│   ├── resume_parser.py         <- Resume parsing & overlap experience calculations
│   └── tailor_resume.py         <- Document Customizer (Gemini/OpenAI & local templates)
├── storage/
│   ├── applications.csv         <- Historical submissions CSV log
│   ├── applications.db          <- Active applications memory SQLite database
│   ├── config.json              <- Core system configurations, timeouts & selectors
│   ├── edge-profile/            <- Microsoft Edge browser configuration profile
│   ├── html_snapshots/          <- HTML source dumps captured on application errors
│   ├── input/                   <- Candidate credentials (resume.pdf, profile.json)
│   ├── logs/                    <- Text logging files (application.log, errors.log)
│   ├── output/                  <- Generated custom files (resumes, cover letters)
│   └── screenshots/             <- Playwright view screenshot logs on error
└── tests/
    ├── real_world_tester_v2.py  <- Direct sandbox tests
    ├── stress_test_simulator.py <- Database WAL lock and load simulator
    └── validation_suite.py      <- Platform unit and integration test runner
```

---

## 2. Backward Compatibility Thin Wrappers

To prevent breaking existing execution patterns, build pipelines, or test scripts, thin wrappers are maintained at the root level. Running these files will automatically resolve the path context and invoke the refactored modules:

* `python agent.py` -> Runs `engine/agent.py`
* `python dashboard.py` -> Runs `desktop/dashboard.py`
* `python validation_suite.py` -> Runs `tests/validation_suite.py`
* `python stress_test_simulator.py` -> Runs `tests/stress_test_simulator.py`
* `python cleanup.py` -> Runs `scripts/cleanup.py`

---

## 3. Path & Import Resolution Details
All executable entry points incorporate a path injection block at the top before executing imports:
```python
import sys
import os
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root_dir)
for folder in ['engine', 'shared', 'database', 'desktop', 'tests', 'scripts']:
    sys.path.insert(0, os.path.join(root_dir, folder))
```
This adds the project root and all component directories to the Python search path. This maintains full support for standard flat imports (e.g. `import db` or `import tailor_resume`) across all subdirectories, ensuring zero modifications to the application logic.

Additionally, all internal storage references (e.g., to the database, logs, configs, and inputs) have been adjusted from their root locations to target the new `storage/` directory paths.
