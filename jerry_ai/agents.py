import re
import shutil
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

try:
    import pyttsx3
except ImportError:
    pyttsx3 = None

try:
    import speech_recognition as sr
except ImportError:
    sr = None

from app_config import config
from .memory import MemoryStore
from .utils import (
    check_windows_updates,
    clean_temp_files,
    copy_file,
    create_folder,
    ensure_parent_directory,
    find_files,
    format_seconds,
    get_system_status,
    lock_pc,
    logoff_user,
    normalize_path,
    open_application,
    rename_path,
    restart_pc,
    resolve_shared_path,
    shutdown_pc,
    sleep_pc,
)
from .whatsapp import WhatsAppAssistant
from .whatsapp_agent import WhatsAppAgent


class VoiceEngine:
    def __init__(self) -> None:
        self.engine = None
        if pyttsx3 is not None:
            try:
                self.engine = pyttsx3.init()
                self.engine.setProperty("rate", 160)
            except Exception:
                self.engine = None

    def speak(self, text: str) -> None:
        if not self.engine:
            return
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception:
            pass


class VoiceRecognizer:
    def __init__(self) -> None:
        self.available = sr is not None

    def listen(self) -> str:
        if sr is None:
            raise RuntimeError("Voice input is unavailable because SpeechRecognition is not installed.")
        recognizer = sr.Recognizer()
        try:
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.8)
                audio = recognizer.listen(source, timeout=10, phrase_time_limit=12)
            return recognizer.recognize_google(audio)
        except Exception as exc:
            raise RuntimeError(f"Could not recognize speech: {exc}") from exc


class PlannerAgent:
    def _extract_delay(self, text: str) -> int:
        match = re.search(r"(\d+)\s*(minutes|minute|mins|min)", text)
        if match:
            return int(match.group(1)) * 60
        match = re.search(r"(\d+)\s*(seconds|secs|sec)", text)
        if match:
            return int(match.group(1))
        return 0

    def _extract_app(self, text: str) -> Optional[str]:
        apps = [
            "chrome", "vs code", "vscode", "notepad", "whatsapp",
            "calculator", "calc", "paint", "explorer", "file manager",
            "task manager", "taskmgr", "settings", "windows settings",
            "firefox", "mozilla", "edge", "microsoft edge",
            "telegram", "spotify", "music", "discord", "vlc",
            "video player", "media player", "powershell", "terminal", "cmd", "command prompt"
        ]
        for candidate in apps:
            if candidate in text:
                return candidate
        return None

    def _extract_file_name(self, text: str) -> str:
        match = re.search(r"(?:called|named|as) ([\w\-. ]+)", text)
        if match:
            name = match.group(1).strip()
            if not Path(name).suffix:
                name = f"{name}.txt"
            return name
        match = re.search(r"(?:create|open|read|delete|move) file ([\w\-. ]+)", text)
        if match:
            name = match.group(1).strip()
            if not Path(name).suffix:
                name = f"{name}.txt"
            return name
        if "test" in text:
            return "test.txt"
        return "new_file.txt"

    def _extract_location(self, text: str) -> Path:
        if "desktop" in text:
            return resolve_shared_path("desktop")
        if "documents" in text:
            return resolve_shared_path("documents")
        if "downloads" in text:
            return resolve_shared_path("downloads")
        if "pictures" in text:
            return resolve_shared_path("pictures")
        return resolve_shared_path("desktop")

    def _extract_path(self, text: str) -> Path:
        match = re.search(r"(?:file |path )?(?:at |in )?([\w\-\./\\: ]+)", text)
        if match:
            candidate = match.group(1).strip()
            return normalize_path(candidate)
        return Path.cwd()

    def _extract_move_paths(self, text: str) -> Dict[str, Path]:
        from_path = Path.cwd()
        to_path = Path.cwd()
        match = re.search(r"from ([\w\-\./\\: ]+) to ([\w\-\./\\: ]+)", text)
        if match:
            from_path = normalize_path(match.group(1).strip())
            to_path = normalize_path(match.group(2).strip())
        return {"source": from_path, "destination": to_path}

    def _extract_whatsapp(self, text: str) -> Dict[str, str]:
        match = re.search(
            r"send .*message to ([\w\s]+?) (?:saying|with|that says|text) ([\w\W]+)",
            text,
            re.IGNORECASE,
        )
        if match:
            return {"contact": match.group(1).strip(), "message": match.group(2).strip()}
        match = re.search(r"send .*message to ([\w\s]+)", text, re.IGNORECASE)
        if match:
            return {"contact": match.group(1).strip(), "message": ""}
        return {"contact": "", "message": ""}

    def plan(self, text: str) -> Dict[str, Any]:
        command = text.strip()
        lower = command.lower()
        if not command:
            return {"intent": "empty"}
        wake_word = config.assistant_name.lower()
        command = re.sub(rf"^{wake_word}[,\s]*", "", command, flags=re.I).strip()
        lower = command.lower()
        if "what is your name" in lower or "your name" in lower:
            return {"intent": "identity", "target": "assistant_name"}
        if "who created you" in lower or "creator" in lower:
            return {"intent": "identity", "target": "creator"}
        if "purpose" in lower or "what are you" in lower:
            return {"intent": "identity", "target": "purpose"}
        if "shutdown" in lower:
            return {
                "intent": "system",
                "action": "shutdown",
                "delay": self._extract_delay(lower),
            }
        if "restart" in lower or "reboot" in lower:
            return {
                "intent": "system",
                "action": "restart",
                "delay": self._extract_delay(lower),
            }
        if "lock" in lower and "pc" in lower:
            return {"intent": "system", "action": "lock"}
        if "sleep" in lower or "sleep pc" in lower or "sleep mode" in lower or "suspend" in lower:
            return {"intent": "system", "action": "sleep"}
        if "logoff" in lower or "log off" in lower or "sign off" in lower or "logout" in lower:
            return {"intent": "system", "action": "logoff"}
        if "clean temp" in lower or "clean temporary" in lower or "clear temp" in lower:
            return {"intent": "system", "action": "clean_temp"}
        if "check update" in lower or "check updates" in lower or "windows update" in lower:
            return {"intent": "system", "action": "check_updates"}
        if "system status" in lower or ("show" in lower and "status" in lower) or any(word in lower for word in ["cpu", "ram", "memory", "disk"]):
            return {"intent": "system", "action": "status"}
        if any(word in lower for word in ["open", "launch", "start"]):
            app = self._extract_app(lower)
            if app:
                return {"intent": "system", "action": "open_app", "app_name": app}
        if "create file" in lower or "make file" in lower or "new file" in lower:
            location = self._extract_location(lower)
            name = self._extract_file_name(lower)
            return {"intent": "file", "action": "create", "path": location / name}
        if "create folder" in lower or "create directory" in lower or "make folder" in lower or "mkdir" in lower:
            location = self._extract_location(lower)
            folder_match = re.search(r"(?:named|called|as) ([\w\-. ]+)", lower)
            folder_name = folder_match.group(1).strip() if folder_match else "new_folder"
            return {"intent": "file", "action": "create_folder", "path": location / folder_name}
        if "read file" in lower or "open file" in lower or "show file" in lower:
            path = self._extract_path(lower)
            return {"intent": "file", "action": "read", "path": path}
        if "copy file" in lower or ("copy" in lower and "file" in lower):
            points = self._extract_move_paths(lower)
            return {"intent": "file", "action": "copy", **points}
        if "rename file" in lower or "rename folder" in lower or ("rename" in lower and ("file" in lower or "folder" in lower)):
            path = self._extract_path(lower)
            new_name_match = re.search(r"(?:to|as|named|called) ([\w\-. ]+)", lower)
            new_name = new_name_match.group(1).strip() if new_name_match else "renamed_item"
            return {"intent": "file", "action": "rename", "path": path, "new_name": new_name}
        if "move file" in lower or ("move" in lower and "file" in lower):
            points = self._extract_move_paths(lower)
            return {"intent": "file", "action": "move", **points}
        if "delete file" in lower or "remove file" in lower or ("delete" in lower and "file" in lower):
            path = self._extract_path(lower)
            return {"intent": "file", "action": "delete", "path": path}
        if "list files" in lower or "list folder" in lower or "show folder" in lower or "show files" in lower:
            location = self._extract_location(lower)
            return {"intent": "file", "action": "list", "path": location}
        if "find file" in lower or "search file" in lower or ("search" in lower and "file" in lower):
            location = self._extract_location(lower)
            name = self._extract_file_name(lower) if "named" in lower or "called" in lower else ""
            ext_match = re.search(r"\.(\w{1,6})", lower)
            extension = ext_match.group(1) if ext_match else ""
            if not name and "extension" in lower:
                ext_match = re.search(r"extension (?:is )?([\w]+)", lower)
                extension = ext_match.group(1) if ext_match else extension
            return {
                "intent": "file",
                "action": "find",
                "path": location,
                "name": name,
                "extension": extension,
            }
        if "whatsapp" in lower or ("send" in lower and "message to" in lower):
            whatsapp = self._extract_whatsapp(command)
            if whatsapp["contact"]:
                return {
                    "intent": "whatsapp",
                    "action": "send",
                    "contact": whatsapp["contact"],
                    "message": whatsapp["message"],
                    "delegate": "whatsapp_agent",
                }
            return {"intent": "whatsapp", "action": "open", "delegate": "whatsapp_agent"}
        return {"intent": "unknown", "text": command}


class ValidatorAgent:
    def validate(self, task: Dict[str, Any]) -> Dict[str, Any]:
        intent = task.get("intent")
        if intent == "empty":
            return {"allowed": False, "need_confirmation": False, "message": "No command was provided."}
        if intent == "unknown":
            return {"allowed": False, "need_confirmation": False, "message": "I did not understand that command. Please try again."}
        if intent == "system" and task.get("action") in {"shutdown", "restart", "clean_temp", "sleep", "logoff"}:
            delay = task.get("delay", 0)
            action = task.get("action")
            action_text = action.replace("_", " ")
            if action == "logoff":
                action_text = "log off"
            prompt = f"Confirm {action_text}"
            if delay:
                prompt += f" in {format_seconds(delay)}"
            prompt += "?"
            return {"allowed": True, "need_confirmation": True, "message": prompt}
        if intent == "file" and task.get("action") == "delete":
            path = task.get("path")
            if not path or not Path(path).exists():
                return {"allowed": False, "need_confirmation": False, "message": "The file or folder does not exist."}
            return {"allowed": True, "need_confirmation": True, "message": "Confirm delete of the requested file or folder?"}
        if intent == "whatsapp" and task.get("action") == "send":
            if not task.get("contact"):
                return {"allowed": False, "need_confirmation": False, "message": "Please specify an approved contact name for WhatsApp."}
            if not task.get("message"):
                return {"allowed": False, "need_confirmation": False, "message": "Please include the message you want to send."}
        return {"allowed": True, "need_confirmation": False, "message": ""}


class ExecutorAgent:
    def __init__(self, whatsapp: WhatsAppAssistant, whatsapp_agent: WhatsAppAgent, memory: MemoryStore) -> None:
        self.whatsapp = whatsapp
        self.whatsapp_agent = whatsapp_agent
        self.memory = memory

    def _safe_path(self, target: Path) -> bool:
        try:
            resolved = target.resolve()
            return str(resolved).startswith(str(Path.home().resolve()))
        except Exception:
            return False

    def _list_directory(self, path: Path) -> str:
        if not self._safe_path(path):
            return f"Access denied: {path}"
        try:
            if not path.exists():
                return f"Path not found: {path}"
            if not path.is_dir():
                return f"Not a directory: {path}"
            items = []
            for item in sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
                if item.is_dir():
                    items.append(f"📁 {item.name}/")
                else:
                    items.append(f"📄 {item.name} ({item.stat().st_size // 1024} KB)")
            return f"Contents of {path}:\n" + "\n".join(items) if items else f"Directory is empty: {path}"
        except Exception as exc:
            return f"Could not list directory: {exc}"

    def _find_files(self, base: Path, name: str = "", extension: str = "") -> str:
        if not self._safe_path(base):
            return f"Access denied: {base}"
        try:
            name = name.strip().lower()
            extension = extension.strip().lower().lstrip(".")
            results = find_files(base, name=name or None, extension=extension or None, max_results=20)
            if not results:
                return "No matching files found."
            return "Found files:\n" + "\n".join(str(path) for path in results)
        except Exception as exc:
            return f"File search failed: {exc}"

    def execute(self, task: Dict[str, Any]) -> str:
        intent = task.get("intent")
        if intent == "identity":
            subject = task.get("target")
            if subject == "assistant_name":
                return self.memory.recall("assistant_name", config.assistant_name)
            if subject == "creator":
                return self.memory.recall("creator", "Senior Developer Areeb")
            if subject == "purpose":
                return "I help with desktop tasks, system control, file management, and safe automation."
        if intent == "system":
            action = task.get("action")
            if action == "shutdown":
                return shutdown_pc(task.get("delay", 0))
            if action == "restart":
                return restart_pc(task.get("delay", 0))
            if action == "lock":
                return lock_pc()
            if action == "sleep":
                return sleep_pc()
            if action == "logoff":
                return logoff_user()
            if action == "check_updates":
                return check_windows_updates()
            if action == "status":
                return get_system_status()
            if action == "clean_temp":
                return clean_temp_files()
            if action == "open_app":
                return open_application(task.get("app_name", ""))
        if intent == "whatsapp":
            return self.whatsapp_agent.execute(task)
        if intent == "file":
            action = task.get("action")
            path = task.get("path")
            if isinstance(path, str):
                path = normalize_path(path)
            if action == "create":
                if not path:
                    return "No file path was specified."
                if not self._safe_path(path):
                    return f"Access denied: {path}"
                if path.exists():
                    return f"File already exists: {path}"
                ensure_parent_directory(path)
                try:
                    path.write_text("", encoding="utf-8")
                    return f"Created file at {path}."
                except Exception as exc:
                    return f"Could not create file: {exc}"
            if action == "create_folder":
                if not path:
                    return "No folder path was specified."
                if not self._safe_path(path):
                    return f"Access denied: {path}"
                if path.exists():
                    return f"Folder already exists: {path}"
                try:
                    return create_folder(path)
                except Exception as exc:
                    return f"Could not create folder: {exc}"
            if action == "read":
                if not path or not path.exists():
                    return "The requested file does not exist."
                if not self._safe_path(path):
                    return f"Access denied: {path}"
                if path.is_dir():
                    return self._list_directory(path)
                try:
                    return path.read_text(encoding="utf-8", errors="replace")
                except Exception as exc:
                    return f"Could not read file: {exc}"
            if action == "copy":
                source = task.get("source")
                destination = task.get("destination")
                if isinstance(source, str):
                    source = normalize_path(source)
                if isinstance(destination, str):
                    destination = normalize_path(destination)
                if not source or not source.exists():
                    return "The source file does not exist."
                if not destination:
                    return "No destination was specified."
                if not self._safe_path(source) or not self._safe_path(destination):
                    return "Access denied for source or destination."
                ensure_parent_directory(destination)
                try:
                    return copy_file(source, destination)
                except Exception as exc:
                    return f"Could not copy file: {exc}"
            if action == "rename":
                if not path or not path.exists():
                    return "The requested path does not exist."
                if not self._safe_path(path):
                    return f"Access denied: {path}"
                new_name = task.get("new_name")
                if not new_name:
                    return "No new name was specified."
                try:
                    return rename_path(path, new_name)
                except Exception as exc:
                    return f"Could not rename path: {exc}"
            if action == "move":
                source = task.get("source")
                destination = task.get("destination")
                if isinstance(source, str):
                    source = normalize_path(source)
                if isinstance(destination, str):
                    destination = normalize_path(destination)
                if not source or not source.exists():
                    return "The source file or folder does not exist."
                if not destination:
                    return "No destination was specified."
                if not self._safe_path(source) or not self._safe_path(destination):
                    return "Access denied for source or destination."
                ensure_parent_directory(destination)
                try:
                    shutil.move(str(source), str(destination))
                    return f"Moved {source} to {destination}."
                except Exception as exc:
                    return f"Could not move file: {exc}"
            if action == "delete":
                if not path or not path.exists():
                    return "The requested path does not exist."
                if not self._safe_path(path):
                    return f"Access denied: {path}"
                try:
                    if path.is_dir():
                        shutil.rmtree(path)
                        return f"Deleted folder {path}."
                    path.unlink()
                    return f"Deleted file {path}."
                except Exception as exc:
                    return f"Could not delete path: {exc}"
            if action == "list":
                if not path or not self._safe_path(path):
                    return f"Access denied: {path}"
                return self._list_directory(path if isinstance(path, Path) else Path.cwd())
            if action == "find":
                if not path or not self._safe_path(path):
                    return f"Access denied: {path}"
                return self._find_files(path if isinstance(path, Path) else Path.cwd(), task.get("name", ""), task.get("extension", ""))
        if intent == "whatsapp":
            if task.get("action") == "open":
                return self.whatsapp.open_whatsapp()
            if task.get("action") == "send":
                return self.whatsapp.send_message(task.get("contact", ""), task.get("message", ""))
        return "The command was parsed but could not be executed."


class JerryAssistant:
    def __init__(
        self,
        memory_path: Path,
        contacts_path: Path,
        confirm_callback: Optional[Callable[[str], bool]] = None,
    ) -> None:
        self.memory = MemoryStore(memory_path)
        self.whatsapp = WhatsAppAssistant(contacts_path)
        self.whatsapp_agent = WhatsAppAgent(
            contacts_path,
            memory=self.memory,
            notify_callback=self._whatsapp_notify,
        )
        self.planner = PlannerAgent()
        self.validator = ValidatorAgent()
        self.executor = ExecutorAgent(self.whatsapp, self.whatsapp_agent, self.memory)
        self.confirm_callback = confirm_callback or self._default_confirm
        self.voice_engine = VoiceEngine()
        self.voice_recognizer = VoiceRecognizer()

    def _whatsapp_notify(self, message: str) -> None:
        self.memory.data.setdefault("whatsapp_notifications", []).append({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "message": message,
        })
        self.memory.save()
        try:
            self.speak(message)
        except Exception:
            pass

    def _default_confirm(self, prompt: str) -> bool:
        answer = input(f"{prompt} (yes/no): ").strip().lower()
        return answer in {"yes", "y"}

    def listen_voice(self) -> str:
        return self.voice_recognizer.listen()

    def speak(self, text: str) -> None:
        threading.Thread(target=self.voice_engine.speak, args=(text,), daemon=True).start()

    def handle_command(self, command: str) -> str:
        cleaned = command.strip()
        an = config.assistant_name
        if not cleaned:
            return f"Please provide a command for {an}."
        if cleaned.lower() in {"help", "commands", "options"}:
            wake = an.lower()
            return (
                f"{an} understands commands like:\n"
                "  System Control:\n"
                f"    - {wake} open chrome\n"
                f"    - {wake} shutdown pc\n"
                f"    - {wake} restart pc\n"
                f"    - {wake} lock pc\n"
                f"    - {wake} sleep pc\n"
                f"    - {wake} logoff\n"
                f"    - {wake} show system status\n"
                f"    - {wake} check windows updates\n"
                "  File Management:\n"
                f"    - {wake} create file test on desktop\n"
                f"    - {wake} read file test.txt\n"
                f"    - {wake} list files on desktop\n"
                f"    - {wake} find files named document\n"
                f"    - {wake} delete file old.txt\n"
                f"    - {wake} clean temp files\n"
                "  WhatsApp:\n"
                f"    - {wake} send message to Areeb saying hello"
            )
        task = self.planner.plan(cleaned)
        validation = self.validator.validate(task)
        if not validation.get("allowed", False):
            return validation.get("message", "That command cannot be executed.")
        if validation.get("need_confirmation", False):
            if not self.confirm_callback(validation.get("message", "Confirm action?")):
                return "Action was cancelled by the user."
        try:
            result = self.executor.execute(task)
            self.memory.record_interaction(cleaned, result)
            self.speak(result)
            return result
        except Exception as exc:
            return f"Error executing command: {exc}"
