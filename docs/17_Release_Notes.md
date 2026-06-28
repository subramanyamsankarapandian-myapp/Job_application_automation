# 17 Release Notes - Job Acquisition Platform v3.0

Official release notes documenting versioning metrics, architectural completions, security improvements, and execution guides.

## 1. Stable Release Details
* **Release Version**: `3.0.0-stable`
* **Release Target**: Production
* **Release Date**: June 28, 2026

---

## 2. Key Completed Features & Refactoring

### 2.1 Enterprise Directory Restructuring
* Relocated all codebase entries into dedicated domain folders: `engine/` (controllers, browser loops), `shared/` (common classes, parse engines, infra helpers), `database/` (SQLite WAL transaction helpers), `desktop/` (UI servers), and `tests/` (unit validation specs).
* Implemented backward-compatible entrypoints at the root directory (`agent.py`, `dashboard.py`, `validation_suite.py`) to prevent breaking legacy systems.

### 2.2 Decoupled Infrastructure Layer
* Built custom environment loading (`env_loader.py`), settings management (`settings_manager.py`), rotating standard and error log configurations (`logger.py`), and dynamic DI service registries (`di_container.py`).

### 2.3 Standalone Browser Automation (`BrowserManager`)
* Isolated Playwright CDP connections, Edge profile configurations, session health validations, and self-healing reconnect mechanisms inside a robust wrapper.

### 2.4 Resume & Cover Letter Intelligence
* Integrated multi-provider LLM adapters (OpenAI, Claude, Gemini, Ollama).
* Implemented custom styling templates (formal, technical, creative), SQLite history logs caching, and automated age-based cleanup loops.

### 2.5 Job Discovery Scraper Plugins
* Standardized raw listings into normalized job schemas.
* Built scrapper plugins for LinkedIn, Workday, Lever, Greenhouse, and Company Career Pages.

### 2.6 Electron + React Glassmorphism Dashboard
* Scaffolded Vite React UI leveraging Tailwind CSS, Recharts graphics, Framer Motion page entries, and Electron main wrappers.
* Features 13 distinct management pages including live log streams, candidate profiles switcher, and scheduler queue priority controllers.

---

## 3. Security and Recovery Updates
* Added XOR-based Base64 encryption masks for API credentials.
* Implemented profile PIN verification checks.
* Enabled detailed database health integrity tests and crash rollback capabilities.

---

## 4. How to Run the Production Workspace
1. **Back-end Orchestrator**:
   `.\venv\Scripts\python.exe agent.py`
2. **Dashboard UI**:
   `cd desktop-react`
   `npm run dev` or run Electron desktop startup wrapper `npm start`
