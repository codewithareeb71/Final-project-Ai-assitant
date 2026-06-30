import json
import os
import time
import urllib.parse
import webbrowser
from pathlib import Path
from typing import Dict, Optional, List

class WhatsAppAssistant:
    def __init__(self, contacts_path: Path):
        self.contacts_path = contacts_path
        self.log_path = self.contacts_path.parent / "whatsapp_log.json"
        self.contacts: Dict[str, Dict[str, str]] = {}
        self.load_contacts()

    def _load_json(self, path: Path) -> Optional[List[dict]]:
        try:
            if path.exists():
                return json.loads(path.read_text(encoding="utf-8")) or []
        except Exception:
            pass
        return []

    def _append_log(self, entry: dict) -> None:
        try:
            logs = self._load_json(self.log_path)
            if not isinstance(logs, list):
                logs = []
            logs.append(entry)
            self.log_path.write_text(json.dumps(logs, indent=2), encoding="utf-8")
        except Exception:
            pass

    def load_contacts(self) -> None:
        try:
            with open(self.contacts_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            for item in data.get("contacts", []):
                name = item.get("name", "").strip().lower()
                phone = item.get("phone", "").strip()
                priority = item.get("priority", "normal").strip().lower()
                if name and phone:
                    self.contacts[name] = {
                        "phone": phone,
                        "label": item.get("name", name),
                        "priority": priority,
                    }
        except Exception:
            self.contacts = {}

    def list_contacts(self) -> str:
        if not self.contacts:
            return "No approved WhatsApp contacts are configured."
        return ", ".join(item["label"] for item in self.contacts.values())

    def open_whatsapp(self) -> str:
        try:
            if os.name == "nt":
                os.startfile("https://web.whatsapp.com")
                self._append_log({
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "event": "open_whatsapp",
                    "status": "success",
                    "details": "Opened WhatsApp Web."
                })
                return "WhatsApp Web opened in the default browser."
        except Exception:
            pass
        webbrowser.open("https://web.whatsapp.com")
        self._append_log({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "event": "open_whatsapp",
            "status": "success",
            "details": "Opened WhatsApp Web."
        })
        return "WhatsApp Web opened in the default browser."

    def send_message(self, contact_name: str, message: str) -> str:
        contact_key = contact_name.strip().lower()
        contact = self.contacts.get(contact_key)
        if not contact:
            self._append_log({
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "event": "send_message",
                "contact": contact_name,
                "message": message,
                "status": "blocked",
                "reason": "unknown_contact"
            })
            raise RuntimeError(
                "Contact is not in the approved WhatsApp contacts list. "
                "Only approved contacts can receive messages."
            )
        phone = contact["phone"]
        encoded = urllib.parse.quote_plus(message)
        url = f"https://web.whatsapp.com/send?phone={urllib.parse.quote_plus(phone)}&text={encoded}"
        webbrowser.open(url)
        self._append_log({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "event": "send_message",
            "contact": contact["label"],
            "phone": phone,
            "message": message,
            "status": "sent"
        })
        return f"Opening WhatsApp Web to send a message to {contact['label']}."
