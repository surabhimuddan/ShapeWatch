import os
from pathlib import Path


def database_path():
    return Path(os.getenv("DRIFT_DB_PATH", "drift.db")).expanduser().resolve()
