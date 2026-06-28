import importlib
import logging
from abc import ABC, abstractmethod

logger = logging.getLogger("platform.ats")

class BaseATSHandler(ABC):
    """
    Abstract Base Class defining the standard execution interface
    required by all platform-specific Applicant Tracking System (ATS) plugins.
    """
    @abstractmethod
    async def apply(self, page, job_details, candidate_profile, resume_pdf_path, cover_letter_pdf_path):
        """
        Runs browser automation interactions to fill out and submit
        the job application form on the target platform.
        """
        pass


class ATSRouter:
    """
    Analyzes job application URLs and dynamically resolves and imports
    the matching ATS handler module.
    """
    def __init__(self):
        # Setup matching rules mapping URL strings to module basenames
        self.rules = [
            ("lever.co", "lever"),
            ("greenhouse.io", "greenhouse"),
            ("myworkdayjobs.com", "workday"),
            ("ashbyhq.com", "ashby"),
            ("bamboohr.com", "bamboohr"),
            ("icims.com", "icims"),
            ("jobvite.com", "jobvite"),
            ("recruitee.com", "recruitee"),
            ("smartrecruiters.com", "smartrecruiters"),
            ("successfactors", "successfactors"),
            ("taleo.net", "taleo"),
            ("oracle.com", "oracle")
        ]

    def detect_platform(self, url):
        """
        Matches a job URL against known pattern rules.
        Returns the matching handler name, or 'generic' fallback.
        """
        url_lower = url.lower()
        for pattern, platform in self.rules:
            if pattern in url_lower:
                return platform
        return "generic"

    def get_handler(self, platform_name):
        """
        Dynamically imports the module matching the platform name.
        Falls back to the generic handler on error.
        """
        platform_name = platform_name.lower().strip()
        try:
            # Attempt loading absolute from engine.ats context first
            try:
                module = importlib.import_module(f"engine.ats.{platform_name}")
            except ImportError:
                module = importlib.import_module(f"ats.{platform_name}")
            return module
        except Exception as e:
            logger.warning(f"Could not load ATS handler plugin '{platform_name}': {e}. Using generic fallback.")
            try:
                return importlib.import_module("engine.ats.generic")
            except ImportError:
                return importlib.import_module("ats.generic")
