# 02 System Architecture - Job Acquisition Platform v2.0

## 1. System Topology & Logical Architecture
The system follows a modular, process-driven architecture with dedicated components coordinating tasks asynchronously:

```mermaid
graph TB
    subgraph UI Layer
        D[Dashboard - glassmorphic, port 5000]
    end

    subgraph Core Platform Engine
        A[JobAppAgent - agent.py]
        BM[BrowserManager - browser_manager.py]
        RT[TailorResume - tailor_resume.py]
        RP[ResumeParser - resume_parser.py]
        QE[QuestionEngine - question_engine.py]
        DB[Database Wrapper - db.py]
    end

    subgraph Storage
        SDB[(applications.db - SQLite)]
        CSV[(applications.csv)]
    end

    subgraph Target Automation
        B[Edge Session - port 9222 via CDP]
        ATS[ATS Handlers - Workday/Greenhouse/Lever]
    end

    D <-->|REST API / JSON| A
    A <-->|SQL| DB
    DB <--> SDB
    A -->|CSV Writes| CSV
    A -->|Browser Commands| BM
    BM -->|CDP Session| B
    A -->|Parse Resume| RP
    A -->|Tailor Docs| RT
    A -->|Match Screening Questions| QE
    B -->|DOM Interaction| ATS
```

---

## 2. Component Directory & Responsibilities

1. **JobAppAgent (`agent.py`)**: The master orchestration engine. Resolves configurations, queries search engines, checks matching compatibility, coordinates database logging, and schedules applications.
2. **BrowserManager (`browser_manager.py`)**: Manages Chromium browser processes, establishes connections over Chrome DevTools Protocol (CDP), implements browser-process self-healing, page verification, and overlay cleaner styles injection.
3. **TailorResume (`tailor_resume.py`)**: Responsible for writing customized cover letters and tailoring CV summary statements. Interfaces with OpenAI/Gemini or utilizes rule-based local templates.
4. **ResumeParser (`resume_parser.py`)**: Extracts raw text from PDF/DOCX candidate resumes and outputs `resume_data.json` containing experience list, education, and skills. Integrates the overlap experience year calculator.
5. **QuestionEngine (`question_engine.py`)**: A classification engine that evaluates form labels (e.g. "Do you have work authorization?") and maps them to candidate preferences using fuzzy string similarity.
6. **Database Manager (`db.py`)**: Implements SQLite interactions, tracking applied records, queueing pending applications for dashboard approvals, and pulling stats.
7. **ATS Handlers (`ats/` folder)**: Modular plugins loaded dynamically to control browser actions for specific applicant platforms (lever.py, workday.py, etc.).

---

## 3. Data Flow Pipelines

### 3.1 Job Application Process Flow
```mermaid
sequenceDiagram
    participant Agent as agent.py
    participant DB as db.py
    participant BM as browser_manager.py
    participant Page as Playwright Page
    participant QE as question_engine.py

    Agent->>DB: Check if job (URL/Job ID) is already applied
    DB-->>Agent: Not applied
    Agent->>BM: Connect browser & check page status
    BM-->>Agent: Connected Page Instance
    Agent->>Page: Navigate to Job URL
    Agent->>Page: Parse Job Description (JD)
    Agent->>Agent: Run match assessment score
    alt Score >= min_matching_score
        Agent->>Page: Click "Apply / Easy Apply"
        loop Fill Form Pages
            Page->>Agent: Locate Form Inputs & Questions
            Agent->>QE: Classify and match question keys
            QE-->>Agent: Return Answer Values
            Agent->>Page: Fill Fields / Select Options
            Agent->>Page: Upload Resume
            Agent->>Page: Click "Next"
        end
        alt REVIEW_MODE is True
            Agent->>Agent: Pause loop & sound alarm
            Agent->>DB: Set status to 'Pending Review'
            Note over Agent: Wait for user approval via Dashboard
        else REVIEW_MODE is False
            Agent->>Page: Click "Submit Application"
            Agent->>DB: Mark status to 'Applied'
        end
    else Score < min_matching_score
        Agent->>DB: Record job as 'Skipped'
    end
```

---

## 4. Infrastructure Layer
The platform contains a dedicated infrastructure layer under `shared/infrastructure/` and `database/` to isolate foundational system tasks:

1. **Environment Loader (`shared/infrastructure/env_loader.py`)**: Dynamically loads `.env` variables and casts values (e.g. into `bool`, `int`, `float`, `list`) with schema checks.
2. **Settings Manager (`shared/infrastructure/settings_manager.py`)**: Parses and caches `config.json` and `profile.json`. Offers dot-notation helper lookups (`get_config_val()`, `get_profile_val()`) to retrieve nested values.
3. **Logger (`shared/infrastructure/logger.py`)**: Standardizes log layout formats and configures rotating file handlers (`application.log`, `errors.log`) to protect local disk space.
4. **Error Handler (`shared/infrastructure/error_handler.py`)**: Captures runtime exceptions, maps them to domain errors (e.g., `EasyApplyError`), writes stack traces to the log, and triggers sound cues.
5. **Database Engine (`database/db_infra.py`)**: Generic SQLite interaction wrapper enabling transaction rollbacks, parameter bindings, and Write-Ahead Logging (WAL) configuration.
6. **IPC Contracts (`shared/infrastructure/ipc_contracts.py`)**: Class schemas defining parameters and formats for data files (`active_run.json`) shared between asynchronous engines.
7. **Dependency Injection Container (`shared/infrastructure/di_container.py`)**: Dynamically registers and resolves class dependencies and singletons, decoupling modules.

