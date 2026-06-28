# 10 ATS Framework - Job Acquisition Platform v2.0

## 1. ATS Framework Modularity
The platform handles applications outside LinkedIn by hosting a dedicated folder of Applicant Tracking System (ATS) plugins in `ats/`. This folder contains:
* Specific ATS handlers (e.g., `greenhouse.py`, `lever.py`, `workday.py`, `ashby.py`, `taleo.py`, etc.).
* A unified, centralized autofilling engine (`generic_filler.py`).
* A generic fallback handler (`generic.py`) for unrecognized platforms.

```mermaid
graph TD
    A[Identify Application Redirection] --> B{Determine ATS Platform}
    B -->|Recognized| C[Load specific module e.g. Greenhouse]
    B -->|Unrecognized| D[Load generic.py fallback]
    C --> E[Call generic_filler.py core methods]
    D --> E
```

---

## 2. Dynamic Platform Detection & Loading

### 2.1 Heuristic Domain Detection:
When the agent navigates to a job posting link, it evaluates the DOM hierarchy and document URL:
* **Domain Matching**: Scans URL structure (e.g., `boards.greenhouse.io/*` -> Greenhouse, `jobs.lever.co/*` -> Lever).
* **HTML Signature Matching**: Parses metadata, class names, or body ID attributes (e.g., presence of `id="workday-application"` or a favicon referencing oracle).

### 2.2 Importlib Dynamic Import:
Rather than hardcoding dependencies, the agent dynamically registers and loads sub-handlers at runtime:
```python
# Dyn import inside agent.py
ats_modules = {}
platforms = ['workday', 'greenhouse', 'lever', 'oracle', 'successfactors', 
             'icims', 'smartrecruiters', 'taleo', 'ashby', 'jobvite', 'bamboohr', 'recruitee', 'generic']
for p in platforms:
    try:
        ats_modules[p] = importlib.import_module(f"ats.{p}")
    except Exception as e:
        logger.warning(f"Could not import ATS module {p}: {e}")
```

---

## 3. Dynamic Field Autofill Mechanics (`generic_filler.py`)
The `generic_filler.py` module exposes structural functions utilized across all sub-handlers:

### 3.1 CAPTCHA & Security Check Interruption:
* **Selector Scans**: Searches for iframes matching `recaptcha`, `hcaptcha`, or `arkose` containers, as well as verification labels.
* **Poll Loop**: Sounds system beeps via `winsound` and halts execution for up to 5 minutes, checking every 2 seconds to see if the user solved the puzzle.

### 3.2 Form Element Matching & Answering:
* **Text Input Fields**: Matches locator elements (e.g., `input[type="text"]`, `input[type="email"]`, `input[type="tel"]`) by label content. Maps details from `profile.json` (name, email, github link, etc.).
* **Dropdown Selection**: Parses target options, matching values using fuzzy comparison (e.g. mapping "Yes" / "Authorize" for work authorization requests).
* **File Uploads**: Locates inputs with `type="file"`, uploads tailored resume PDFs and cover letters.
* **Cookie Banner Bypass**: Automatically detects and clicks standard cookie consent elements (e.g., "Accept All", "Accept Cookies") to prevent blocking clicks.
* **Success Verification**: Scans landing pages after form submission for keywords (e.g., "Thank you", "Application received", "Submitted") to verify status.

---

## 4. ATS Router and Platform Contracts
To improve modularity, routing and handler contracts are isolated under `engine/ats/ats_framework.py`.

### 4.1 Shared Handler Contract (`BaseATSHandler`)
All platform sub-handlers (e.g. Greenhouse, Lever, Workday) follow the `BaseATSHandler` interface contract:
```python
from abc import ABC, abstractmethod

class BaseATSHandler(ABC):
    @abstractmethod
    async def apply(self, page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
        """
        Runs Playwright actions to fill and submit application forms.
        """
        pass
```

### 4.2 Dynamic Platform Router (`ATSRouter`)
The `ATSRouter` analyzes job URLs and loads the target handler module:
* **Detection (`detect_platform`)**: Evaluates URL host patterns (e.g. `lever.co` -> `lever`, `myworkdayjobs.com` -> `workday`).
* **Dynamic Import (`get_handler`)**: Dynamically resolves and loads the handler module at runtime using Python `importlib`, falling back to `generic.py` if the specific platform handler is missing or throws loading errors.

