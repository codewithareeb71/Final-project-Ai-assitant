from __future__ import annotations

import threading
import time
from typing import Optional, Callable

from app_config import config
from PyQt6.QtCore import QObject, pyqtSignal, QTimer


class VoiceController(QObject):
    voice_input_received = pyqtSignal(str)
    state_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._listening = False
        self._speaking = False
        self._muted = False
        self._push_to_talk = False
        self._hands_free = False
        self._wake_word_enabled = False
        self._wake_word = f"Hey {config.assistant_name}"
        self._ptt_key = "V"
        self._listener_thread: Optional[threading.Thread] = None
        self._running = False

    @property
    def is_listening(self) -> bool:
        return self._listening

    @property
    def is_speaking(self) -> bool:
        return self._speaking

    @property
    def muted(self) -> bool:
        return self._muted

    def set_muted(self, muted: bool):
        self._muted = muted
        if muted:
            self.stop_listening()
        self.state_changed.emit("muted" if muted else "unmuted")

    def start_listening(self):
        if self._muted or self._listening:
            return
        self._listening = True
        self.state_changed.emit("listening")

    def stop_listening(self):
        self._listening = False
        self.state_changed.emit("idle")

    def start_speaking(self):
        self._speaking = True
        self._listening = False
        self.state_changed.emit("speaking")

    def stop_speaking(self):
        self._speaking = False
        if not self._muted:
            self._listening = True
            self.state_changed.emit("listening")

    def toggle_mute(self):
        self.set_muted(not self._muted)

    def set_push_to_talk(self, enabled: bool):
        self._push_to_talk = enabled

    def set_hands_free(self, enabled: bool):
        self._hands_free = enabled

    def set_wake_word(self, enabled: bool, word: str = f"Hey {config.assistant_name}"):
        self._wake_word_enabled = enabled
        self._wake_word = word

    def interrupt(self):
        if self._speaking:
            self.stop_speaking()
            self.state_changed.emit("interrupted")

    def get_state(self) -> str:
        if self._muted:
            return "muted"
        if self._speaking:
            return "speaking"
        if self._listening:
            return "listening"
        return "idle"

    def simulate_voice_input(self, text: str):
        self.voice_input_received.emit(text)


class WakeWordDetector(QObject):
    wake_word_detected = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._enabled = False
        self._word = f"Hey {config.assistant_name}"

    def set_word(self, word: str):
        self._word = word

    def set_enabled(self, enabled: bool):
        self._enabled = enabled

    @property
    def enabled(self) -> bool:
        return self._enabled

    def start(self):
        if self._enabled:
            pass

    def stop(self):
        pass
