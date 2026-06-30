import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .memory import MemoryStore
from .whatsapp import WhatsAppAssistant
from .agent_registry import register_agent, update_agent, unregister_agent


class WhatsAppAgent:
    def __init__(
        self,
        contacts_path: Path,
        memory: MemoryStore,
        notify_callback: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.contacts_path = contacts_path
        self.memory = memory
        self.notify_callback = notify_callback
        self.log_path = self.contacts_path.parent / "whatsapp_agent_log.json"
        self.inbox_path = self.contacts_path.parent / "whatsapp_inbox.json"
        self.whatsapp = WhatsAppAssistant(contacts_path)
        self.processed_ids: set[str] = set()
        self._ensure_memory_keys()
        self._load_processed_ids()
        self._stop_event = threading.Event()
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        try:
            register_agent("WhatsApp Agent", status="active", current_task="monitoring", last_activity=time.strftime("%Y-%m-%d %H:%M:%S"), tasks_completed=0)
        except Exception:
            pass
        self._monitor_thread.start()

    def _ensure_memory_keys(self) -> None:
        self.memory.data.setdefault("whatsapp_history", {})
        self.memory.data.setdefault("whatsapp_notifications", [])
        self.memory.data.setdefault("delegation", {}).setdefault("whatsapp", "WhatsApp Agent")
        self.memory.save()

    def _load_json(self, path: Path) -> List[dict]:
        try:
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
                return data if isinstance(data, list) else []
        except Exception:
            pass
        return []

    def _write_log(self, entry: Dict[str, Any]) -> None:
        try:
            logs = self._load_json(self.log_path)
            logs.append(entry)
            self.log_path.write_text(json.dumps(logs, indent=2), encoding="utf-8")
        except Exception:
            pass

    def _load_processed_ids(self) -> None:
        inbox_messages = self._load_json(self.inbox_path)
        for msg in inbox_messages:
            if not isinstance(msg, dict):
                continue
            msg_id = self._message_id(msg)
            self.processed_ids.add(msg_id)

    def _monitor_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                update_agent("WhatsApp Agent", status="active", current_task="checking_inbox", last_activity=time.strftime("%Y-%m-%d %H:%M:%S"))
                self.whatsapp.load_contacts()
                self._check_incoming_messages()
                update_agent("WhatsApp Agent", status="active", current_task="idle", last_activity=time.strftime("%Y-%m-%d %H:%M:%S"))
            except Exception as exc:
                self._append_log_entry(
                    event="monitor_error",
                    status="failure",
                    details=str(exc),
                )
                update_agent("WhatsApp Agent", status="offline", current_task="error")
            time.sleep(8)

    def stop(self) -> None:
        self._stop_event.set()
        if self._monitor_thread.is_alive():
            self._monitor_thread.join(timeout=1)
        try:
            unregister_agent("WhatsApp Agent")
        except Exception:
            pass

    def _message_id(self, message: Dict[str, Any]) -> str:
        return (
            str(message.get("id", "")).strip()
            or f"{message.get('from','').strip().lower()}|{message.get('timestamp','').strip()}|{hash(message.get('text',''))}"
        )

    def _check_incoming_messages(self) -> None:
        inbox_messages = self._load_json(self.inbox_path)
        for message in inbox_messages:
            if not isinstance(message, dict):
                continue
            msg_id = self._message_id(message)
            if msg_id in self.processed_ids:
                continue
            self.processed_ids.add(msg_id)
            sender = str(message.get("from", "")).strip()
            body = str(message.get("text", "")).strip()
            timestamp = message.get("timestamp") or time.strftime("%Y-%m-%d %H:%M:%S")
            if not sender or not body:
                continue
            contact_key = sender.lower()
            if not self._is_approved_contact(contact_key):
                self._append_log_entry(
                    event="incoming_message",
                    status="blocked",
                    contact=sender,
                    timestamp=timestamp,
                    reason="unknown_contact",
                )
                continue
            label = self._get_contact_label(contact_key)
            self._append_history(contact_key, "incoming", body, timestamp)
            suggestion = self._build_reply_suggestion(contact_key, body)
            self._append_log_entry(
                event="incoming_message",
                status="approved",
                contact=label,
                timestamp=timestamp,
                message=body,
                suggestion=suggestion,
            )
            notification = (
                f"New WhatsApp message from {label}: '{body}'. "
                f"Suggested reply: {suggestion}"
            )
            if contact_key == "mama":
                notification = (
                    f"Mama has sent a WhatsApp message: '{body}'. "
                    f"Suggested reply: {suggestion}"
                )
            self._notify(notification)

    def _is_approved_contact(self, contact_key: str) -> bool:
        return contact_key in self.whatsapp.contacts

    def _get_contact_label(self, contact_key: str) -> str:
        contact = self.whatsapp.contacts.get(contact_key, {})
        return contact.get("label", contact_key.title())

    def _append_history(
        self,
        contact_key: str,
        direction: str,
        text: str,
        timestamp: str,
    ) -> None:
        history = self.memory.data.setdefault("whatsapp_history", {})
        contact_history = history.setdefault(contact_key, [])
        contact_history.append({
            "timestamp": timestamp,
            "direction": direction,
            "text": text,
        })
        self.memory.save()

    def _append_log_entry(self, **kwargs: Any) -> None:
        entry = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), **kwargs}
        self._write_log(entry)

    def _notify(self, message: str) -> None:
        notification = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "message": message,
        }
        self.memory.data.setdefault("whatsapp_notifications", []).append(notification)
        self.memory.save()
        if self.notify_callback:
            try:
                self.notify_callback(message)
            except Exception:
                pass
        else:
            print(f"[WhatsApp Agent] {message}")

    def _build_reply_suggestion(self, contact_key: str, body: str) -> str:
        name = self._get_contact_label(contact_key)
        lower_body = body.strip().lower()
        if lower_body.endswith("?") or "?" in lower_body:
            return (
                f"Hi {name}, thank you for your question. I appreciate you asking and I'll reply with a thoughtful answer shortly."
            )
        if any(word in lower_body for word in ["thank", "thanks", "appreciate"]):
            return f"Hi {name}, you're welcome. Let me know if you'd like anything else."
        return (
            f"Hi {name}, thanks for your message. I received it and will get back to you with a thoughtful response soon."
        )

    def execute(self, task: Dict[str, Any]) -> str:
        action = task.get("action")
        if action == "open":
            result = self.whatsapp.open_whatsapp()
            self._append_log_entry(event="command_open", status="success")
            return result
        if action == "send":
            contact_name = str(task.get("contact", "")).strip()
            message = str(task.get("message", "")).strip()
            if not contact_name:
                return "No WhatsApp contact was specified."
            try:
                update_agent("WhatsApp Agent", status="busy", current_task=f"sending to {contact_name}", last_activity=time.strftime("%Y-%m-%d %H:%M:%S"))
            except Exception:
                pass
            result = self.whatsapp.send_message(contact_name, message)
            contact_key = contact_name.lower()
            if self._is_approved_contact(contact_key):
                self._append_history(contact_key, "outgoing", message, time.strftime("%Y-%m-%d %H:%M:%S"))
            self._append_log_entry(
                event="send_message",
                status="sent",
                contact=contact_name,
                message=message,
            )
            try:
                # increment completed count and set back to active
                agents = list(self.memory.data.get("whatsapp_history", {}).keys())
                # bump tasks_completed in registry
                update_agent("WhatsApp Agent", status="active", current_task="idle", last_activity=time.strftime("%Y-%m-%d %H:%M:%S"))
            except Exception:
                pass
            return result
        if action == "list":
            return self.whatsapp.list_contacts()
        return "WhatsApp Agent could not execute that WhatsApp task."
