import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
DEFAULT_DATA_FILE = BASE_DIR / "database" / "data.json"

load_dotenv(ENV_FILE, encoding="utf-8-sig", interpolate=False)


def secret_key():
    """Read SECRET_KEY from .env, creating it on the first run."""
    value = os.getenv("SECRET_KEY")
    if not value or value == "replace_with_a_long_random_string":
        value = secrets.token_hex(32)
        with ENV_FILE.open("a", encoding="utf-8") as file:
            file.write(f"\nSECRET_KEY={value}\n")
    return value


class Config:
    SECRET_KEY = secret_key()

    # All data is saved in this JSON file.
    DATA_FILE = DEFAULT_DATA_FILE
