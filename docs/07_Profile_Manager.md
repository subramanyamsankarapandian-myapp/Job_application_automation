# 07 Profile Manager - Job Acquisition Platform v2.0

## 1. Profile Management Architecture
The platform is designed to be fully configuration-driven, meaning career modifications do not require changing python application code. Instead, candidate metadata, preferences, and documents are stored in structured inputs within the `input/` folder.

```mermaid
graph TD
    PDF[input/resume.pdf] -->|resume_parser.py| JSON[input/resume_data.json]
    PROF[input/profile.json] -->|Fuzzy Answering| QE[question_engine.py]
    JSON -->|Skills/Experience Matching| AM[agent.py Scoring]
```

---

## 2. Profile Schemas

### 2.1 `input/profile.json`
This file defines candidate search criteria, thresholds, security defaults, and pre-formulated answers to typical screening questions:

```json
{
  "personal_info": {
    "name": "Candidate Name",
    "email": "candidate@email.com",
    "phone": "1234567890",
    "location": "City, State",
    "linkedin": "https://www.linkedin.com/in/username",
    "github": "https://github.com/username",
    "portfolio": "https://portfolio.github.io"
  },
  "preferred_roles": ["Data Engineer"],
  "preferred_locations": ["Chennai", "Remote"],
  "minimum_match_score": 70,
  "review_mode": false,
  "company_blacklist": [],
  "company_priority_list": [],
  "work_authorization": "Yes",
  "visa_sponsorship_required": "No",
  "willing_to_relocate": true,
  "remote_work": true,
  "notice_period": "30 Days",
  "current_ctc": "600000",
  "expected_ctc": "1000000",
  "current_location": "Chennai, TN",
  "driving_license": "Yes",
  "availability": "30 Days",
  "travel_percentage": "10%",
  "security_clearance": "No",
  "languages": ["English", "Tamil"],
  "preferred_work_model": "Remote",
  "gpa": "8.5",
  "reason_for_leaving": "...",
  "career_gap": "...",
  "default_ats_password": "AutoPass123!@#",
  "custom_answers": {
    "notice": "30 days",
    "current ctc": "600000",
    "expected ctc": "1000000",
    "gpa": "8.5",
    "driving": "yes",
    "license": "yes"
  }
}
```

### 2.2 `input/resume_data.json`
This file represents the structural parsing output of the CV PDF/Word file:
* **`personal_info`**: Contact details.
* **`summary`**: A general candidate professional overview.
* **`skills`**: A categorized inventory of technical competencies (Databases, Cloud Technologies, Workflow & Scheduling, Programming, soft skills).
* **`experience`**: Array of employment instances including company, role name, start/end dates, responsibilities, and impacts.
* **`projects`**: Custom candidate projects with bullet highlight points.
* **`education`**: Credentials, degrees, and academic institutions.

---

## 3. Resume Parser Heuristics (`resume_parser.py`)
If `resume_data.json` does not exist on engine startup, `resume_parser.py` is invoked to process `input/resume.pdf` using PyPDF/layout headers.

### 3.1 Overlapping Experience Duration Math
When calculating total experience, candidate timelines may feature overlapping dates (e.g., freelance work concurrent with primary employment). The parser resolves this with the following algorithm:
1. Normalize all experience dates (handles formats like "July 2022", "07/2022", "Present" -> `datetime.date`).
2. Sort employment durations chronologically.
3. Merge overlapping segments to calculate total experience while deducting double-counted days.
4. Convert the net active days into total years and months.

---

## 4. Multi-Profile Management & Isolation
To support multi-candidate execution, the platform provides the `ProfileManager` class inside `shared/profile_manager.py`.

### 4.1 Asset Mapping Isolation
When switching profiles, candidate assets are isolated on the filesystem to keep databases, cookie states, and resumes separated:
* **Configuration Preference File**: `storage/input/profiles/{profile_name}.json`
* **Master Resume File**: `storage/input/profiles/{profile_name}_resume.pdf`
* **Microsoft Edge User Context Directory**: `storage/edge-profile-{profile_name}/`

### 4.2 Dynamic Switching and Imports
* **Import**: Saves dictionary configurations to `storage/input/profiles/{name}.json` via `.import_profile()`.
* **Switch**: Dynamic load calls using `.switch_profile()` load the target configurations, swap paths, and adjust runtime behaviors.

### 4.3 SQLite Daily Application Metrics
Each profile has its daily submission counts tracked inside SQLite to prevent exceeding limits:
```sql
CREATE TABLE IF NOT EXISTS profile_metrics (
    profile_name TEXT,
    date TEXT,
    applied_count INTEGER DEFAULT 0,
    PRIMARY KEY (profile_name, date)
);
```
On application submission, `ProfileManager.increment_daily_count(name)` updates SQLite metrics. The engine validates permissions using `ProfileManager.check_daily_limit(name, limit)` before initiating new browser searches.

---

## 5. Cover Letter Management & Templates
The system supports generating, caching, and exporting customized cover letters using the `CoverLetterManager` class inside `shared/cover_letter_manager.py`.

### 5.1 Dynamic Style Templates
Cover letters can be generated matching distinct corporate vibes:
* **`formal`**: Standard corporate structure, formal tone, traditional header and salutation.
* **`technical`**: Emphasizes technical stacks, engineering metrics, and architectures.
* **`creative`**: Emphasizes passion, storytelling, startup focus, and conversational tone.

### 5.2 SQLite Draft History Persistence
All generated cover letter drafts are logged inside SQLite to enable preview, reuse, and regeneration without incurring duplicate LLM tokens:
```sql
CREATE TABLE IF NOT EXISTS cover_letter_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT,
    template_name TEXT,
    letter_text TEXT,
    created_at TEXT
);
```

### 5.3 Preview & Document Export
* **Preview**: Calling `.get_preview(job_id)` retrieves the raw draft text.
* **DOCX Export**: Calling `.export_letter(job_id, template_name)` creates a professionally styled `.docx` letter in `storage/temp/` using standard page margins (1.0 inch) and elegant fonts (11pt Arial) for candidate submissions.
