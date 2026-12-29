"""Settings, read from .env in the project root. .env.example describes each one."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parents[2]

load_dotenv(PROJECT_ROOT / ".env")


def setting(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"{name} is missing: add it to .env (see .env.example)")
    return value
