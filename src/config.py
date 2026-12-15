"""Shared paths and config loading used by every pipeline step."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
SQL_DIR = ROOT / "sql"

# DATA_DIR can be changed with an environment variable (used by tests, CI and demo runs
# so that sample data never mixes with your real warehouse).
DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data"))
RAW_DIR = DATA_DIR / "raw"
EXPORT_DIR = DATA_DIR / "powerbi"
DB_PATH = DATA_DIR / "warehouse.db"


def load_json(name: str) -> dict:
    """Read a JSON file from the config/ folder."""
    return json.loads((CONFIG_DIR / name).read_text(encoding="utf-8"))
