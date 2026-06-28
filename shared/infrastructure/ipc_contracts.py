import json
import time
import os

class ActiveRunContract:
    """
    Contracts defining the schema of the inter-process communication (IPC)
    JSON state file (active_run.json). Handles serialization and validation checks.
    """
    REQUIRED_KEYS = {"status", "current_job", "start_ts", "last_update_ts"}

    def __init__(self, status="Idle", current_job="Agent Idle", start_ts=0.0, last_update_ts=0.0):
        self.status = str(status)
        self.current_job = str(current_job)
        self.start_ts = float(start_ts) if start_ts else time.time()
        self.last_update_ts = float(last_update_ts) if last_update_ts else time.time()

    @classmethod
    def from_dict(cls, data):
        """Validates dictionary elements and instantiates the contract model."""
        if not isinstance(data, dict):
            raise TypeError("IPC contract source must be a dictionary.")
        missing = cls.REQUIRED_KEYS - set(data.keys())
        if missing:
            raise KeyError(f"IPC contract is missing mandatory elements: {missing}")
        return cls(
            status=data["status"],
            current_job=data["current_job"],
            start_ts=data["start_ts"],
            last_update_ts=data["last_update_ts"]
        )

    def to_dict(self):
        """Serializes contract elements to a dictionary."""
        return {
            "status": self.status,
            "current_job": self.current_job,
            "start_ts": self.start_ts,
            "last_update_ts": self.last_update_ts
        }

    def write_to_file(self, filepath):
        """Validates parameters and writes them atomically as a JSON file."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        # Write to a temp file first and rename to ensure atomicity
        temp_filepath = filepath + ".tmp"
        with open(temp_filepath, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)
        os.replace(temp_filepath, filepath)

    @classmethod
    def read_from_file(cls, filepath):
        """Reads, parses, and validates the IPC contract from a JSON file."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"IPC status file not found: {filepath}")
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)
