"""Read API keys from the repo's .env file only (never from the shell, never printed)."""
import os

_ENV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")  # repo root (this file is in code/)


def load_key(name):
    if not os.path.exists(_ENV_PATH):
        return None
    with open(_ENV_PATH) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            if k.startswith("export "):
                k = k[len("export "):].strip()
            if k == name:
                return v.strip().strip('"').strip("'")
    return None
