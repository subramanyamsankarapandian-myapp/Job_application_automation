# 06 Engine Architecture - Job Acquisition Platform v2.0

## 1. Engine Core Overview
The engine core is centered around the `JobAppAgent` class in `agent.py`. It orchestrates the entire runtime pipeline: browser session setup, job querying, parsing, evaluation, form answering, document tailoring, database logging, and dashboard updates.

```mermaid
graph TD
    A[Start agent.py] --> B[Initialize JobAppAgent]
    B --> C[Load config.json & input/profile.json]
    B --> D[Parse/Verify resume_data.json]
    D --> E[Establish Edge CDP Connection]
    E --> F[Execute Search Loop]
    F --> G[Extract Job Listings]
    G --> H[Process Individual Job Listing]
```

---

## 2. Main Search & Pagination Loop
The search loop iterates through permutations of target roles and locations defined in `input/profile.json`.

```python
# Conceptual loop layout in agent.py
for role in profile["roles"]:
    for location in profile["locations"]:
        # 1. Format search URL
        search_url = format_linkedin_search(role, location)
        await page.goto(search_url)
        
        # 2. Iterate pages
        for page_index in range(config["search"]["max_pages"]):
            job_cards = await page.locator(config["selectors"]["job_cards"]).all()
            for card in job_cards:
                await process_job_card(card)
            
            # 3. Handle pagination
            next_button = page.locator(config["selectors"]["next_page"])
            if await next_button.is_visible():
                await next_button.click()
            else:
                break
```

### Safety and Boundary Conditions:
* **Max Pages**: Limits search depth (configured via `max_pages` in `config.json`) to prevent infinite paging.
* **Rate Limit Delays**: Implements randomized sleep intervals (e.g., 2–6 seconds) between actions to mimic human browser interactions and avoid trigger-happy security limits.
* **Easy Apply Loop Safety**: Restricts the maximum number of pages in any single application modal (typically capped at 12 steps). If clicking "Next" fails to transition pages twice due to invisible validation errors, the agent halts and flags the application for manual review.

---

## 3. The V2 Matching Engine
The matching engine (`evaluate_match`) evaluates job postings against the candidate profile by calculating a composite matching score (0–100%):

$$Score = (w_1 \times Skills) + (w_2 \times Experience) + (w_3 \times Location) + (w_4 \times ATS\_Keywords)$$

### Scoring Dimensions:
1. **Skills Match**: Compares words in the JD text against the skills array in `resume_data.json`.
2. **Experience Match**: Parses the JD text for required experience strings (e.g., "3+ years", "5 years of experience") and compares it with the candidate's total experience calculated by `resume_parser.py`.
3. **Location Match**: Confirms whether the job location is compatible with the candidate's preferred locations list (handles remote, hybrid, and onsite preferences).
4. **Company Filter**: Prioritizes jobs from companies in the whitelist/priority list (`profile.json`) by adding a scoring bonus, while immediately skipping jobs matching blacklisted companies.
5. **Score Evaluation**: If the calculated score is below `min_matching_score` (configured in `profile.json`), the job is logged as `SKIPPED` in the database and the agent moves to the next listing.

---

## 4. Job Scheduler Pipeline
To decouple execution loop steps from timing/priority parameters, the engine utilizes the `JobScheduler` class in `engine/scheduler.py`.

### 4.1 Priority-Based Queueing
Jobs are added to the scheduler queue using `.add_job(job_data, priority)`. 
* **Priorities**: High (`1`), Medium (`2`), and Low (`3`).
* **Sorting**: The internal queue maintains absolute sort order, serving highest priority items first, falling back to FIFO order for jobs of the same priority level.

### 4.2 Dynamic Controls & Working Hours
* **Pause / Resume**: The dispatcher can pause the queue loop using `.pause()` and resume it using `.resume()`, enabling user intervention via dashboards.
* **Working Hours Windows**: The scheduler ensures the agent mimics natural human behavior by only processing jobs during active hour windows (e.g. `09:00` to `18:00`), checked via `.is_within_working_hours()`. It handles custom daylight shifts as well as night shifts (e.g. `22:00` to `06:00`).

### 4.3 Task Retries and Thresholds
* **Failure Counters**: Tracks individual failure incidents per job ID using `.record_failure(job_id)`.
* **Retries Validation**: Checks against max retry parameters using `.should_retry(job_id)` before re-queueing a failed application lead, preventing infinite loop crashes.

