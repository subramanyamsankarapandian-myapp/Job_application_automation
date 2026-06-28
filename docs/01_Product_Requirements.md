# 01 Product Requirements - Job Acquisition Platform v2.0

## 1. Functional Requirements

### 1.1 Automated Job Application Pipeline
* **Multi-Query Job Search**: System must accept a list of roles and locations and search LinkedIn or other search providers sequentially.
* **Duplicate Application Check**: System must verify the database (`applications.db`) before starting an application to prevent resubmitting to the same Job ID or URL.
* **Match Evaluation**: Before executing any application, the agent must evaluate the job description and assign a compatibility score based on skills, experience, location, and role. It must skip jobs with a score below the candidate's `min_matching_score`.

### 1.2 LinkedIn Easy Apply Automation
* **Modal Iteration**: The system must navigate LinkedIn Easy Apply modals dynamically, clicking "Next" or "Review" and handling multi-page forms.
* **Question Resolution**: The agent must answer dynamic text, checkbox, and radio inputs. Standard questions must be answered using profile matching; unknown questions must trigger a terminal prompt or log an approval request to the dashboard.
* **Resume Upload**: Automatically locate the appropriate customized resume and upload it to the corresponding form field.
* **Safety Pause (`REVIEW_MODE`)**: If `REVIEW_MODE` is enabled, the agent must pause on the final step, emit an audio alarm, and wait for manual user confirmation before submitting.

### 1.3 External ATS Platform Automation
* **ATS Detection**: If an application redirects to an external site, the system must parse the domain and HTML structure to identify the host platform (e.g. Greenhouse, Lever, Workday, etc.).
* **Tab Hooking**: Open external links in a new browser tab, retaining session cookies, and trigger the corresponding sub-handler in the `ats/` module.
* **Generic Fallback**: If no specific ATS handler matches, the system must utilize a generic HTML parser to match fields (First Name, Last Name, Email, Resume Upload, etc.) and auto-fill them.

### 1.4 Resume & Document Customization
* **Cover Letter Generation**: Automatically draft professional cover letters aligned with the job description and candidate profile.
* **Layout Preservation**: Convert customized resumes and cover letters from DOCX to PDF preserving formatting (using Microsoft Word COM dispatch).
* **Asset Caching**: Cache generated files to avoid duplicate API calls and file creation if the inputs have not changed.

### 1.5 Interactive Dashboard Portal
* **Pending Approvals Queue**: Present jobs pending in `REVIEW_MODE` allowing the user to click "Approve", "Skip", or "Reject".
* **Dashboard Analytics**: Display visual charts for daily applications, approval rates, failed applications, and success metrics.

---

## 2. Non-Functional Requirements

### 2.1 CAPTCHA & MFA Resilience
* **Human-in-the-Loop Pauses**: The system must detect when a browser page is blocked by CAPTCHA, MFA, or OTP screens, halt automation, play a sound alert, and wait until the candidate completes the challenge.

### 2.2 Connection Self-Healing
* **CDP Reconnections**: If Microsoft Edge closes or drops connection, the `browser_manager.py` must detect the drop, attempt to restart Edge in headless/headed debugging mode, and reconnect to the DevTools session.

### 2.3 System Performance & Footprint
* **Non-Blocking I/O**: Use async/await for Playwright commands to prevent locking the main thread.
* **Document Engine Cache**: Compute SHA-256 hashes of input resumes and JDs to check if tailoring is required, reducing LLM token costs.

### 2.4 Safety & Compliance
* **Blacklisting**: Filter out jobs matching whitelisted/blacklisted keywords, companies, or agencies defined in `profile.json`.
