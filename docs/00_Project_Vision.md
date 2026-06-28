# 00 Project Vision - Job Acquisition Platform v2.0

## 1. Core Vision
The job application landscape is asymmetric: employers utilize Applicant Tracking Systems (ATS) and AI filters to screen thousands of resumes in seconds, while candidates must manually browse boards, fill out identical forms, and write tailored letters one by one. 

The **Job Acquisition Platform** aims to level the playing field by providing candidates with an autonomous, enterprise-grade agent that automates the job search lifecycle. By combining web scraping, LLM-based tailoring, automated form-filling, and centralized status tracking, the platform transforms a time-consuming manual task into a configuration-driven pipeline.

---

## 2. Strategic Positioning & Paradigm Shift
This platform moves the candidate from a manual operator to a supervisor of an automated funnel:

```mermaid
graph TD
    A[Manual Job Search] -->|Traditional| B(Manual Copy-Paste & Repetitive Forms)
    C[Platform Paradigm] -->|Autonomous Agent| D(Review & Approve Filtered Applications)
    D --> E[Automatic Submission]
```

### The Transition: v1.0 to v2.0
* **v1.0 (AI Job Application Platform)**: Focused exclusively on LinkedIn "Easy Apply" automation, relying on terminal-based manual inputs and simple local files.
* **v2.0 (Job Acquisition Platform)**: Expands the scope to the broader web, detecting external applicant tracking systems (Greenhouse, Lever, etc.) and launching browser context tabs to fill forms. Introduces an interactive web-based dashboard and a fuzzy-matching question engine.

---

## 3. Automated Job Matching Philosophy
The matching engine evaluates matches based on:
1. **Precision Matching**: No broad-scale spam. The engine scores each job description using four distinct components (Skills, Experience, Location, and ATS keywords) against the candidate's parsed resume and `profile.json`.
2. **Deterministic & Semantic Scoring**: A hybrid model that extracts skills from job descriptions, compares years of experience, and validates geographic compatibility before making application decisions.
3. **Safety First**: Incorporates a `REVIEW_MODE` toggle. When active, it halts on the final page of any form, sounds a system alert, and prompts the user to verify the inputs on the glassmorphic dashboard before submitting.

---

## 4. Target Audience & Business Impact
* **Target Audience**: Active and passive job seekers seeking roles matching specific skill sets (e.g., Software Engineering, Data Engineering, Product Management).
* **Efficiency Impact**: Reduces average application time from 15 minutes to under 10 seconds.
* **Scale**: Enables candidates to monitor 100+ job boards daily, filtering out duplicates, blacklisted companies, and mismatched requirements.
