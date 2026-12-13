import json
from pathlib import Path
from app.exceptions import ConfigError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = PROJECT_ROOT / "config.json"


def load_config():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise ConfigError("config.json not found")
    except json.JSONDecodeError:
        raise ConfigError("config.json is damaged")


def get_db_settings():
    try:
        return load_config()["db"]
    except KeyError:
        raise ConfigError("config.json has no 'db' section")

def get_ai_settings():
    try:
        return load_config()["ai"]
    except KeyError:
        raise ConfigError("config.json has no 'ai' section")