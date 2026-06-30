from __future__ import annotations

import json
import sys
import threading
from pathlib import Path
from typing import Optional


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR = _base_dir()
CONFIG_DIR = BASE_DIR / "config"
USER_CONFIG_FILE = CONFIG_DIR / "user_prefs.json"

DEFAULT_ASSISTANT_NAME = "Jerry"
DEFAULT_USER_NAME = "User"


class AppConfig:
    _instance: Optional["AppConfig"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "AppConfig":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._listeners = []
        self._prefs = self._load()

    def _load(self) -> dict:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        if USER_CONFIG_FILE.exists():
            try:
                return json.loads(USER_CONFIG_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def _save(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        USER_CONFIG_FILE.write_text(json.dumps(self._prefs, indent=2), encoding="utf-8")

    def get(self, key: str, default=None):
        return self._prefs.get(key, default)

    def set(self, key: str, value):
        self._prefs[key] = value
        self._save()
        self._notify(key, value)

    def update(self, data: dict):
        self._prefs.update(data)
        self._save()
        for k, v in data.items():
            self._notify(k, v)

    @property
    def assistant_name(self) -> str:
        return self._prefs.get("assistant_name", DEFAULT_ASSISTANT_NAME)

    @assistant_name.setter
    def assistant_name(self, value: str):
        self.set("assistant_name", value)

    @property
    def user_name(self) -> str:
        return self._prefs.get("user_name", DEFAULT_USER_NAME)

    @user_name.setter
    def user_name(self, value: str):
        self.set("user_name", value)

    @property
    def display_name_title(self) -> str:
        return self.assistant_name.upper()

    @property
    def display_name_caps(self) -> str:
        return self.assistant_name.capitalize()

    def format(self, template: str) -> str:
        return template.replace("{assistant_name}", self.assistant_name)\
                       .replace("{assistant_title}", self.display_name_title)\
                       .replace("{user_name}", self.user_name)

    def subscribe(self, callback):
        self._listeners.append(callback)

    def unsubscribe(self, callback):
        if callback in self._listeners:
            self._listeners.remove(callback)

    def _notify(self, key: str, value):
        for cb in self._listeners:
            try:
                cb(key, value)
            except Exception:
                pass


config = AppConfig()
