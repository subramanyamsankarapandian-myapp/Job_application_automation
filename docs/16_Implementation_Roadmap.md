# 16 Implementation Roadmap - Job Acquisition Platform v2.0

## 1. Project Milestone Phases
The platform roadmap guides the transformation from a single-machine developer script into an enterprise-ready, cross-platform autonomous application.

```mermaid
gantt
    title Job Acquisition Platform Development Timeline
    dateFormat  YYYY-MM-DD
    section Phase 1: Short-Term
    Interactive Q&A Database       :a1, 2026-07-01, 30d
    Layout-Aware PDF Parser       :after a1, 30d
    section Phase 2: Medium-Term
    Headless Docker Session       :b1, 2026-09-01, 45d
    Cross-Platform PDF Render     :after b1, 30d
    section Phase 3: Long-Term
    Dashboard Network Auth        :c1, 2026-11-01, 30d
    Multi-Agent Engine            :after c1, 60d
```

---

## 2. Milestone Details

### 2.1 Phase 1: Short-Term Enhancements
1. **Interactive Answer Database**:
   * *Problem*: Unrecognized complex custom questions force command line prompt pauses, interrupting full automation.
   * *Solution*: Build a local SQLite key-value store of candidate answers. When a custom question is answered by the user, cache the question-answer pair. Future matches will query this database first before pausing.
2. **Layout-Aware PDF Resume Parser**:
   * *Problem*: Basic text extractors fail on modern multi-column resumes, merging different section texts together.
   * *Solution*: Integrate PDF layout tools (e.g. `pdfplumber` or OCR layouts) to reconstruct bounding box texts, preserving column boundaries during extraction.

### 2.2 Phase 2: Medium-Term Portability
1. **Headless Session Management**:
   * *Problem*: Current architecture requires an active headed Edge window logged into LinkedIn.
   * *Solution*: Implement automated cookies export/import flow. Save cookies securely on local workspaces to support running inside a Dockerized headless container.
2. **Cross-Platform PDF Rendering Fallback**:
   * *Problem*: Converting customized resume DOCX files to PDF relies on Microsoft Word COM interfaces, which only works on Windows environments with MS Office installed.
   * *Solution*: Build a layout template parser using Python-based PDF render engines (e.g., `WeasyPrint` or `ReportLab`), allowing PDF generation on Linux, macOS, and headless environments.

### 2.3 Phase 3: Long-Term Production-Ready Features
1. **Dashboard Network Authentication**:
   * *Problem*: The dashboard running on port `5000` has no authentication and could be accessible by any device on the same local area network.
   * *Solution*: Integrate token validation (JWT parameters or cookie handshakes) to secure API calls.
2. **Multi-Agent Engine Orchestration**:
   * *Problem*: Sequential processing of job applications slows down job board sweeps.
   * *Solution*: Upgrade the core orchestrator into a multi-agent model: a supervisor agent schedules search crawls, while separate worker agents evaluate postings, tailor cover letters, and fill out forms concurrently.
