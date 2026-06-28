import re
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger("platform.job_discovery")

class NormalizedJob:
    """
    Standardized schema representing a job listing across different providers.
    """
    def __init__(self, job_id, title, company, location, url, provider, description=""):
        self.job_id = str(job_id).strip()
        self.title = str(title).strip()
        self.company = str(company).strip()
        self.location = str(location).strip()
        self.url = str(url).strip()
        self.provider = str(provider).strip()
        self.description = str(description).strip()

    def to_dict(self):
        return {
            "job_id": self.job_id,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "url": self.url,
            "provider": self.provider,
            "description": self.description
        }


class BaseDiscoveryProvider(ABC):
    """
    Abstract Base Class for discovery provider plugins.
    """
    @abstractmethod
    def fetch_jobs(self, query, location, page_instance=None):
        """
        Fetches job details. Returns a list of raw dictionaries.
        """
        pass


class JobDiscoveryEngine:
    """
    Orchestrates the job discovery pipeline: queries providers, normalizes outputs,
    runs duplicate checking, and registers third-party plugins.
    """
    def __init__(self, db_engine=None):
        self.db_engine = db_engine
        self.providers = {}

    def register_provider(self, name, provider_instance):
        """Registers a discovery provider plugin."""
        if not isinstance(provider_instance, BaseDiscoveryProvider):
            raise TypeError("Provider must subclass BaseDiscoveryProvider")
        self.providers[name.lower()] = provider_instance
        logger.info(f"Registered job discovery provider plugin: {name}")

    def normalize(self, raw_data, provider_name):
        """
        Normalizes raw provider dictionary schemas into standard NormalizedJob schemas.
        """
        # Read fields dynamically supporting different casing and key conventions
        job_id = raw_data.get("job_id") or raw_data.get("id") or raw_data.get("jobId") or ""
        title = raw_data.get("title") or raw_data.get("job_title") or raw_data.get("role") or "Unknown Title"
        company = raw_data.get("company") or raw_data.get("company_name") or "Unknown Company"
        location = raw_data.get("location") or raw_data.get("job_location") or "Remote"
        url = raw_data.get("url") or raw_data.get("link") or raw_data.get("job_url") or ""
        description = raw_data.get("description") or raw_data.get("jd") or ""

        return NormalizedJob(
            job_id=job_id,
            title=title,
            company=company,
            location=location,
            url=url,
            provider=provider_name,
            description=description
        )

    def is_duplicate(self, normalized_job):
        """
        Checks if a normalized job is already registered in the database.
        """
        if not self.db_engine:
            return False
            
        # 1. Query self.db_engine first to ensure test isolation
        query = """
            SELECT 1 FROM applications 
            WHERE job_id = ? OR (LOWER(company) = ? AND LOWER(job_title) = ?)
            LIMIT 1
        """
        try:
            rows = self.db_engine.execute_query(query, (
                normalized_job.job_id,
                normalized_job.company.lower(),
                normalized_job.title.lower()
            ))
            return len(rows) > 0
        except Exception as e:
            # 2. Fallback to importing database.db module
            try:
                import database.db as db
                return db.is_duplicate(normalized_job.job_id, normalized_job.company, normalized_job.title)
            except Exception:
                return False

    def discover_jobs(self, provider_name, query, location, page_instance=None):
        """
        Executes discovery on a provider, normalizes data, and filters duplicates.
        """
        prov_key = provider_name.lower()
        if prov_key not in self.providers:
            raise ValueError(f"Provider not registered: {provider_name}")

        logger.info(f"Running discovery: {provider_name} | Query: {query} | Location: {location}")
        raw_list = self.providers[prov_key].fetch_jobs(query, location, page_instance)
        
        results = []
        for raw in raw_list:
            norm = self.normalize(raw, provider_name)
            if not self.is_duplicate(norm):
                results.append(norm)
            else:
                logger.info(f"Duplicate filtered: {norm.title} at {norm.company}")
        return results


# =====================================================================
# Concrete Mock Providers for LinkedIn, Workday, Lever, Greenhouse, etc.
# =====================================================================

class MockLinkedInProvider(BaseDiscoveryProvider):
    def fetch_jobs(self, query, location, page_instance=None):
        return [
            {"job_id": "li_101", "role": "Python Engineer", "company_name": "OpenAI", "location": "San Francisco", "url": "https://linkedin.com/jobs/view/li_101"},
            {"job_id": "li_102", "role": "Data Engineer", "company_name": "Google", "location": location, "url": "https://linkedin.com/jobs/view/li_102"}
        ]

class MockWorkdayProvider(BaseDiscoveryProvider):
    def fetch_jobs(self, query, location, page_instance=None):
        return [
            {"id": "wd_201", "title": "Software Engineer II", "company": "Workday Inc", "location": "Pleasanton", "link": "https://workday.myworkdayjobs.com/jobs/wd_201"}
        ]

class MockLeverProvider(BaseDiscoveryProvider):
    def fetch_jobs(self, query, location, page_instance=None):
        return [
            {"jobId": "lev_301", "title": "Backend Developer", "company": "Figma", "location": "Remote", "url": "https://jobs.lever.co/figma/lev_301"}
        ]

class MockGreenhouseProvider(BaseDiscoveryProvider):
    def fetch_jobs(self, query, location, page_instance=None):
        return [
            {"id": "gh_401", "title": "Data Analyst", "company": "Stripe", "location": location, "url": "https://boards.greenhouse.io/stripe/jobs/gh_401"}
        ]

class MockCareerPagesProvider(BaseDiscoveryProvider):
    def fetch_jobs(self, query, location, page_instance=None):
        return [
            {"job_id": "cp_501", "title": "Machine Learning Engineer", "company": "Meta", "location": "Menlo Park", "url": "https://meta.com/careers/cp_501"}
        ]
