from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import threading
import time
import traceback
from pathlib import Path

import sounddevice as sd
from google import genai
from google.genai import types
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QAction
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QPushButton, QMessageBox,
    QSystemTrayIcon, QMenu, QStyle, QDialog,
)

from ui import JarvisUI, LoginDialog, C, SetupOverlay
from memory.memory_manager import load_memory, update_memory, format_memory_for_prompt
from app_config import config
from subscription_manager import subscription, SubscriptionStatus
from account_manager import account, AccountError
from setup_wizard import SetupWizard, load_user_prefs, save_user_prefs
from settings_dialog import SettingsDialog
from trial_license_dashboard import TrialLicenseDashboard
from purchase_dialog import PurchaseDialog
from maps_module import MapWidget
from coding_workspace import CodingWorkspace

from actions.file_processor import file_processor
from actions.flight_finder import flight_finder
from actions.open_app import open_app
from actions.weather_report import weather_action
from actions.send_message import send_message
from actions.reminder import reminder
from actions.computer_settings import computer_settings
from actions.screen_processor import screen_process
from actions.youtube_video import youtube_video
from actions.desktop import desktop_control
from actions.browser_control import browser_control
from actions.file_controller import file_controller
from actions.code_helper import code_helper
from actions.dev_agent import dev_agent
from actions.web_search import web_search as web_search_action
from actions.computer_control import computer_control
from actions.game_updater import game_updater


def get_base_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR = get_base_dir()
API_CONFIG_PATH = BASE_DIR / "config" / "api_keys.json"
PROMPT_PATH = BASE_DIR / "core" / "prompt.txt"
LIVE_MODEL = "models/gemini-2.5-flash-native-audio-preview-12-2025"
CHANNELS = 1
SEND_SAMPLE_RATE = 16000
RECEIVE_SAMPLE_RATE = 24000
CHUNK_SIZE = 1024


def _get_api_key() -> str:
    with open(API_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)["gemini_api_key"]


def _load_system_prompt() -> str:
    try:
        return PROMPT_PATH.read_text(encoding="utf-8")
    except Exception:
        return "You are {assistant_name}, an AI assistant. Be concise and direct."


_CTRL_RE = re.compile(r"<ctrl\d+>", re.IGNORECASE)


def _clean_transcript(text: str) -> str:
    text = _CTRL_RE.sub("", text)
    text = re.sub(r"[\x00-\x08\x0b-\x1f]", "", text)
    return text.strip()


TOOL_DECLARATIONS = [
    {"name": "open_app", "description": "Opens any application on the computer.", "parameters": {"type": "OBJECT", "properties": {"app_name": {"type": "STRING"}}, "required": ["app_name"]}},
    {"name": "web_search", "description": "Searches the web.", "parameters": {"type": "OBJECT", "properties": {"query": {"type": "STRING"}}, "required": ["query"]}},
    {"name": "weather_report", "description": "Gets weather report.", "parameters": {"type": "OBJECT", "properties": {"city": {"type": "STRING"}}, "required": ["city"]}},
    {"name": "send_message", "description": "Sends a message via WhatsApp/Telegram.", "parameters": {"type": "OBJECT", "properties": {"receiver": {"type": "STRING"}, "message_text": {"type": "STRING"}, "platform": {"type": "STRING"}}, "required": ["receiver", "message_text", "platform"]}},
    {"name": "reminder", "description": "Sets a timed reminder.", "parameters": {"type": "OBJECT", "properties": {"date": {"type": "STRING"}, "time": {"type": "STRING"}, "message": {"type": "STRING"}}, "required": ["date", "time", "message"]}},
    {"name": "youtube_video", "description": "Controls YouTube.", "parameters": {"type": "OBJECT", "properties": {"action": {"type": "STRING"}, "query": {"type": "STRING"}}, "required": []}},
    {"name": "screen_process", "description": "Captures and analyzes screen or webcam.", "parameters": {"type": "OBJECT", "properties": {"angle": {"type": "STRING"}, "text": {"type": "STRING"}}, "required": ["text"]}},
    {"name": "computer_settings", "description": "Controls computer settings.", "parameters": {"type": "OBJECT", "properties": {"action": {"type": "STRING"}, "description": {"type": "STRING"}}, "required": []}},
    {"name": "browser_control", "description": "Controls web browser.", "parameters": {"type": "OBJECT", "properties": {"action": {"type": "STRING"}, "browser": {"type": "STRING"}, "url": {"type": "STRING"}, "query": {"type": "STRING"}}, "required": ["action"]}},
    {"name": "file_controller", "description": "Manages files and folders.", "parameters": {"type": "OBJECT", "properties": {"action": {"type": "STRING"}, "path": {"type": "STRING"}}, "required": ["action"]}},
    {"name": "desktop_control", "description": "Controls desktop wallpaper/organize.", "parameters": {"type": "OBJECT", "properties": {"action": {"type": "STRING"}, "path": {"type": "STRING"}}, "required": ["action"]}},
    {"name": "code_helper", "description": "Writes, edits, explains, runs code.", "parameters": {"type": "OBJECT", "properties": {"action": {"type": "STRING"}, "description": {"type": "STRING"}}, "required": ["action"]}},
    {"name": "dev_agent", "description": "Builds complete multi-file projects.", "parameters": {"type": "OBJECT", "properties": {"description": {"type": "STRING"}}, "required": ["description"]}},
    {"name": "agent_task", "description": "Executes complex multi-step tasks.", "parameters": {"type": "OBJECT", "properties": {"goal": {"type": "STRING"}, "priority": {"type": "STRING"}}, "required": ["goal"]}},
    {"name": "computer_control", "description": "Direct computer control.", "parameters": {"type": "OBJECT", "properties": {"action": {"type": "STRING"}, "text": {"type": "STRING"}}, "required": ["action"]}},
    {"name": "game_updater", "description": "Steam/Epic game updater.", "parameters": {"type": "OBJECT", "properties": {"action": {"type": "STRING"}, "platform": {"type": "STRING"}}, "required": []}},
    {"name": "flight_finder", "description": "Searches Google Flights.", "parameters": {"type": "OBJECT", "properties": {"origin": {"type": "STRING"}, "destination": {"type": "STRING"}, "date": {"type": "STRING"}}, "required": ["origin", "destination", "date"]}},
    {"name": "shutdown_jarvis", "description": "Shuts down the assistant.", "parameters": {"type": "OBJECT", "properties": {}}},
    {"name": "file_processor", "description": "Processes any uploaded file.", "parameters": {"type": "OBJECT", "properties": {"file_path": {"type": "STRING"}, "action": {"type": "STRING"}}, "required": []}},
    {"name": "save_memory", "description": "Save important personal facts about the user.", "parameters": {"type": "OBJECT", "properties": {"category": {"type": "STRING"}, "key": {"type": "STRING"}, "value": {"type": "STRING"}}, "required": ["category", "key", "value"]}},
]


class JarvisLive:
    def __init__(self, ui: JarvisUI):
        self.ui = ui
        self.session = None
        self.audio_in_queue = None
        self.out_queue = None
        self._loop = None
        self._is_speaking = False
        self._speaking_lock = threading.Lock()
        self.ui.on_text_command = self._on_text_command
        self._turn_done_event: asyncio.Event | None = None

    def _on_text_command(self, text: str):
        if not self._loop or not self.session:
            return
        asyncio.run_coroutine_threadsafe(
            self.session.send_client_content(turns={"parts": [{"text": text}]}, turn_complete=True), self._loop
        )

    def set_speaking(self, value: bool):
        with self._speaking_lock:
            self._is_speaking = value
        if value:
            self.ui.set_state("SPEAKING")
        elif not self.ui.muted:
            self.ui.set_state("LISTENING")

    def speak(self, text: str):
        if not self._loop or not self.session:
            return
        asyncio.run_coroutine_threadsafe(
            self.session.send_client_content(turns={"parts": [{"text": text}]}, turn_complete=True), self._loop
        )

    def speak_error(self, tool_name: str, error: str):
        short = str(error)[:120]
        self.ui.write_log(f"ERR: {tool_name} — {short}")

    def _build_config(self) -> types.LiveConnectConfig:
        from datetime import datetime
        memory = load_memory()
        mem_str = format_memory_for_prompt(memory)
        sys_prompt = _load_system_prompt()
        prefs = load_user_prefs()
        assistant_name = config.assistant_name
        user_name = prefs.get("user_name", "there")
        now = datetime.now()
        time_str = now.strftime("%A, %B %d, %Y — %I:%M %p")
        greeting = f"Your name is {assistant_name}. The user's name is {user_name}. Always address the user by their name.\n"
        parts = [f"[TIME]\n{time_str}\n", greeting]
        if mem_str:
            parts.append(mem_str)
        parts.append(sys_prompt)
        return types.LiveConnectConfig(
            response_modalities=["AUDIO"], output_audio_transcription={}, input_audio_transcription={},
            system_instruction="\n".join(parts),
            tools=[{"function_declarations": TOOL_DECLARATIONS}],
            session_resumption=types.SessionResumptionConfig(),
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Charon")
                )
            ),
        )

    async def _execute_tool(self, fc) -> types.FunctionResponse:
        name = fc.name
        args = dict(fc.args or {})
        self.ui.set_state("THINKING")
        if name == "save_memory":
            cat, key, val = args.get("category", "notes"), args.get("key", ""), args.get("value", "")
            if key and val:
                update_memory({cat: {key: {"value": val}}})
            if not self.ui.muted:
                self.ui.set_state("LISTENING")
            return types.FunctionResponse(id=fc.id, name=name, response={"result": "ok", "silent": True})
        loop = asyncio.get_event_loop()
        result = "Done."
        try:
            if name == "open_app":
                r = await loop.run_in_executor(None, lambda: open_app(parameters=args, response=None, player=self.ui))
            elif name == "weather_report":
                r = await loop.run_in_executor(None, lambda: weather_action(parameters=args, player=self.ui))
            elif name == "browser_control":
                r = await loop.run_in_executor(None, lambda: browser_control(parameters=args, player=self.ui))
            elif name == "file_controller":
                r = await loop.run_in_executor(None, lambda: file_controller(parameters=args, player=self.ui))
            elif name == "send_message":
                r = await loop.run_in_executor(None, lambda: send_message(parameters=args, response=None, player=self.ui, session_memory=None))
            elif name == "reminder":
                r = await loop.run_in_executor(None, lambda: reminder(parameters=args, response=None, player=self.ui))
            elif name == "youtube_video":
                r = await loop.run_in_executor(None, lambda: youtube_video(parameters=args, response=None, player=self.ui))
            elif name == "screen_process":
                threading.Thread(target=screen_process, kwargs={"parameters": args, "response": None, "player": self.ui, "session_memory": None}, daemon=True).start()
                result = "Vision activated."
            elif name == "computer_settings":
                r = await loop.run_in_executor(None, lambda: computer_settings(parameters=args, response=None, player=self.ui))
            elif name == "desktop_control":
                r = await loop.run_in_executor(None, lambda: desktop_control(parameters=args, player=self.ui))
            elif name == "code_helper":
                r = await loop.run_in_executor(None, lambda: code_helper(parameters=args, player=self.ui, speak=self.speak))
            elif name == "dev_agent":
                r = await loop.run_in_executor(None, lambda: dev_agent(parameters=args, player=self.ui, speak=self.speak))
            elif name == "agent_task":
                from agent.task_queue import get_queue, TaskPriority
                pm = {"low": TaskPriority.LOW, "normal": TaskPriority.NORMAL, "high": TaskPriority.HIGH}
                task_id = get_queue().submit(goal=args.get("goal", ""), priority=pm.get(args.get("priority", "normal").lower(), TaskPriority.NORMAL), speak=self.speak)
                result = f"Task started (ID: {task_id})."
            elif name == "web_search":
                r = await loop.run_in_executor(None, lambda: web_search_action(parameters=args, player=self.ui))
            elif name == "file_processor":
                if not args.get("file_path") and self.ui.current_file:
                    args["file_path"] = self.ui.current_file
                r = await loop.run_in_executor(None, lambda: file_processor(parameters=args, player=self.ui, speak=self.speak))
            elif name == "computer_control":
                r = await loop.run_in_executor(None, lambda: computer_control(parameters=args, player=self.ui))
            elif name == "game_updater":
                r = await loop.run_in_executor(None, lambda: game_updater(parameters=args, player=self.ui, speak=self.speak))
            elif name == "flight_finder":
                r = await loop.run_in_executor(None, lambda: flight_finder(parameters=args, player=self.ui))
            elif name == "shutdown_jarvis":
                self.ui.write_log("SYS: Shutdown requested.")
                threading.Thread(target=lambda: (time.sleep(1), os._exit(0)), daemon=True).start()
            else:
                result = f"Unknown tool: {name}"
            if 'r' in dir():
                result = r or "Done."
        except Exception as e:
            result = f"Tool '{name}' failed: {e}"
            traceback.print_exc()
        if not self.ui.muted:
            self.ui.set_state("LISTENING")
        return types.FunctionResponse(id=fc.id, name=name, response={"result": result})

    async def _send_realtime(self):
        while True:
            msg = await self.out_queue.get()
            await self.session.send_realtime_input(media=msg)

    async def _listen_audio(self):
        loop = asyncio.get_event_loop()
        def callback(indata, frames, time_info, status):
            with self._speaking_lock:
                speaking = self._is_speaking
            if not speaking and not self.ui.muted:
                loop.call_soon_threadsafe(self.out_queue.put_nowait, {"data": indata.tobytes(), "mime_type": "audio/pcm"})
        try:
            with sd.InputStream(samplerate=SEND_SAMPLE_RATE, channels=CHANNELS, dtype="int16", blocksize=CHUNK_SIZE, callback=callback):
                while True:
                    await asyncio.sleep(0.1)
        except Exception as e:
            raise

    async def _receive_audio(self):
        out_buf, in_buf = [], []
        try:
            while True:
                async for response in self.session.receive():
                    if response.data:
                        if self._turn_done_event and self._turn_done_event.is_set():
                            self._turn_done_event.clear()
                        self.audio_in_queue.put_nowait(response.data)
                    if response.server_content:
                        sc = response.server_content
                        if sc.output_transcription and sc.output_transcription.text:
                            t = _clean_transcript(sc.output_transcription.text)
                            if t: out_buf.append(t)
                        if sc.input_transcription and sc.input_transcription.text:
                            t = _clean_transcript(sc.input_transcription.text)
                            if t: in_buf.append(t)
                        if sc.turn_complete:
                            if self._turn_done_event: self._turn_done_event.set()
                            fi = " ".join(in_buf).strip()
                            if fi: self.ui.write_log(f"You: {fi}")
                            in_buf = []
                            fo = " ".join(out_buf).strip()
                            if fo: self.ui.write_log(f"{config.assistant_name}: {fo}")
                            out_buf = []
                    if response.tool_call:
                        fns = []
                        for fc in response.tool_call.function_calls:
                            fns.append(await self._execute_tool(fc))
                        await self.session.send_tool_response(function_responses=fns)
        except Exception as e:
            raise

    async def _play_audio(self):
        stream = sd.RawOutputStream(samplerate=RECEIVE_SAMPLE_RATE, channels=CHANNELS, dtype="int16", blocksize=CHUNK_SIZE)
        stream.start()
        try:
            while True:
                try:
                    chunk = await asyncio.wait_for(self.audio_in_queue.get(), timeout=0.1)
                except asyncio.TimeoutError:
                    if self._turn_done_event and self._turn_done_event.is_set() and self.audio_in_queue.empty():
                        self.set_speaking(False)
                        self._turn_done_event.clear()
                    continue
                self.set_speaking(True)
                await asyncio.to_thread(stream.write, chunk)
        except Exception:
            raise
        finally:
            self.set_speaking(False)
            stream.stop(); stream.close()

    async def run(self):
        client = genai.Client(api_key=_get_api_key(), http_options={"api_version": "v1beta"})
        while True:
            try:
                self.ui.set_state("THINKING")
                live_config = self._build_config()
                async with client.aio.live.connect(model=LIVE_MODEL, config=live_config) as session, asyncio.TaskGroup() as tg:
                    self.session = session
                    self._loop = asyncio.get_event_loop()
                    self.audio_in_queue = asyncio.Queue()
                    self.out_queue = asyncio.Queue(maxsize=10)
                    self._turn_done_event = asyncio.Event()
                    self.ui.set_state("LISTENING")
                    self.ui.write_log(f"SYS: {config.assistant_name} online.")
                    tg.create_task(self._send_realtime())
                    tg.create_task(self._listen_audio())
                    tg.create_task(self._receive_audio())
                    tg.create_task(self._play_audio())
            except Exception as e:
                traceback.print_exc()
            self.set_speaking(False)
            self.ui.set_state("THINKING")
            await asyncio.sleep(3)


class AppController:
    def __init__(self):
        self._app = QApplication.instance() or QApplication(sys.argv)
        self._app.setStyle("Fusion")
        self._app.setApplicationName(config.assistant_name)
        self._app.setApplicationVersion("1.0.0")
        self._main_window = None
        self._ui = None

    def run(self):
        try:
            self._check_first_run()
            self._check_subscription()
            self._show_main()
            sys.exit(self._app.exec())
        except Exception as e:
            print(f"Fatal error: {e}")
            traceback.print_exc()
            sys.exit(1)

    def _check_first_run(self):
        prefs = load_user_prefs()
        if not prefs.get("setup_complete"):
            wizard = SetupWizard()
            if wizard.exec() == QDialog.DialogCode.Accepted:
                pass

    def _check_subscription(self):
        if subscription.get_license_status() == SubscriptionStatus.NONE:
            subscription.start_trial()

    def _show_main(self):
        face_path = str(BASE_DIR / "face.png") if (BASE_DIR / "face.png").exists() else ""
        self._ui = JarvisUI(face_path)
        self._main_window = self._ui._win
        self._setup_menu()
        self._start_ai()

    def _setup_menu(self):
        mb = self._main_window.menuBar()
        mb.setStyleSheet(f"""
            QMenuBar {{ background: {C.DARK}; color: {C.TEXT_MED}; border-bottom: 1px solid {C.BORDER}; padding: 2px; }}
            QMenuBar::item:selected {{ background: {C.PRI_GHO}; color: {C.PRI}; }}
            QMenu {{ background: {C.PANEL}; color: {C.TEXT}; border: 1px solid {C.BORDER}; }}
            QMenu::item:selected {{ background: {C.PRI_GHO}; color: {C.PRI}; }}
        """)
        fm = mb.addMenu("File")
        sa = QAction("Settings", self._main_window)
        sa.triggered.connect(lambda: SettingsDialog(self._main_window).exec())
        fm.addAction(sa)
        fm.addSeparator()
        qa = QAction("Quit", self._main_window)
        qa.triggered.connect(lambda: (QApplication.instance().quit(), os._exit(0)))
        fm.addAction(qa)
        am = mb.addMenu("Account")
        if account.is_logged_in():
            ue = account.get_current_user()
            pa = QAction(f"Signed in as {ue}", self._main_window)
            pa.setEnabled(False)
            am.addAction(pa)
            am.addSeparator()
            la = QAction("Sign Out", self._main_window)
            la.triggered.connect(lambda: (account.logout(), QMessageBox.information(self._main_window, "", "Signed out.")))
            am.addAction(la)
        else:
            la = QAction("Sign In / Create Account", self._main_window)
            la.triggered.connect(lambda: LoginDialog(self._main_window).exec())
            am.addAction(la)
        lm = mb.addMenu("License")
        db = QAction("Trial & License Dashboard", self._main_window)
        db.triggered.connect(lambda: TrialLicenseDashboard(self._main_window).exec())
        lm.addAction(db)
        sub = QAction("Subscribe / Purchase", self._main_window)
        sub.triggered.connect(lambda: PurchaseDialog(self._main_window).exec())
        lm.addAction(sub)
        lm.addSeparator()
        st = QAction("Subscription Status", self._main_window)
        st.setEnabled(False)
        st.setText(f"{config.assistant_name}: {subscription.get_status_display()}")
        lm.addAction(st)
        tm = mb.addMenu("Tools")
        mm = QAction("Maps & Location", self._main_window)
        mm.triggered.connect(self._open_maps)
        tm.addAction(mm)
        cw = QAction("Coding Workspace", self._main_window)
        cw.triggered.connect(self._open_coding)
        tm.addAction(cw)
        hm = mb.addMenu("Help")
        aa = QAction(f"About {config.assistant_name}", self._main_window)
        aa.triggered.connect(lambda: QMessageBox.about(self._main_window, config.assistant_name, f"{config.assistant_name} v1.0.0\nProfessional AI Desktop Assistant\nPowered by Gemini AI"))
        hm.addAction(aa)

    def _open_maps(self):
        from PyQt6.QtWidgets import QDialog, QVBoxLayout
        dlg = QDialog(self._main_window)
        dlg.setWindowTitle(f"Maps & Location — {config.assistant_name}")
        dlg.setMinimumSize(900, 600)
        dlg.setStyleSheet(f"background: {C.BG};")
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(MapWidget())
        dlg.exec()

    def _open_coding(self):
        from PyQt6.QtWidgets import QDialog, QVBoxLayout
        dlg = QDialog(self._main_window)
        dlg.setWindowTitle(f"Coding Workspace — {config.assistant_name}")
        dlg.setMinimumSize(1000, 650)
        dlg.setStyleSheet(f"background: {C.BG};")
        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(CodingWorkspace())
        dlg.exec()

    def _start_ai(self):
        def runner():
            self._ui.wait_for_api_key()
            try:
                jarvis = JarvisLive(self._ui)
                asyncio.run(jarvis.run())
            except KeyboardInterrupt:
                pass
        threading.Thread(target=runner, daemon=True).start()


def main():
    controller = AppController()
    controller.run()


if __name__ == "__main__":
    main()
