# 14 Plugin Architecture - Job Acquisition Platform v2.0

## 1. Extension Capabilities
The platform features an open, modular design that allows developers to extend the application's functionality. Extension points include:
1. **ATS Platform Handlers**: Add support for custom recruiting dashboards.
2. **Dynamic Document Layout Templates**: Inject bespoke style configurations for resume and cover letter exports.

---

## 2. Writing Custom ATS Handlers

Adding support for a new ATS follows a structured, plugin-like workflow:

```mermaid
graph LR
    A[Create ats/my_platform.py] --> B[Implement apply interface]
    B --> C[Add platform key to agent.py imports list]
    C --> D[Test via validation_suite.py]
```

### 2.1 Developer Step-by-Step:

#### Step 1: Create the script
Create a file inside the `ats/` folder (e.g., `ats/my_platform.py`).

#### Step 2: Implement the standard `apply` interface
All ATS handlers must export a top-level `apply` function with the following signature:
```python
import asyncio
import ats.generic_filler as generic_filler

async def apply(page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
    print(f"Applying to MyPlatform: {job_details['title']}")
    
    # 1. Handle cookie banner & check for CAPTCHA
    await generic_filler.dismiss_cookie_banners(page)
    await generic_filler.handle_captcha_pause(page)
    
    # 2. Complete inputs using generic_filler mapping rules
    await generic_filler.fill_inputs(page, candidate_profile, resume_pdf_path, cover_letter_pdf_path)
    
    # 3. Handle platform-specific custom elements
    # (e.g. click custom checkboxes, handle file terms)
    
    # 4. Trigger submit and confirm success
    submitted = await generic_filler.click_submit(page)
    if submitted:
        await asyncio.sleep(2)
        return await generic_filler.detect_success(page)
    return False
```

#### Step 3: Register in the dynamic module loader
Open `agent.py` and append your platform identifier string (matching the file basename) to the dynamic imports list:
```python
for p in ['workday', 'greenhouse', 'lever', ..., 'my_platform']:
    ats_modules[p] = importlib.import_module(f"ats.{p}")
```

---

## 3. Dynamic Document Layout Plugins
The layout system in `tailor_resume.py` uses python-docx. Developers can register new document layout options by adding specific style functions:
* **Font and Typography Sets**: Change target parameters in `set_font()` font mapping defaults.
* **Palette Swaps**: Update `COLOR_PRIMARY` and `COLOR_SECONDARY` variable constants to reflect brand design requests.

---

## 4. Writing Custom Job Discovery Providers
The platform allows registering custom scraping and search engine plugins by subclassing `BaseDiscoveryProvider` defined in `engine/job_discovery.py`.

### 4.1 Implementation Steps

#### Step 1: Subclass `BaseDiscoveryProvider`
Create a provider class implementing the abstract `.fetch_jobs(query, location, page_instance)` method. It must return a list of raw dictionaries:
```python
from job_discovery import BaseDiscoveryProvider

class MyCustomJobProvider(BaseDiscoveryProvider):
    def fetch_jobs(self, query, location, page_instance=None):
        # 1. Fetch search listings (either via Playwright or REST API requests)
        # 2. Return a list of raw dictionaries
        return [
            {
                "job_id": "custom_101",
                "title": "Systems Architect",
                "company": "Enterprise Corp",
                "location": "Dallas, TX",
                "url": "https://careers.enterprise.com/jobs/101"
            }
        ]
```

#### Step 2: Register on `JobDiscoveryEngine`
Instantiate and register the provider on the central discovery engine:
```python
from job_discovery import JobDiscoveryEngine

discovery_engine = JobDiscoveryEngine(db_engine)
discovery_engine.register_provider("custom_portal", MyCustomJobProvider())
```

#### Step 3: Run Discovery
Calling `.discover_jobs("custom_portal", query, location)` runs the provider, normalizes different dictionary schemas into standard `NormalizedJob` schemas, filters duplicates against SQLite histories, and returns clean, unique listings.

