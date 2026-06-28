import os
import sys
import logging
from logging.handlers import RotatingFileHandler

# Default log settings
LOG_DIR = "storage/logs"
APP_LOG_PATH = os.path.join(LOG_DIR, "application.log")
ERR_LOG_PATH = os.path.join(LOG_DIR, "errors.log")
MAX_BYTES = 5 * 1024 * 1024  # 5MB
BACKUP_COUNT = 3

def setup_logging(log_level=logging.INFO):
    """
    Sets up the central logging subsystem with console, standard file,
    and separate error file logging targets.
    """
    os.makedirs(LOG_DIR, exist_ok=True)
    
    # Standard format
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Root Logger setup
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Clear existing handlers to avoid duplicates
    if root_logger.handlers:
        root_logger.handlers.clear()
        
    # Console Handler (to stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(log_level)
    root_logger.addHandler(console_handler)
    
    # Application File Handler (rotating log)
    app_handler = RotatingFileHandler(APP_LOG_PATH, maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8")
    app_handler.setFormatter(formatter)
    app_handler.setLevel(log_level)
    root_logger.addHandler(app_handler)
    
    # Error File Handler (separates errors, rotating log)
    err_handler = RotatingFileHandler(ERR_LOG_PATH, maxBytes=MAX_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8")
    err_handler.setFormatter(formatter)
    err_handler.setLevel(logging.ERROR)
    root_logger.addHandler(err_handler)

def get_logger(name):
    """Returns a logger with the given name."""
    return logging.getLogger(name)
