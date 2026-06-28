import os
import sys

def load_env(env_path=".env"):
    """
    Parses a key=value .env file and loads variables directly into os.environ.
    Ignores empty lines and comments starting with '#'.
    """
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip()
                    # Strip quotes if present
                    if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
                        v = v[1:-1]
                    os.environ[k] = v
        return True
    return False

def get_env(key, default=None, cast_type=str):
    """
    Fetches a variable from os.environ and casts it to cast_type.
    Supports str, int, float, bool (matches true/1/t/y), and list (comma-separated strings).
    """
    val = os.environ.get(key)
    if val is None:
        return default

    if cast_type == str:
        return str(val)
    elif cast_type == int:
        return int(val)
    elif cast_type == float:
        return float(val)
    elif cast_type == bool:
        return val.lower() in ("true", "1", "t", "y", "yes")
    elif cast_type == list:
        return [x.strip() for x in val.split(",") if x.strip()]
    else:
        try:
            return cast_type(val)
        except Exception:
            return default
