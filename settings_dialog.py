from __future__ import annotations

import json
import sys
import shutil
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFont, QColor
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QWidget, QComboBox, QStackedWidget, QFrame, QSlider,
    QCheckBox, QLineEdit, QScrollArea, QFileDialog, QMessageBox,
    QGroupBox, QRadioButton, QButtonGroup, QListWidget,
    QListWidgetItem, QSizePolicy, QSpinBox,
)

from subscription_manager import subscription
from app_config import config


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR = _base_dir()
CONFIG_DIR = BASE_DIR / "config"
USER_CONFIG_FILE = CONFIG_DIR / "user_prefs.json"
DATA_DIR = BASE_DIR / "data"


class C:
    BG = "#00060a"; PANEL = "#010d14"; PANEL2 = "#010f18"
    BORDER = "#0d3347"; BORDER_B = "#1a5c7a"
    PRI = "#00d4ff"; PRI_DIM = "#007a99"; PRI_GHO = "#001f2e"
    ACC = "#ff6b00"; ACC2 = "#ffcc00"; GREEN = "#00ff88"
    RED = "#ff3355"; TEXT = "#8ffcff"; TEXT_DIM = "#3a8a9a"
    TEXT_MED = "#5ab8cc"; WHITE = "#d8f8ff"; DARK = "#000d14"


def _load_prefs() -> dict:
    if USER_CONFIG_FILE.exists():
        try:
            return json.loads(USER_CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _save_prefs(data: dict):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    prefs = _load_prefs()
    prefs.update(data)
    USER_CONFIG_FILE.write_text(json.dumps(prefs, indent=2), encoding="utf-8")


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(config.format("Settings — {assistant_name} AI"))
        self.setModal(True)
        self.setMinimumSize(780, 540)
        self.setStyleSheet(f"background: {C.BG}; color: {C.TEXT};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel("Settings")
        header.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {C.PRI}; background: {C.DARK}; padding: 16px 20px; border-bottom: 1px solid {C.BORDER};")
        layout.addWidget(header)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self._nav_list = QListWidget()
        self._nav_list.setFixedWidth(180)
        self._nav_list.setFont(QFont("Courier New", 9))
        self._nav_list.setStyleSheet(f"""
            QListWidget {{
                background: {C.PANEL}; border: none; border-right: 1px solid {C.BORDER};
                padding: 8px; outline: none;
            }}
            QListWidget::item {{
                color: {C.TEXT_MED}; padding: 10px 12px; border-radius: 4px;
            }}
            QListWidget::item:selected {{
                background: {C.PRI_GHO}; color: {C.PRI}; border: 1px solid {C.PRI_DIM};
            }}
            QListWidget::item:hover {{
                background: #001a28; color: {C.TEXT};
            }}
        """)
        body.addWidget(self._nav_list)

        self._content_stack = QStackedWidget()
        self._content_stack.setStyleSheet(f"background: {C.BG};")
        body.addWidget(self._content_stack, stretch=1)
        layout.addLayout(body)

        self._build_general_page()
        self._build_appearance_page()
        self._build_ai_page()
        self._build_voice_page()
        self._build_language_page()
        self._build_maps_page()
        self._build_notifications_page()
        self._build_subscription_page()
        self._build_privacy_page()
        self._build_updates_page()
        self._build_storage_page()

        self._nav_list.currentRowChanged.connect(self._content_stack.setCurrentIndex)
        self._nav_list.setCurrentRow(0)

    def _add_nav_item(self, text: str):
        self._nav_list.addItem(QListWidgetItem(text))

    def _make_page(self) -> tuple[QWidget, QVBoxLayout]:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"background: {C.BG}; border: none;")
        page = QWidget()
        page.setStyleSheet(f"background: {C.BG};")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        scroll.setWidget(page)
        return scroll, layout

    def _section_title(self, text: str) -> QLabel:
        l = QLabel(text)
        l.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        l.setStyleSheet(f"color: {C.TEXT}; background: transparent; border: none;")
        return l

    def _group_box(self, title: str) -> tuple[QGroupBox, QVBoxLayout]:
        g = QGroupBox(title)
        g.setFont(QFont("Courier New", 9, QFont.Weight.Bold))
        g.setStyleSheet(f"""
            QGroupBox {{
                color: {C.PRI}; border: 1px solid {C.BORDER}; border-radius: 6px;
                margin-top: 12px; padding: 16px 12px 12px 12px;
                background: {C.PANEL};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin; subcontrol-position: top left;
                padding: 2px 10px; color: {C.PRI};
            }}
        """)
        lay = QVBoxLayout(g)
        lay.setSpacing(8)
        return g, lay

    def _combo(self, items: list[str]) -> QComboBox:
        c = QComboBox()
        c.addItems(items)
        c.setFont(QFont("Courier New", 9))
        c.setFixedHeight(32)
        c.setStyleSheet(f"""
            QComboBox {{
                background: {C.PANEL2}; color: {C.WHITE};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 4px 8px;
            }}
            QComboBox::drop-down {{ border: none; width: 24px; }}
            QComboBox QAbstractItemView {{
                background: {C.PANEL2}; color: {C.TEXT};
                border: 1px solid {C.BORDER}; selection-background-color: {C.PRI_GHO};
            }}
        """)
        return c

    def _btn_style(self, color=None):
        c = color or C.PRI
        return f"""
            QPushButton {{
                background: transparent; color: {c};
                border: 1px solid {c}55; border-radius: 4px; padding: 8px 16px;
                font-family: 'Courier New'; font-size: 9px;
            }}
            QPushButton:hover {{ background: {c}22; }}
        """

    def _line_edit(self, placeholder: str = "") -> QLineEdit:
        le = QLineEdit()
        le.setPlaceholderText(placeholder)
        le.setFont(QFont("Courier New", 9))
        le.setStyleSheet(f"""
            QLineEdit {{
                background: {C.PANEL2}; color: {C.WHITE};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 6px 10px;
            }}
        """)
        return le

    # ── General ──
    def _build_general_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("General")
        prefs = _load_prefs()
        layout.addWidget(self._section_title("General Settings"))

        g, gl = self._group_box("Profile")
        hl = QHBoxLayout()
        hl.addWidget(QLabel("Your name:"))
        self._user_name = self._line_edit("Enter your name")
        self._user_name.setText(prefs.get("user_name", ""))
        hl.addWidget(self._user_name, stretch=1)
        gl.addLayout(hl)

        hl2 = QHBoxLayout()
        hl2.addWidget(QLabel("Assistant name:"))
        self._assistant_name = self._line_edit("Enter assistant name")
        self._assistant_name.setText(prefs.get("assistant_name", config.assistant_name))
        hl2.addWidget(self._assistant_name, stretch=1)
        gl.addLayout(hl2)

        avatar_row = QHBoxLayout()
        avatar_row.addWidget(QLabel("Profile picture:"))
        avatar_btn = QPushButton("Choose Image")
        avatar_btn.setStyleSheet(self._btn_style())
        avatar_btn.clicked.connect(self._choose_avatar)
        avatar_row.addWidget(avatar_btn)
        avatar_row.addStretch()
        gl.addLayout(avatar_row)

        region_row = QHBoxLayout()
        region_row.addWidget(QLabel("Region:"))
        self._region = self._combo(["North America", "Europe", "Asia", "Middle East", "South America", "Africa", "Oceania", "Global"])
        region_row.addWidget(self._region, stretch=1)
        gl.addLayout(region_row)

        tz_row = QHBoxLayout()
        tz_row.addWidget(QLabel("Time zone:"))
        self._tz = self._combo(["UTC-12", "UTC-11", "UTC-8 (PST)", "UTC-5 (EST)", "UTC+0 (GMT)", "UTC+1 (CET)", "UTC+3 (MSK)", "UTC+5 (PKT)", "UTC+5:30 (IST)", "UTC+8 (CST)", "UTC+9 (JST)"])
        tz_row.addWidget(self._tz, stretch=1)
        gl.addLayout(tz_row)

        layout.addWidget(g)

        g2, gl2 = self._group_box("Startup & Behavior")
        self._startup_check = QCheckBox(config.format("Launch {assistant_name} AI on system startup"))
        self._startup_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._startup_check.setChecked(prefs.get("startup", False))
        gl2.addWidget(self._startup_check)

        self._minimize_check = QCheckBox("Minimize to system tray")
        self._minimize_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._minimize_check.setChecked(prefs.get("minimize_tray", True))
        gl2.addWidget(self._minimize_check)

        self._notif_check = QCheckBox("Enable desktop notifications")
        self._notif_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._notif_check.setChecked(prefs.get("notifications", True))
        gl2.addWidget(self._notif_check)

        self._trial_reminder_check = QCheckBox("Trial expiration reminders")
        self._trial_reminder_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._trial_reminder_check.setChecked(True)
        gl2.addWidget(self._trial_reminder_check)
        layout.addWidget(g2)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    def _choose_avatar(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choose Profile Picture", "", "Images (*.png *.jpg *.jpeg)")
        if path:
            _save_prefs({"avatar": path})

    # ── Appearance ──
    def _build_appearance_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("Appearance")
        prefs = _load_prefs()
        layout.addWidget(self._section_title("Appearance"))

        g, gl = self._group_box("Theme")
        self._theme_group = QButtonGroup(self)
        theme_map = {"dark": "Dark", "light": "Light", "system": "System"}
        current_theme = prefs.get("theme", "dark")
        for t_id, t_label in theme_map.items():
            rb = QRadioButton(t_label)
            rb.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
            self._theme_group.addButton(rb)
            gl.addWidget(rb)
            if t_id == current_theme:
                rb.setChecked(True)
        layout.addWidget(g)

        g2, gl2 = self._group_box("Accent Color")
        accent_row = QHBoxLayout()
        accent_row.setSpacing(8)
        current_accent = prefs.get("accent", "#00d4ff")
        for color, name in [("#00d4ff", "Cyan"), ("#ff6b00", "Orange"), ("#ffcc00", "Gold"),
                             ("#00ff88", "Green"), ("#ff3355", "Red"), ("#8888ff", "Purple")]:
            btn = QPushButton()
            btn.setFixedSize(32, 32)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {color}; border-radius: 16px; border: 2px solid {C.PANEL};
                }}
                QPushButton:hover {{ border: 2px solid {C.WHITE}; }}
                QPushButton[selected="true"] {{ border: 2px solid white; }}
            """)
            btn.setToolTip(name)
            if color == current_accent:
                btn.setProperty("selected", True)
            accent_row.addWidget(btn)
        accent_row.addStretch()
        gl2.addLayout(accent_row)
        layout.addWidget(g2)

        g3, gl3 = self._group_box("Font")
        font_row = QHBoxLayout()
        font_row.addWidget(QLabel("Message font size:"))
        self._font_slider = QSlider(Qt.Orientation.Horizontal)
        self._font_slider.setRange(10, 24)
        self._font_slider.setValue(prefs.get("font_size", 14))
        self._font_slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                background: {C.BORDER}; height: 4px; border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {C.PRI}; width: 14px; height: 14px;
                margin: -5px 0; border-radius: 7px;
            }}
        """)
        font_row.addWidget(self._font_slider, stretch=1)
        gl3.addLayout(font_row)

        anim_check = QCheckBox("Enable animations")
        anim_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        anim_check.setChecked(prefs.get("animations", True))
        gl3.addWidget(anim_check)
        layout.addWidget(g3)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    # ── AI ──
    def _build_ai_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("AI")
        prefs = _load_prefs()
        layout.addWidget(self._section_title("AI Settings"))

        g, gl = self._group_box("Model")
        gl.addWidget(QLabel("AI model:"))
        self._model_combo = self._combo(["Gemini 2.5 Flash", "Gemini 2.5 Pro", "Gemini 2.0 Flash"])
        self._model_combo.setCurrentText(prefs.get("ai_model", "Gemini 2.5 Flash"))
        layout.addWidget(g)

        g2, gl2 = self._group_box("Creativity")
        gl2.addWidget(QLabel("Response creativity:"))
        self._creativity_slider = QSlider(Qt.Orientation.Horizontal)
        self._creativity_slider.setRange(0, 100)
        self._creativity_slider.setValue(prefs.get("creativity", 70))
        self._creativity_slider.setStyleSheet(self._font_slider.styleSheet())
        gl2.addWidget(self._creativity_slider)
        layout.addWidget(g2)

        g3, gl3 = self._group_box("Response Style")
        self._style_group = QButtonGroup(self)
        styles = {"balanced": "Balanced", "concise": "Concise", "detailed": "Detailed", "creative": "Creative"}
        current_style = prefs.get("response_style", "balanced")
        for s_id, s_label in styles.items():
            rb = QRadioButton(s_label)
            rb.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
            self._style_group.addButton(rb)
            gl3.addWidget(rb)
            if s_id == current_style:
                rb.setChecked(True)
        layout.addWidget(g3)

        g4, gl4 = self._group_box("Memory")
        self._memory_check = QCheckBox("Enable AI memory (remembers user preferences)")
        self._memory_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._memory_check.setChecked(prefs.get("memory_enabled", True))
        gl4.addWidget(self._memory_check)

        clear_mem = QPushButton("Clear Memory")
        clear_mem.setStyleSheet(self._btn_style(C.ACC))
        clear_mem.clicked.connect(self._clear_memory)
        gl4.addWidget(clear_mem)
        layout.addWidget(g4)

        g5, gl5 = self._group_box("Custom Instructions")
        self._custom_instructions = QLineEdit()
        self._custom_instructions.setPlaceholderText("Extra instructions for the AI...")
        self._custom_instructions.setText(prefs.get("custom_instructions", ""))
        self._custom_instructions.setStyleSheet(self._line_edit().styleSheet())
        gl5.addWidget(self._custom_instructions)
        layout.addWidget(g5)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    def _clear_memory(self):
        r = QMessageBox.question(self, "Clear Memory", "Delete all saved AI memory?")
        if r == QMessageBox.StandardButton.Yes:
            from memory.memory_manager import MEMORY_FILE
            if MEMORY_FILE.exists():
                MEMORY_FILE.unlink()
            QMessageBox.information(self, "Done", "Memory cleared.")

    # ── Voice ──
    def _build_voice_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("Voice")
        prefs = _load_prefs()
        layout.addWidget(self._section_title("Voice Settings"))

        g, gl = self._group_box("Voice Selection")
        self._voice_combo = self._combo(["Charon (Default)", "Female Voice 1", "Female Voice 2", "Male Voice 1", "Male Voice 2"])
        self._voice_combo.setCurrentText(prefs.get("voice", "Charon (Default)"))
        gl.addWidget(QLabel("Assistant voice:"))
        gl.addWidget(self._voice_combo)

        speed_row = QHBoxLayout()
        speed_row.addWidget(QLabel("Speech speed:"))
        self._speed_slider = QSlider(Qt.Orientation.Horizontal)
        self._speed_slider.setRange(50, 200)
        self._speed_slider.setValue(prefs.get("speech_speed", 100))
        self._speed_slider.setStyleSheet(self._font_slider.styleSheet())
        speed_row.addWidget(self._speed_slider, stretch=1)
        gl.addLayout(speed_row)

        vol_row = QHBoxLayout()
        vol_row.addWidget(QLabel("Volume:"))
        self._vol_slider = QSlider(Qt.Orientation.Horizontal)
        self._vol_slider.setRange(0, 100)
        self._vol_slider.setValue(prefs.get("voice_volume", 80))
        self._vol_slider.setStyleSheet(self._font_slider.styleSheet())
        vol_row.addWidget(self._vol_slider, stretch=1)
        gl.addLayout(vol_row)

        test_btn = QPushButton("Test Voice")
        test_btn.setStyleSheet(self._btn_style())
        gl.addWidget(test_btn)
        layout.addWidget(g)

        g2, gl2 = self._group_box("Wake Word")
        self._wake_word_check = QCheckBox("Enable wake word detection")
        self._wake_word_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._wake_word_check.setChecked(prefs.get("wake_word_enabled", False))
        gl2.addWidget(self._wake_word_check)
        wake_layout = QHBoxLayout()
        wake_layout.addWidget(QLabel("Wake word:"))
        self._wake_word_input = self._line_edit(config.format("Hey {assistant_name}"))
        self._wake_word_input.setText(prefs.get("wake_word", config.format("Hey {assistant_name}")))
        wake_layout.addWidget(self._wake_word_input, stretch=1)
        gl2.addLayout(wake_layout)
        layout.addWidget(g2)

        g3, gl3 = self._group_box("Microphone")
        self._mic_combo = self._combo(["Default Microphone"])
        gl3.addWidget(QLabel("Input device:"))
        gl3.addWidget(self._mic_combo)

        self._speaker_combo = self._combo(["Default Speaker"])
        gl3.addWidget(QLabel("Output device:"))
        gl3.addWidget(self._speaker_combo)

        self._ptt_check = QCheckBox("Push-to-talk mode")
        self._ptt_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._ptt_check.setChecked(prefs.get("push_to_talk", False))
        gl3.addWidget(self._ptt_check)
        layout.addWidget(g3)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    # ── Language ──
    def _build_language_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("Language")
        prefs = _load_prefs()
        layout.addWidget(self._section_title("Language Settings"))

        g, gl = self._group_box("Display Language")
        self._display_lang = self._combo(["English", "Urdu", "Hindi", "Arabic", "French", "Spanish", "German", "Turkish", "Chinese", "Japanese"])
        self._display_lang.setCurrentText(prefs.get("display_language", "English"))
        gl.addWidget(self._display_lang)
        layout.addWidget(g)

        g2, gl2 = self._group_box("AI Response Language")
        self._ai_lang = self._combo(["Automatic", "English", "Urdu", "Hindi", "Arabic", "French", "Spanish", "German", "Turkish", "Chinese", "Japanese"])
        self._ai_lang.setCurrentText(prefs.get("ai_language", "Automatic"))
        gl2.addWidget(QLabel("Prefer AI responses in:"))
        gl2.addWidget(self._ai_lang)
        layout.addWidget(g2)

        g3, gl3 = self._group_box("Region & Units")
        self._units_combo = self._combo(["Metric", "Imperial", "Automatic"])
        self._units_combo.setCurrentText(prefs.get("units", "Automatic"))
        gl3.addWidget(QLabel("Distance units:"))
        gl3.addWidget(self._units_combo)

        self._temp_combo = self._combo(["Celsius", "Fahrenheit", "Automatic"])
        self._temp_combo.setCurrentText(prefs.get("temperature_unit", "Automatic"))
        gl3.addWidget(QLabel("Temperature:"))
        gl3.addWidget(self._temp_combo)
        layout.addWidget(g3)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    # ── Maps ──
    def _build_maps_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("Maps")
        prefs = _load_prefs()
        layout.addWidget(self._section_title("Maps Settings"))

        g, gl = self._group_box("Default Map Provider")
        self._map_provider = self._combo(["OpenStreetMap", "Satellite"])
        self._map_provider.setCurrentText(prefs.get("map_provider", "OpenStreetMap"))
        gl.addWidget(self._map_provider)
        layout.addWidget(g)

        g2, gl2 = self._group_box("Home Location")
        hl1 = QHBoxLayout()
        hl1.addWidget(QLabel("Home address:"))
        self._home_address = self._line_edit("Enter your home address")
        self._home_address.setText(prefs.get("home_address", ""))
        hl1.addWidget(self._home_address, stretch=1)
        gl2.addLayout(hl1)
        hl2 = QHBoxLayout()
        hl2.addWidget(QLabel("Home lat:"))
        self._home_lat = self._line_edit("Latitude")
        self._home_lat.setText(str(prefs.get("home_lat", "")))
        hl2.addWidget(self._home_lat)
        hl2.addWidget(QLabel("lng:"))
        self._home_lng = self._line_edit("Longitude")
        self._home_lng.setText(str(prefs.get("home_lng", "")))
        hl2.addWidget(self._home_lng)
        gl2.addLayout(hl2)
        layout.addWidget(g2)

        g3, gl3 = self._group_box("Permissions")
        self._map_permission = QCheckBox("Allow location services")
        self._map_permission.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._map_permission.setChecked(prefs.get("location_services", True))
        gl3.addWidget(self._map_permission)

        self._map_history = QCheckBox("Save search history")
        self._map_history.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._map_history.setChecked(prefs.get("map_history", True))
        gl3.addWidget(self._map_history)
        layout.addWidget(g3)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    # ── Notifications ──
    def _build_notifications_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("Notifications")
        prefs = _load_prefs()
        layout.addWidget(self._section_title("Notification Settings"))

        g, gl = self._group_box("Desktop Notifications")
        self._desktop_notif = QCheckBox("Enable desktop notifications")
        self._desktop_notif.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._desktop_notif.setChecked(prefs.get("desktop_notifications", True))
        gl.addWidget(self._desktop_notif)

        self._sound_notif = QCheckBox("Notification sounds")
        self._sound_notif.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._sound_notif.setChecked(prefs.get("notification_sounds", True))
        gl.addWidget(self._sound_notif)
        layout.addWidget(g)

        g2, gl2 = self._group_box("Events")
        events = [
            ("reminder_alerts", "Reminder alerts"),
            ("trial_reminders", "Trial expiration reminders"),
            ("update_notifications", "Update notifications"),
            ("subscription_alerts", "Subscription alerts"),
            ("message_alerts", "Message notifications"),
        ]
        for key, label in events:
            cb = QCheckBox(label)
            cb.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
            cb.setChecked(prefs.get(key, True))
            setattr(self, f"_{key}", cb)
            gl2.addWidget(cb)
        layout.addWidget(g2)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    # ── Subscription ──
    def _build_subscription_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("Subscription")

        status_info = subscription.get_status_display()
        trial_info = subscription.get_trial_info()
        lic = subscription.get_license_details()

        layout.addWidget(self._section_title("Subscription"))

        # Status card
        status_card = QWidget()
        status_card.setStyleSheet(f"background: {C.PANEL}; border: 1px solid {C.PRI_DIM}; border-radius: 8px;")
        sl = QHBoxLayout(status_card)
        sl.setContentsMargins(16, 12, 16, 12)

        if trial_info["active"]:
            status_icon, status_color, status_text = "◈", C.GREEN, f"Free Trial — {trial_info['remaining_days']} day{'s' if trial_info['remaining_days'] != 1 else ''} remaining"
        elif lic["status"] == "active":
            status_icon, status_color, status_text = "●", C.PRI, f"Active — {lic['plan'].title()}"
        elif lic["status"] == "cancelled":
            status_icon, status_color, status_text = "●", C.ACC, "Cancelled"
        elif lic["status"] == "expired":
            status_icon, status_color, status_text = "○", C.RED, "Expired — Renew to continue"
        else:
            status_icon, status_color, status_text = "○", C.TEXT_DIM, "No active subscription"

        icon_lbl = QLabel(status_icon)
        icon_lbl.setFont(QFont("Courier New", 24))
        icon_lbl.setStyleSheet(f"color: {status_color}; background: transparent;")
        sl.addWidget(icon_lbl)

        info_col = QVBoxLayout()
        info_col.setSpacing(2)
        info_lbl = QLabel(status_text)
        info_lbl.setFont(QFont("Courier New", 11, QFont.Weight.Bold))
        info_lbl.setStyleSheet(f"color: {status_color}; background: transparent;")
        info_col.addWidget(info_lbl)

        sub_lbl = QLabel("Your subscription status")
        sub_lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; font-size: 9px;")
        info_col.addWidget(sub_lbl)
        sl.addLayout(info_col, stretch=1)

        manage_btn = QPushButton("Manage")
        manage_btn.setStyleSheet(self._btn_style())
        manage_btn.clicked.connect(self._open_dashboard)
        sl.addWidget(manage_btn)

        layout.addWidget(status_card)

        # Plan cards
        layout.addWidget(self._section_title("Available Plans"))
        plans_row = QHBoxLayout()
        plans_row.setSpacing(10)

        plans = subscription.get_plans()
        for plan_id, plan in plans.items():
            card = self._plan_card(plan_id, plan)
            plans_row.addWidget(card)

        layout.addLayout(plans_row)

        # License details if active
        if lic.get("key"):
            g, gl = self._group_box("License Details")
            for k, v in [("Key", lic["key"][:20] + "..."),
                         ("Plan", lic["plan"].title()),
                         ("Billing", lic["billing"].title()),
                         ("Expires", lic["expires_at"][:10] if lic["expires_at"] else "—"),
                         ("Auto-Renew", "Enabled" if lic.get("auto_renew") else "Disabled")]:
                r = QHBoxLayout()
                r.addWidget(QLabel(k), stretch=1)
                r.addWidget(QLabel(str(v)))
                gl.addLayout(r)
            layout.addWidget(g)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    def _open_dashboard(self):
        from trial_license_dashboard import TrialLicenseDashboard
        TrialLicenseDashboard(self).exec()

    def _plan_card(self, plan_id: str, plan: dict) -> QWidget:
        card = QWidget()
        card.setMinimumWidth(180)
        card.setStyleSheet(f"background: {C.PANEL}; border: 1px solid {C.BORDER}; border-radius: 8px;")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(6)

        name = QLabel(plan["name"])
        name.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        name.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        cl.addWidget(name)

        desc = QLabel(plan["description"])
        desc.setWordWrap(True)
        desc.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; font-size: 9px;")
        cl.addWidget(desc)

        price = QLabel(f"${plan['price_monthly']:.2f}/mo")
        price.setFont(QFont("Courier New", 16, QFont.Weight.Bold))
        price.setStyleSheet(f"color: {C.WHITE}; background: transparent;")
        cl.addWidget(price)

        yearly = QLabel(f"${plan['price_yearly']:.2f}/year")
        yearly.setStyleSheet(f"color: {C.TEXT_MED}; background: transparent; font-size: 9px;")
        cl.addWidget(yearly)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER};")
        cl.addWidget(sep)

        for feature in plan["features"]:
            fl = QLabel(f"✓  {feature}")
            fl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; font-size: 8px;")
            cl.addWidget(fl)

        cl.addStretch()

        btn = QPushButton("Subscribe")
        btn.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI}; color: #001218; border: none;
                border-radius: 4px; padding: 8px; font-family: 'Courier New';
                font-size: 9px; font-weight: bold;
            }}
            QPushButton:hover {{ background: {C.ACC2}; }}
        """)
        btn.clicked.connect(lambda checked, pid=plan_id: self._subscribe(pid))
        cl.addWidget(btn)
        return card

    def _subscribe(self, plan_id: str):
        from purchase_dialog import PurchaseDialog
        dlg = PurchaseDialog(self)
        if dlg.exec():
            pass

    # ── Privacy ──
    def _build_privacy_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("Privacy")
        prefs = _load_prefs()
        layout.addWidget(self._section_title("Privacy & Security"))

        g, gl = self._group_box("Data Collection")
        self._analytics_check = QCheckBox(config.format("Share anonymous usage data to improve {assistant_name}"))
        self._analytics_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._analytics_check.setChecked(prefs.get("analytics", False))
        gl.addWidget(self._analytics_check)

        self._crash_check = QCheckBox("Automatically send crash reports")
        self._crash_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._crash_check.setChecked(prefs.get("crash_reports", True))
        gl.addWidget(self._crash_check)
        layout.addWidget(g)

        g2, gl2 = self._group_box("Account & Security")
        change_pw = QPushButton("Change Password")
        change_pw.setStyleSheet(self._btn_style())
        change_pw.clicked.connect(self._change_password)
        gl2.addWidget(change_pw)

        two_fa = QCheckBox("Enable two-factor authentication")
        two_fa.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        two_fa.setChecked(False)
        gl2.addWidget(two_fa)

        session_btn = QPushButton("Manage Sessions")
        session_btn.setStyleSheet(self._btn_style())
        gl2.addWidget(session_btn)
        layout.addWidget(g2)

        g3, gl3 = self._group_box("Data Export")
        export_btn = QPushButton("Export My Data")
        export_btn.setStyleSheet(self._btn_style())
        export_btn.clicked.connect(self._export_data)
        gl3.addWidget(export_btn)

        delete_btn = QPushButton("Delete Account & All Data")
        delete_btn.setStyleSheet(self._btn_style(C.RED))
        delete_btn.clicked.connect(self._delete_account)
        gl3.addWidget(delete_btn)
        layout.addWidget(g3)

        g4, gl4 = self._group_box("Encryption")
        gl4.addWidget(QLabel("All communications are encrypted using TLS 1.3."))
        gl4.addWidget(QLabel("Local data is stored securely on your device."))
        layout.addWidget(g4)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    def _change_password(self):
        from account_manager import account
        if not account.is_logged_in():
            QMessageBox.warning(self, "Not Logged In", "Please sign in first.")
            return
        email = account.get_current_user()
        old_pw, ok1 = QLineEdit.getText(self, "Change Password", "Current password:", echo=QLineEdit.EchoMode.Password)
        if not ok1:
            return
        new_pw, ok2 = QLineEdit.getText(self, "Change Password", "New password (min 6 chars):", echo=QLineEdit.EchoMode.Password)
        if ok2 and new_pw:
            try:
                if account.change_password(email, old_pw, new_pw):
                    QMessageBox.information(self, "Done", "Password changed.")
                else:
                    QMessageBox.warning(self, "Error", "Current password is incorrect.")
            except Exception as e:
                QMessageBox.warning(self, "Error", str(e))

    def _export_data(self):
        from account_manager import account
        data = {"profile": account.get_profile(), "preferences": _load_prefs()}
        path, _ = QFileDialog.getSaveFileName(self, "Export Data", "jerry_export.json", "JSON (*.json)")
        if path:
            Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
            QMessageBox.information(self, "Exported", f"Data exported to {path}")

    def _delete_account(self):
        r = QMessageBox.warning(self, "Delete Account",
            "This will permanently delete your account and all local data.\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
        if r == QMessageBox.StandardButton.Yes:
            from account_manager import account
            email = account.get_current_user()
            if email:
                pw, ok = QLineEdit.getText(self, "Confirm Deletion", "Enter password:", echo=QLineEdit.EchoMode.Password)
                if ok and account.delete_account(email, pw):
                    QMessageBox.information(self, "Deleted", "Account deleted.")
                else:
                    QMessageBox.warning(self, "Error", "Could not delete account.")

    # ── Updates ──
    def _build_updates_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("Updates")
        prefs = _load_prefs()
        layout.addWidget(self._section_title("Updates"))

        g, gl = self._group_box("Update Settings")
        self._auto_update_check = QCheckBox("Automatically check for updates")
        self._auto_update_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._auto_update_check.setChecked(prefs.get("auto_update", True))
        gl.addWidget(self._auto_update_check)

        self._beta_check = QCheckBox("Receive beta updates")
        self._beta_check.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        self._beta_check.setChecked(prefs.get("beta_updates", False))
        gl.addWidget(self._beta_check)

        update_btn = QPushButton("Check for Updates Now")
        update_btn.setStyleSheet(self._btn_style(C.GREEN))
        update_btn.clicked.connect(self._check_updates)
        gl.addWidget(update_btn)
        layout.addWidget(g)

        g2, gl2 = self._group_box("Version Information")
        gl2.addWidget(QLabel(f"Version: 1.0.0"))
        gl2.addWidget(QLabel(f"Build: 1000"))
        gl2.addWidget(QLabel(f"Channel: Stable"))

        release_btn = QPushButton("View Release Notes")
        release_btn.setStyleSheet(self._btn_style())
        gl2.addWidget(release_btn)
        layout.addWidget(g2)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    def _check_updates(self):
        QMessageBox.information(self, "Up to Date", config.format("{assistant_name} AI Assistant 1.0.0 is the latest version."))

    # ── Storage ──
    def _build_storage_page(self):
        scroll, layout = self._make_page()
        self._add_nav_item("Storage")
        layout.addWidget(self._section_title("Storage Management"))

        g, gl = self._group_box("Cache")
        cache_size = self._get_size_str(DATA_DIR)
        gl.addWidget(QLabel(f"Data directory: {cache_size}"))

        clear_cache = QPushButton("Clear Cache")
        clear_cache.setStyleSheet(self._btn_style(C.ACC))
        clear_cache.clicked.connect(self._clear_cache)
        gl.addWidget(clear_cache)
        layout.addWidget(g)

        g2, gl2 = self._group_box("Conversation History")
        chat_size = self._get_size_str(BASE_DIR / "data" / "chats")
        gl2.addWidget(QLabel(f"Chat history: {chat_size}"))

        clear_chats = QPushButton("Clear Chat History")
        clear_chats.setStyleSheet(self._btn_style(C.ACC))
        clear_chats.clicked.connect(self._clear_chats)
        gl2.addWidget(clear_chats)
        layout.addWidget(g2)

        g3, gl3 = self._group_box("Coding Projects")
        proj_size = self._get_size_str(BASE_DIR / "projects")
        gl3.addWidget(QLabel(f"Project files: {proj_size}"))

        clear_projs = QPushButton("Clear All Projects")
        clear_projs.setStyleSheet(self._btn_style(C.RED))
        clear_projs.clicked.connect(self._clear_projects)
        gl3.addWidget(clear_projs)
        layout.addWidget(g3)

        g4, gl4 = self._group_box("Downloads")
        dls = BASE_DIR / "downloads"
        dl_size = self._get_size_str(dls)
        gl4.addWidget(QLabel(f"Downloads: {dl_size}"))

        clear_dls = QPushButton("Clear Downloads")
        clear_dls.setStyleSheet(self._btn_style(C.ACC))
        clear_dls.clicked.connect(lambda: self._clear_dir(dls, "Downloads"))
        gl4.addWidget(clear_dls)
        layout.addWidget(g4)

        g5, gl5 = self._group_box("Clear All Local Data")
        clear_all = QPushButton("Clear All Local Data")
        clear_all.setStyleSheet(self._btn_style(C.RED))
        clear_all.clicked.connect(self._clear_all)
        gl5.addWidget(clear_all)
        layout.addWidget(g5)

        layout.addStretch()
        self._content_stack.addWidget(scroll)

    def _get_size_str(self, path: Path) -> str:
        if not path.exists():
            return "0 B"
        total = sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
        for unit in ["B", "KB", "MB", "GB"]:
            if total < 1024:
                return f"{total:.1f} {unit}"
            total /= 1024
        return f"{total:.1f} TB"

    def _clear_cache(self):
        import shutil
        for p in [DATA_DIR / "cache", BASE_DIR / "__pycache__"]:
            if p.exists():
                shutil.rmtree(p, ignore_errors=True)
        QMessageBox.information(self, "Done", "Cache cleared.")

    def _clear_chats(self):
        r = QMessageBox.question(self, "Clear Chats", "Delete all chat history?")
        if r == QMessageBox.StandardButton.Yes:
            import shutil
            chats = BASE_DIR / "data" / "chats"
            if chats.exists():
                shutil.rmtree(chats, ignore_errors=True)
            QMessageBox.information(self, "Done", "Chat history cleared.")

    def _clear_projects(self):
        r = QMessageBox.question(self, "Clear Projects", "Delete all coding projects?")
        if r == QMessageBox.StandardButton.Yes:
            import shutil
            if PROJECTS_DIR.exists():
                shutil.rmtree(PROJECTS_DIR, ignore_errors=True)
            PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
            QMessageBox.information(self, "Done", "Projects cleared.")

    def _clear_dir(self, path: Path, name: str):
        r = QMessageBox.question(self, f"Clear {name}", f"Delete all {name.lower()}?")
        if r == QMessageBox.StandardButton.Yes:
            import shutil
            if path.exists():
                shutil.rmtree(path, ignore_errors=True)
            QMessageBox.information(self, "Done", f"{name} cleared.")

    def _clear_all(self):
        r = QMessageBox.warning(self, "Clear All Data",
            "This will delete ALL local data including chats, projects, settings, and cache.\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
        if r == QMessageBox.StandardButton.Yes:
            import shutil
            for p in [DATA_DIR, BASE_DIR / "projects", BASE_DIR / "downloads"]:
                if p.exists():
                    for child in p.iterdir():
                        if child.is_dir():
                            shutil.rmtree(child, ignore_errors=True)
                        else:
                            child.unlink(missing_ok=True)
            QMessageBox.information(self, "Done", "All local data cleared.")

    # ── Save ──
    def get_settings(self) -> dict:
        return {
            "user_name": self._user_name.text(),
            "assistant_name": self._assistant_name.text(),
            "theme": "dark",
            "startup": self._startup_check.isChecked(),
            "auto_update": self._auto_update_check.isChecked(),
            "voice": self._voice_combo.currentText(),
            "language": self._display_lang.currentText(),
            "ai_model": self._model_combo.currentText(),
            "font_size": self._font_slider.value(),
        }
