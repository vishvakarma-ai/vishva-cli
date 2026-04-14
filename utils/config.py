"""
CLI Configuration Manager

Reads and writes the local CLI config stored at ~/.vishvakarma/config.json.
This file stores non-sensitive settings like the kernel URL and Vishva Hub
authentication token (JWT, not API keys).

API keys for LLM providers are NEVER stored here.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONFIG_DIR = Path.home() / ".vishvakarma"
CONFIG_FILE = CONFIG_DIR / "config.json"

_DEFAULTS: dict[str, Any] = {
    "kernel_url": "http://localhost:8000",
    "hub_url": "https://api.vishvakarma.ai",
    "auth_token": None,
    "default_provider": "openai",
}


def get_config() -> dict[str, Any]:
    """Read the config file and return merged defaults."""
    if not CONFIG_FILE.exists():
        return dict(_DEFAULTS)
    with open(CONFIG_FILE, encoding="utf-8") as f:
        stored = json.load(f)
    merged = dict(_DEFAULTS)
    merged.update(stored)
    return merged


def set_config(key: str, value: Any) -> None:
    """Write a single config value."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    config = get_config()
    config[key] = value
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)


def save_config(config: dict[str, Any]) -> None:
    """Write the entire config dict."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
