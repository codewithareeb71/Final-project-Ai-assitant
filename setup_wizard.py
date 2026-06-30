from __future__ import annotations

import json
import sys
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont, QColor, QPixmap, QPainter, QLinearGradient, QBrush, QPen
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QWidget, QComboBox, QRadioButton, QButtonGroup,
    QStackedWidget, QFrame, QSizePolicy, QApplication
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


class C:
    BG = "#00060a"
    PANEL = "#010d14"
    PANEL2 = "#010f18"
    BORDER = "#0d3347"
    BORDER_B = "#1a5c7a"
    PRI = "#00d4ff"
    PRI_DIM = "#007a99"
    PRI_GHO = "#001f2e"
    ACC = "#ff6b00"
    ACC2 = "#ffcc00"
    GREEN = "#00ff88"
    TEXT = "#8ffcff"
    TEXT_DIM = "#3a8a9a"
    TEXT_MED = "#5ab8cc"
    WHITE = "#d8f8ff"
    DARK = "#000d14"


ASSISTANT_NAME_OPTIONS = ["Jerry", "Nova", "Luna", "Friday", "Atlas", "Echo"]
LANGUAGE_OPTIONS = ["English", "Urdu", "Hindi", "Arabic", "French", "Spanish", "German", "Turkish", "Chinese", "Japanese"]


def load_user_prefs() -> dict:
    data = {}
    if USER_CONFIG_FILE.exists():
        try:
            data = json.loads(USER_CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return data


def save_user_prefs(data: dict):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    prefs = load_user_prefs()
    prefs.update(data)
    USER_CONFIG_FILE.write_text(json.dumps(prefs, indent=2), encoding="utf-8")


class SetupWizard(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{config.assistant_name} AI Assistant — Setup")
        self.setModal(True)
        self.setMinimumSize(560, 480)
        self.setMaximumSize(640, 560)
        self.setStyleSheet(f"background: {C.BG}; color: {C.TEXT};")

        self._user_name = ""
        self._assistant_name = config.assistant_name
        self._voice = "female"
        self._language = "English"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._stack = QStackedWidget()
        layout.addWidget(self._stack)

        self._build_pages()
        self._stack.setCurrentIndex(0)

    def _make_page(self):
        page = QWidget()
        page.setStyleSheet(f"background: {C.BG};")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(16)
        return page, layout

    def _step_indicator(self, current: int, total: int = 6) -> QWidget:
        w = QWidget()
        w.setFixedHeight(40)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        for i in range(total):
            dot = QLabel("●" if i == current else "○")
            dot.setFont(QFont("Courier New", 10))
            dot.setStyleSheet(f"color: {C.PRI if i <= current else C.BORDER}; background: transparent;")
            dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(dot)
        lay.addStretch()
        lbl = QLabel(f"Step {current + 1} of {total}")
        lbl.setFont(QFont("Courier New", 8))
        lbl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
        lay.addWidget(lbl)
        return w

    def _nav_buttons(self, back_cb=None, next_text="Next", next_cb=None, next_primary=True):
        row = QHBoxLayout()
        row.setSpacing(10)
        if back_cb:
            btn_back = QPushButton("Back")
            btn_back.setFont(QFont("Courier New", 9))
            btn_back.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_back.setStyleSheet(f"""
                QPushButton {{
                    background: transparent; color: {C.TEXT_MED};
                    border: 1px solid {C.BORDER}; border-radius: 6px; padding: 10px 20px;
                }}
                QPushButton:hover {{ color: {C.TEXT}; border: 1px solid {C.BORDER_B}; }}
            """)
            btn_back.clicked.connect(back_cb)
            row.addWidget(btn_back)
        row.addStretch()
        btn_next = QPushButton(next_text)
        btn_next.setFont(QFont("Courier New", 9, QFont.Weight.Bold))
        btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        if next_primary:
            btn_next.setStyleSheet(f"""
                QPushButton {{
                    background: {C.PRI}; color: #001218;
                    border: none; border-radius: 6px; padding: 10px 28px;
                }}
                QPushButton:hover {{ background: {C.ACC2}; }}
            """)
        else:
            btn_next.setStyleSheet(f"""
                QPushButton {{
                    background: transparent; color: {C.PRI};
                    border: 1px solid {C.PRI_DIM}; border-radius: 6px; padding: 10px 28px;
                }}
                QPushButton:hover {{ background: {C.PRI_GHO}; border: 1px solid {C.PRI}; }}
            """)
        if next_cb:
            btn_next.clicked.connect(next_cb)
        row.addWidget(btn_next)
        return row

    def _title(self, text: str, subtitle: str = "") -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        t = QLabel(text)
        t.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        t.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(t)
        if subtitle:
            s = QLabel(subtitle)
            s.setFont(QFont("Courier New", 9))
            s.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent;")
            s.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lay.addWidget(s)
        return w

    def _build_pages(self):
        # Page 0: Welcome
        p0, l0 = self._make_page()
        l0.addWidget(self._step_indicator(0))
        l0.addStretch()
        l0.addWidget(self._title(f"Welcome to {config.assistant_name} AI Assistant", "Let's personalize your assistant."))
        l0.addStretch()
        l0.addLayout(self._nav_buttons(next_cb=lambda: self._stack.setCurrentIndex(1)))
        self._stack.addWidget(p0)

        # Page 1: User Name
        p1, l1 = self._make_page()
        l1.addWidget(self._step_indicator(1))
        l1.addWidget(self._title("What should I call you?"))
        self._name_input = QLineEdit()
        self._name_input.setPlaceholderText("Enter your name...")
        self._name_input.setFont(QFont("Courier New", 14))
        self._name_input.setFixedHeight(42)
        self._name_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._name_input.setStyleSheet(f"""
            QLineEdit {{
                background: {C.PANEL}; color: {C.WHITE};
                border: 1px solid {C.BORDER}; border-radius: 8px; padding: 6px 12px;
            }}
            QLineEdit:focus {{ border: 1px solid {C.PRI}; }}
        """)
        l1.addWidget(self._name_input)
        l1.addStretch()
        l1.addLayout(self._nav_buttons(
            back_cb=lambda: self._stack.setCurrentIndex(0),
            next_cb=self._on_name_next
        ))
        self._stack.addWidget(p1)

        # Page 2: Assistant Name
        p2, l2 = self._make_page()
        l2.addWidget(self._step_indicator(2))
        l2.addWidget(self._title("Choose my name", "What would you like to call your assistant?"))
        self._assistant_group = QButtonGroup(self)
        opt_layout = QVBoxLayout()
        opt_layout.setSpacing(6)
        for name in ASSISTANT_NAME_OPTIONS:
            rb = QRadioButton(name)
            rb.setFont(QFont("Courier New", 11))
            rb.setStyleSheet(f"""
                QRadioButton {{
                    color: {C.TEXT}; background: {C.PANEL};
                    border: 1px solid {C.BORDER}; border-radius: 6px;
                    padding: 10px 16px; spacing: 10px;
                }}
                QRadioButton::indicator {{
                    width: 14px; height: 14px; border-radius: 7px;
                    border: 2px solid {C.BORDER_B};
                }}
                QRadioButton::indicator:checked {{
                    background: {C.PRI}; border: 2px solid {C.PRI};
                }}
                QRadioButton:hover {{ border: 1px solid {C.BORDER_B}; }}
            """)
            self._assistant_group.addButton(rb)
            opt_layout.addWidget(rb)
            if name == "Jerry":
                rb.setChecked(True)
        self._custom_assistant_name = QLineEdit()
        self._custom_assistant_name.setPlaceholderText("Or type a custom name...")
        self._custom_assistant_name.setFont(QFont("Courier New", 11))
        self._custom_assistant_name.setFixedHeight(36)
        self._custom_assistant_name.setStyleSheet(f"""
            QLineEdit {{
                background: {C.PANEL}; color: {C.WHITE};
                border: 1px solid {C.BORDER}; border-radius: 6px; padding: 4px 10px;
            }}
            QLineEdit:focus {{ border: 1px solid {C.PRI}; }}
        """)
        opt_layout.addWidget(self._custom_assistant_name)
        l2.addLayout(opt_layout)
        l2.addStretch()
        l2.addLayout(self._nav_buttons(
            back_cb=lambda: self._stack.setCurrentIndex(1),
            next_cb=self._on_assistant_next
        ))
        self._stack.addWidget(p2)

        # Page 3: Voice Selection
        p3, l3 = self._make_page()
        l3.addWidget(self._step_indicator(3))
        l3.addWidget(self._title("Choose Voice", "Select your preferred AI voice"))
        self._voice_group = QButtonGroup(self)
        voice_layout = QVBoxLayout()
        voice_layout.setSpacing(10)
        for v_id, v_label in [("female", "Female Voice"), ("male", "Male Voice")]:
            rb = QRadioButton(v_label)
            rb.setFont(QFont("Courier New", 11))
            rb.setStyleSheet(f"""
                QRadioButton {{
                    color: {C.TEXT}; background: {C.PANEL};
                    border: 1px solid {C.BORDER}; border-radius: 6px;
                    padding: 14px 18px; spacing: 12px;
                }}
                QRadioButton::indicator {{
                    width: 16px; height: 16px; border-radius: 8px;
                    border: 2px solid {C.BORDER_B};
                }}
                QRadioButton::indicator:checked {{
                    background: {C.PRI}; border: 2px solid {C.PRI};
                }}
                QRadioButton:hover {{ border: 1px solid {C.BORDER_B}; }}
            """)
            self._voice_group.addButton(rb)
            voice_layout.addWidget(rb)
            if v_id == "female":
                rb.setChecked(True)
                rb._v_id = "female"
            else:
                rb._v_id = "male"
        l3.addLayout(voice_layout)
        l3.addStretch()
        l3.addLayout(self._nav_buttons(
            back_cb=lambda: self._stack.setCurrentIndex(2),
            next_cb=self._on_voice_next
        ))
        self._stack.addWidget(p3)

        # Page 4: Language
        p4, l4 = self._make_page()
        l4.addWidget(self._step_indicator(4))
        l4.addWidget(self._title("Choose Language", "Select your preferred language"))
        self._lang_combo = QComboBox()
        self._lang_combo.addItems(LANGUAGE_OPTIONS)
        self._lang_combo.setFont(QFont("Courier New", 12))
        self._lang_combo.setFixedHeight(40)
        self._lang_combo.setStyleSheet(f"""
            QComboBox {{
                background: {C.PANEL}; color: {C.WHITE};
                border: 1px solid {C.BORDER}; border-radius: 6px; padding: 6px 12px;
            }}
            QComboBox::drop-down {{
                border: none; width: 30px;
            }}
            QComboBox::down-arrow {{
                image: none; border: none;
                color: {C.PRI};
            }}
            QComboBox QAbstractItemView {{
                background: {C.PANEL2}; color: {C.TEXT};
                border: 1px solid {C.BORDER}; selection-background-color: {C.PRI_GHO};
            }}
        """)
        l4.addWidget(self._lang_combo, alignment=Qt.AlignmentFlag.AlignCenter)
        l4.addStretch()
        l4.addLayout(self._nav_buttons(
            back_cb=lambda: self._stack.setCurrentIndex(3),
            next_cb=self._on_language_next
        ))
        self._stack.addWidget(p4)

        # Page 5: Finish
        p5, l5 = self._make_page()
        l5.addWidget(self._step_indicator(5))
        l5.addStretch()
        l5.addWidget(self._title("You're all set!", "Enjoy your personal AI assistant."))
        check = QLabel("✓  Setup complete")
        check.setFont(QFont("Courier New", 14))
        check.setStyleSheet(f"color: {C.GREEN}; background: transparent;")
        check.setAlignment(Qt.AlignmentFlag.AlignCenter)
        l5.addWidget(check)
        l5.addStretch()
        l5.addLayout(self._nav_buttons(
            back_cb=lambda: self._stack.setCurrentIndex(4),
            next_text="Get Started",
            next_cb=self._on_finish
        ))
        self._stack.addWidget(p5)

    def _on_name_next(self):
        name = self._name_input.text().strip()
        if not name:
            self._name_input.setStyleSheet(f"""
                QLineEdit {{
                    background: {C.PANEL}; color: {C.WHITE};
                    border: 1px solid {C.RED if hasattr(C, 'RED') else '#ff3355'}; border-radius: 8px; padding: 6px 12px;
                }}
            """)
            return
        self._user_name = name
        self._stack.setCurrentIndex(2)

    def _on_assistant_next(self):
        selected = self._assistant_group.checkedButton()
        custom = self._custom_assistant_name.text().strip()
        self._assistant_name = custom if custom else (selected.text() if selected else config.assistant_name)
        self._stack.setCurrentIndex(3)

    def _on_voice_next(self):
        selected = self._voice_group.checkedButton()
        self._voice = getattr(selected, '_v_id', 'female')
        self._stack.setCurrentIndex(4)

    def _on_language_next(self):
        self._language = self._lang_combo.currentText()
        self._stack.setCurrentIndex(5)

    def _on_finish(self):
        prefs = {
            "user_name": self._user_name,
            "assistant_name": self._assistant_name,
            "voice": self._voice,
            "language": self._language,
            "setup_complete": True
        }
        save_user_prefs(prefs)
        config.update(prefs)
        subscription.start_trial()
        self.accept()

    def get_preferences(self) -> dict:
        return {
            "user_name": self._user_name,
            "assistant_name": self._assistant_name,
            "voice": self._voice,
            "language": self._language
        }
