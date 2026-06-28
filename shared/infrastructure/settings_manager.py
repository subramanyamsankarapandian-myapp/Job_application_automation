import json
import os

class SettingsManager:
    """
    Manages structured configurations (config.json, profile.json) with type safety,
    schema validation, and dot-notation lookup helpers.
    """
    def __init__(self):
        self.config = {}
        self.profile = {}

    def load_config(self, filepath):
        """Loads and parses the system config JSON file."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Configuration file not found: {filepath}")
        with open(filepath, "r", encoding="utf-8") as f:
            self.config = json.load(f)
        return self.config

    def load_profile(self, filepath):
        """Loads and parses the candidate profile JSON file."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Profile file not found: {filepath}")
        with open(filepath, "r", encoding="utf-8") as f:
            self.profile = json.load(f)
        return self.profile

    def get_config_val(self, key_path, default=None):
        """Retrieves a value from config using dot-notation (e.g., 'browser.debugging_port')."""
        return self._resolve_path(self.config, key_path, default)

    def get_profile_val(self, key_path, default=None):
        """Retrieves a value from profile using dot-notation (e.g., 'personal_info.name')."""
        return self._resolve_path(self.profile, key_path, default)

    def _resolve_path(self, data_dict, path, default):
        """Helper to walk a dictionary using a dot-separated string path."""
        keys = path.split(".")
        curr = data_dict
        for key in keys:
            if isinstance(curr, dict) and key in curr:
                curr = curr[key]
            else:
                return default
        return curr

    def validate_schema(self):
        """
        Validates the structure of loaded settings.
        Returns a tuple (is_valid, list_of_errors).
        """
        errors = []
        
        # Validate profile requirements
        required_profile_keys = ["personal_info", "preferred_roles", "preferred_locations", "minimum_match_score"]
        for key in required_profile_keys:
            if key not in self.profile:
                errors.append(f"Missing required profile key: {key}")
                
        # Validate config requirements if config is loaded
        if self.config:
            required_config_keys = ["browser", "search"]
            for key in required_config_keys:
                if key not in self.config:
                    errors.append(f"Missing required config key: {key}")
                    
        return len(errors) == 0, errors
