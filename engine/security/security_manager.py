import os
import base64
import hashlib
import datetime
import logging

logger = logging.getLogger("platform.security")

class SecurityManager:
    """
    Provides credential encryption/obfuscation, profile PIN validation,
    isolated browser directories sandbox mappings, and database audit logs tracing.
    """
    def __init__(self, db_engine=None, key="antigravity_secret_key_2026"):
        self.db_engine = db_engine
        self.key = key

    def encrypt_value(self, raw_value):
        """
        Encrypts a raw string using XOR masking and Base64 encoding.
        Prevents plain text storage of API credentials in settings JSON files.
        """
        if not raw_value:
            return ""
        try:
            # Reversible XOR cipher
            masked = "".join(chr(ord(c) ^ ord(self.key[i % len(self.key)])) for i, c in enumerate(raw_value))
            return base64.b64encode(masked.encode("utf-8")).decode("utf-8")
        except Exception as e:
            logger.error(f"Encryption failed: {e}")
            return ""

    def decrypt_value(self, cipher_value):
        """Decrypts a base64 encoded XOR masked string."""
        if not cipher_value:
            return ""
        try:
            decoded = base64.b64decode(cipher_value.encode("utf-8")).decode("utf-8")
            return "".join(chr(ord(c) ^ ord(self.key[i % len(self.key)])) for i, c in enumerate(decoded))
        except Exception as e:
            logger.error(f"Decryption failed: {e}")
            return ""

    def hash_pin(self, pin):
        """Hashes a profile PIN code using SHA-256."""
        if not pin:
            return ""
        return hashlib.sha256(str(pin).encode("utf-8")).hexdigest()

    def verify_profile_pin(self, stored_pin_hash, entered_pin):
        """Validates entered PIN against the candidate's stored SHA-256 hash."""
        if not stored_pin_hash:
            return True # No PIN configured, defaults to open access
        entered_hash = self.hash_pin(entered_pin)
        return entered_hash == stored_pin_hash

    def log_audit(self, action_type, profile_name, details):
        """Writes security-critical transactions into SQLite audit log table."""
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        query = """
            INSERT INTO audit_logs (timestamp, action_type, profile_name, details)
            VALUES (?, ?, ?, ?)
        """
        if self.db_engine:
            try:
                self.db_engine.execute_query(query, (timestamp, action_type, profile_name, details))
                logger.info(f"AUDIT - [{action_type}] Profile: {profile_name} - {details}")
                return True
            except Exception as e:
                logger.error(f"Audit log write failure: {e}")
        else:
            logger.info(f"AUDIT (No DB) - [{action_type}] Profile: {profile_name} - {details}")
        return False

    def isolate_browser_profile(self, profile_name, base_storage_dir="storage"):
        """Returns the sandboxed filesystem path for Microsoft Edge profile storage."""
        # Sanitize profile name
        safe_name = "".join(c for c in profile_name if c.isalnum() or c in ("-", "_")).strip()
        if not safe_name:
            safe_name = "default"
        profile_path = os.path.join(base_storage_dir, f"edge-profile-{safe_name}")
        logger.debug(f"Resolved isolated browser path: {profile_path}")
        return profile_path
