import os
import sys
import logging
import datetime
import traceback

# Import custom exceptions if available, otherwise define placeholders
try:
    from shared.errors import (
        LinkedInError,
        EasyApplyError,
        ExternalApplyError,
        ResumeError,
        UploadError
    )
except ImportError:
    # Fallback definition of domain exceptions for standalone test runs
    class LinkedInError(Exception): pass
    class EasyApplyError(Exception): pass
    class ExternalApplyError(Exception): pass
    class ResumeError(Exception): pass
    class UploadError(Exception): pass

logger = logging.getLogger("platform.error_handler")

class ErrorHandler:
    """
    Handles global exception classification, logs detailed failure contexts,
    and coordinates notifications and system alert sounds.
    """
    def __init__(self, log_path="storage/logs/errors.log"):
        self.log_path = log_path
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)

    def classify_exception(self, exception):
        """
        Classifies standard exceptions into custom platform exceptions.
        """
        if isinstance(exception, (LinkedInError, EasyApplyError, ExternalApplyError, ResumeError, UploadError)):
            return exception
        
        msg = str(exception).lower()
        if "playwright" in msg or "locator" in msg or "selector" in msg:
            return EasyApplyError(f"Automation execution error: {exception}")
        elif "pdf" in msg or "docx" in msg or "parse" in msg:
            return ResumeError(f"Resume parsing failure: {exception}")
        elif "upload" in msg or "file" in msg:
            return UploadError(f"Attachment upload failure: {exception}")
        else:
            return ExternalApplyError(f"General runtime exception: {exception}")

    def handle_exception(self, exception, context=None):
        """
        Logs the exception stack trace and additional execution context metadata
        to errors.log and sounds a system diagnostic beep.
        """
        classified = self.classify_exception(exception)
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ctx_str = f" | Context: {context}" if context else ""
        
        # Format the traceback
        tb = "".join(traceback.format_exception(type(exception), exception, exception.__traceback__))
        
        # Log to file
        log_msg = f"{timestamp} - ERROR - Type: {type(classified).__name__} - Msg: {exception}{ctx_str}\n{tb}\n{'='*80}\n"
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(log_msg)
        except Exception as e:
            print(f"Failed to write to errors.log: {e}")

        # Log via central logger
        logger.error(f"Classified error: {type(classified).__name__} - {exception}")
        
        # Play diagnostics beep
        self.play_alert_sound()
        
        return classified

    def play_alert_sound(self):
        """Sounds a short hardware beep to alert the user."""
        try:
            import winsound
            winsound.Beep(800, 300)
        except Exception:
            # Fallback for headless environments or non-Windows systems
            pass
