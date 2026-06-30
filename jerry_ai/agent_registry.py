import json
import threading
from pathlib import Path
from typing import Dict, List

_LOCK = threading.Lock()
_STATE_FILE = Path(__file__).resolve().parent / "agents_state.json"


def _load() -> Dict[str, dict]:
    try:
        if _STATE_FILE.exists():
            return json.loads(_STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _save(state: Dict[str, dict]) -> None:
    try:
        _STATE_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    except Exception:
        pass


def register_agent(name: str, status: str = "active", current_task: str = "", last_activity: str = "", tasks_completed: int = 0) -> None:
    with _LOCK:
        state = _load()
        state[name] = {
            "name": name,
            "status": status,
            "current_task": current_task,
            "last_activity": last_activity,
            "tasks_completed": tasks_completed,
        }
        _save(state)


def update_agent(name: str, **fields) -> None:
    with _LOCK:
        state = _load()
        agent = state.get(name, {"name": name})
        agent.update(fields)
        state[name] = agent
        _save(state)


def unregister_agent(name: str) -> None:
    with _LOCK:
        state = _load()
        if name in state:
            del state[name]
            _save(state)


def list_agents() -> List[dict]:
    with _LOCK:
        state = _load()
        return list(state.values())
