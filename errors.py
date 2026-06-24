class JobAcquisitionError(Exception):
    """Base class for all job acquisition platform exceptions."""
    pass

class LinkedInError(JobAcquisitionError):
    """Raised when there is an issue with LinkedIn navigation or authentication."""
    pass

class EasyApplyError(JobAcquisitionError):
    """Raised when an error occurs during LinkedIn Easy Apply execution."""
    pass

class ExternalApplyError(JobAcquisitionError):
    """Raised when an error occurs during external ATS form execution."""
    pass

class ResumeError(JobAcquisitionError):
    """Raised when tailored resume generation or conversion fails."""
    pass

class UploadError(JobAcquisitionError):
    """Raised when a file upload fails."""
    pass

class DashboardError(JobAcquisitionError):
    """Raised when a dashboard operation fails."""
    pass
