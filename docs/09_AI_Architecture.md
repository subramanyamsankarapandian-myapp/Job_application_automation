# 09 AI Architecture - Job Acquisition Platform v2.0

## 1. Hybrid Customization Architecture
To balance speed, cost, API limits, and styling quality, the document customization layer implements a dual-mode strategy. It queries LLMs for summary rewriting if API credentials exist, while falling back to deterministic local rule templates in offline or unconfigured environments.

```mermaid
graph TD
    A[Analyze Job Description] --> B{API Credentials Exist?}
    B -->|Yes - Gemini/OpenAI| C[LLM Customization Summary]
    B -->|No| D[Deterministic Local Template Fallback]
    C --> E[Generate Tailored DOCX/PDF Assets]
    D --> E
```

---

## 2. API Integrations & Prompts

### 2.1 Gemini API Integration
* **Model**: `gemini-1.5-flash` (prioritized for low latency and zero-cost API tier).
* **Endpoint**: `generativelanguage.googleapis.com` (REST call via Python's standard `urllib` to eliminate client library dependencies).

### 2.2 OpenAI API Integration
* **Model**: `gpt-4o-mini` (fallback model).
* **Endpoint**: `api.openai.com` (REST call using `urllib`).

### 2.3 Tailoring Prompt Design
The prompt is designed to restrict hallucination and preserve formatting. The system enforces strict constraint instructions:

```text
You are a professional ATS resume writer. Your task is to rewrite the candidate's professional summary to tailor it for a target job description.
Candidate's original summary: {summary}
Candidate's matched skills for this job: {matched_skills}
Target Job Description: {jd_text}

Rules:
1. Focus on matching skills, experience, and technologies.
2. The summary must be brief (3-4 sentences max).
3. Do NOT fabricate any certifications, experience, or skills. Only use details from the candidate's original summary or skills list.
4. Output ONLY the rewritten professional summary text, without any introductory or concluding comments, markdown, or headers.
```

---

## 3. Heuristic Fallback & Customization Engine

### 3.1 Rule-Based Summary Fallback
If API keys are missing, `template_tailor_summary` dynamically generates a professional summary:
1. Extracts the primary role name from the first experience entry.
2. Computes total candidate experience using `resume_parser.py`.
3. Concatenates the top 4 matched skills from the JD into a sentence structure:
   *"Results-driven [Role] with [X]+ years of experience specializing in [Skill A], [Skill B], and [Skill C]..."*

### 3.2 Skill and Bullet Reordering Heuristics
The parser tailors the main resume sections without rewriting content to prevent hallucination:
* **Skill Sorting**: Skills matching the JD keywords are sorted to the front of their respective categories, highlighting candidate suitability for ATS indexers.
* **Experience Bullet Prioritization**: Bullet points in `experience[i].responsibilities` are scanned for matches against the extracted JD skills. Matching bullets are prioritized and moved to the top of each employment listing.
* **Project Reordering**: Highlighted projects matching key technologies are moved to the top of the "Key Projects" section.

---

## 4. Asset Customization Caching
To save LLM tokens and execution time, the agent caches tailored outputs:
* Computes a SHA-256 hash of the `resume.pdf` content combined with the target company name and JD text.
* Checks if a document matching this hash already exists in `output/generated_resumes/`.
* If found, the system reuses the existing PDF, avoiding duplicate API calls and Word COM processes.

---

## 5. Resume Intelligence Client Interfaces
The platform integrates the `ResumeIntelligence` class inside `shared/resume_intelligence.py` to coordinate all LLM operations.

### 5.1 Supported LLM Providers
* **Gemini**: REST requests targeting `generativelanguage.googleapis.com` (model `gemini-1.5-flash`).
* **OpenAI**: Chat completion requests targeting `api.openai.com` (model `gpt-4o-mini`).
* **Claude**: Messages completion requests targeting `api.anthropic.com` (model `claude-3-haiku`).
* **Ollama**: Local container execution requests targeting `localhost:11434/api/generate` (model `llama3`).

### 5.2 Intelligence Actions
* **Resume Optimizer (`optimize_resume`)**: Contextually rewrites candidate experience summaries to highlight technologies requested in the target job description.
* **Keyword Optimizer (`optimize_keywords`)**: Scans JD contents to extract missing keywords, helping candidates rank higher on ATS systems.
* **ATS Score (`calculate_ats_score`)**: Computes a matching percentage (0-100) indicating resume and JD compatibility.
* **Skill Gap Analysis (`analyze_skill_gap`)**: Identifies technical skills requested in the job description that are missing from the resume.
* **Resume Comparison (`compare_resumes`)**: Scores and contrasts different resume drafts.

### 5.3 Temporary File Rotation and Cleanup
Tailoring resumes generates temporary `.docx` and `.pdf` files. To prevent filling up the local disk:
* The system tracks files using age timestamps.
* Calling `intel.cleanup_temporary_files(temp_dir, max_age_days)` walks through temporary directories and deletes files whose modification times exceed the specified age threshold.

