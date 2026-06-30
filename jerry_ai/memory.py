import json
from pathlib import Path
from typing import Any

from app_config import config

DEFAULT_MEMORY = {
    "assistant_name": config.assistant_name,
    "user_name": "Areeb",
    "creator": "Senior Developer Areeb",
    "interactions": [],
    "delegation": {"whatsapp": "WhatsApp Agent"},
    "whatsapp_history": {}
}

class MemoryStore:
    def __init__(self, path: Path):
        self.path = path
        self.data = DEFAULT_MEMORY.copy()
        self._load()
        if not self.path.exists():
            self.save()

    def _load(self) -> None:
        try:
            if self.path.exists():
                self.data.update(json.loads(self.path.read_text(encoding="utf-8")))
        except Exception:
            self.data = DEFAULT_MEMORY.copy()

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        except Exception:
            pass

    def recall(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def record_interaction(self, user_command: str, result: str) -> None:
        self.data.setdefault("interactions", []).append({
            "command": user_command,
            "result": result,
        })
        self.save()
