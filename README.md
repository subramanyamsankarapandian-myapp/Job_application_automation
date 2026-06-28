# Job Acquisition Platform v2.0

An autonomous, configuration-driven AI Job Application Platform designed to automatically search, filter, evaluate, and apply to jobs on LinkedIn and other Applicant Tracking Systems (ATS). The platform integrates Playwright automation, a fuzzy-matching screening question engine, LLM resume tailoring, a local database for application memory, and a glassmorphic dashboard for review and status monitoring.

---

## 🚀 Key Features

* **Browser Automation & CDP Session Reuse**: Connects to an existing Edge session via Chrome DevTools Protocol (CDP) on port `9222`. Avoids storing credentials or cookies locally and bypasses most authentication challenges.
* **Modular ATS Framework**: Auto-detects applicant tracking systems (such as Greenhouse, Lever, Workday, Taleo, Ashby, Oracle, iCIMS, SuccessFactors, SmartRecruiters, Jobvite) and utilizes custom script autofillers to complete applications.
* **V2 Job Matching Engine**: Scores job descriptions against the candidate's profile based on skills, experience, location, and role keywords, filtering out low-scoring positions.
* **Fuzzy Question Answering**: A text classification engine (`question_engine.py`) that answers screening questions (salary, notice period, work authorization, etc.) using fuzzy matching against `input/profile.json`.
* **Dynamic Resume & Cover Letter Customization**: Extracts resume text, parses details, calculates overlapping experiences, and writes tailored PDFs/Word files.
* **SQLite Memory & Reporting**: Tracks submissions and analytics in `applications.db` to prevent double applications and power the dashboard.
* **Glassmorphic Control Portal**: A premium local dashboard (port `5000`) built with glassmorphism aesthetics where candidates can review pending applications, override agent suggestions, and monitor metrics.

---

## 📁 Repository Structure

```text
├── ats/                     # Modular browser automation handlers for different ATSs
│   ├── ashby.py
│   ├── greenhouse.py
│   ├── lever.py
│   ├── workday.py
│   └── ... (others)
├── docs/                    # Enterprise architecture documentation suite
│   ├── 00_Project_Vision.md
│   ├── 01_Product_Requirements.md
│   ├── 02_System_Architecture.md
│   ├── ... (all sub-documents)
├── input/                   # Candidate criteria, profile and initial documents
│   ├── profile.json         # Candidate preference filters and custom QA values
│   ├── resume.pdf           # Original resume to be parsed
│   └── resume_data.json     # Parsed structure of the resume
├── logs/                    # Text log outputs (application.log, errors.log)
├── output/                  # Platform outputs
│   ├── generated_resumes/   # Custom cover letters and resumes (DOCX/PDF)
│   └── reports/             # CSV and HTML report outputs
├── agent.py                 # Core agent engine executing the search and application loop
├── browser_manager.py       # Playwright connection and browser process management
├── CLAUDE.md                # Developer commands and coding standards
├── config.json              # System configuration (timeouts, browser ports, etc.)
├── dashboard.py             # Local web server serving the glassmorphic control portal
├── db.py                    # Database connection wrapper and query interface
├── errors.py                # Platform custom exception definitions
├── health_check.py          # Environment, system, and database diagnostics
├── question_engine.py       # Screening question classification and answering
├── requirements.txt         # Package dependencies
├── reset_workspace.py       # Clean and archive logs/outputs script
├── setup_env.ps1            # Windows environment setup script
├── stress_test_simulator.py # Simulated run scripts for stress-testing components
└── validation_suite.py      # Automated unit and integration testing suite
```

---

## 📖 Architectural Documentation Index

The enterprise architecture details are structured across the following sub-documents located in the [docs/](file:///f:/jobs%20automation/docs/) directory:

1. **[00 Project Vision](file:///f:/jobs%20automation/docs/00_Project_Vision.md)**: Core mission, automated job acquisition paradigm, and target impact.
2. **[01 Product Requirements](file:///f:/jobs%20automation/docs/01_Product_Requirements.md)**: Functional and non-functional requirements including CAPTCHA and review loops.
3. **[02 System Architecture](file:///f:/jobs%20automation/docs/02_System_Architecture.md)**: System topology, component interactions, and data flow pipelines.
4. **[03 UI Architecture](file:///f:/jobs%20automation/docs/03_UI_Architecture.md)**: Glassmorphic dashboard server structure, client API, and review modes.
5. **[04 Database Design](file:///f:/jobs%20automation/docs/04_Database_Design.md)**: SQLite schema tables, indexes, query logic, and historical metrics tracking.
6. **[05 State Machine](file:///f:/jobs%20automation/docs/05_State_Machine.md)**: Detailed browser state transitions and execution flow models.
7. **[06 Engine Architecture](file:///f:/jobs%20automation/docs/06_Engine_Architecture.md)**: Core loop design, pagination boundaries, and automation controls.
8. **[07 Profile Manager](file:///f:/jobs%20automation/docs/07_Profile_Manager.md)**: Input management, candidate profile schema, and cover letter parameters.
9. **[08 Browser Manager](file:///f:/jobs%20automation/docs/08_Browser_Manager.md)**: CDP session attachment, self-healing browser mechanisms, and safety overrides.
10. **[09 AI Architecture](file:///f:/jobs%20automation/docs/09_AI_Architecture.md)**: Dual LLM engine integration (Gemini/OpenAI), prompt design, and heuristic fallback modes.
11. **[10 ATS Framework](file:///f:/jobs%20automation/docs/10_ATS_Framework.md)**: Platform detection heuristics, sub-handlers interface, and the generic form filler.
12. **[11 UI Design System](file:///f:/jobs%20automation/docs/11_UI_Design_System.md)**: Style guides, HSL palettes, glassmorphism styles, and typography tokens.
13. **[12 Testing](file:///f:/jobs%20automation/docs/12_Testing.md)**: Unit and integration testing, stress testing simulation, and mock data suites.
14. **[13 Security](file:///f:/jobs%20automation/docs/13_Security.md)**: Secrets isolation, cookie security, CDP security boundaries, and local network guidelines.
15. **[14 Plugin Architecture](file:///f:/jobs%20automation/docs/14_Plugin_Architecture.md)**: Extension mechanisms for custom ATS support and document templates.
16. **[15 Coding Standards](file:///f:/jobs%20automation/docs/15_Coding_Standards.md)**: Developer rules, style sheets, logging policies, and exception handling guidelines.
17. **[16 Implementation Roadmap](file:///f:/jobs%20automation/docs/16_Implementation_Roadmap.md)**: Execution milestones and upcoming platform features.

---

## 🛠️ Getting Started

To get started with running the platform or running tests, refer to [CLAUDE.md](file:///f:/jobs%20automation/CLAUDE.md) for full commands and guidelines.
