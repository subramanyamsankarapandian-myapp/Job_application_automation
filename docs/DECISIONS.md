# JobPilot Architectural & Engineering Decisions

**Last Updated:** August 13, 2026  

---

## Decision Log

### Decision 001: Preservation of Single Source of Truth for Database Schemas
- **Date:** August 13, 2026
- **Context:** Master specification requires robust persistence for Outstanding Stack, Credentials Manager, Discovery History, Follow-ups, Recruiter CRM, Offer Management, and Search Configuration.
- **Decision:** All new persistent entities will be created as explicit SQLite tables in `database/db.py` under `init_db()`. No competing in-memory JSON files or duplicate DB files will be introduced.
- **Rationale:** Preserves existing SQLite schema migration strategy (`db.py`) and maintains authoritative persistence across application restarts.

### Decision 002: Test Infrastructure Repair Strategy
- **Date:** August 13, 2026
- **Context:** 3 automated unit test modules (`test_browser_manager.py`, `test_scheduler.py`, `test_resume_intelligence.py`) were failing due to mock interface mismatch, package export path missing, and mock gap string mismatch.
- **Decision:** Fix mock classes and package exports without altering core business contracts or weakening test assertions.
- **Rationale:** Strict compliance with prompt rule: "Do not weaken tests merely to make them pass. Diagnose root cause and make smallest safe change."
