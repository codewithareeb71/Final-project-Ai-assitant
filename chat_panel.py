from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from datetime import datetime
from typing import Optional, Callable

from PyQt6.QtCore import Qt, QTimer, QUrl, pyqtSignal, QMimeData
from PyQt6.QtGui import (
    QFont, QColor, QPainter, QBrush, QPen, QPixmap, QTextCursor,
    QTextBlockFormat, QTextCharFormat, QTextListFormat, QAction,
    QKeySequence, QDragEnterEvent, QDropEvent, QIcon
)
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QScrollArea, QFrame, QLineEdit, QApplication,
    QFileDialog, QMenu, QListWidget, QListWidgetItem, QSplitter,
    QSizePolicy, QToolButton
)

from app_config import config


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR = _base_dir()
CHAT_HISTORY_DIR = BASE_DIR / "data" / "chats"
CHAT_HISTORY_DIR.mkdir(parents=True, exist_ok=True)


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
    GREEN_D = "#00aa55"
    RED = "#ff3355"
    TEXT = "#8ffcff"
    TEXT_DIM = "#3a8a9a"
    TEXT_MED = "#5ab8cc"
    WHITE = "#d8f8ff"
    DARK = "#000d14"
    MSG_BG_USER = "#0a1a28"
    MSG_BG_AI = "#010f18"
    MSG_BORDER = "#0d3347"


class ChatMessageWidget(QFrame):
    def __init__(self, content: str, is_user: bool, timestamp: str = "", parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background: transparent; border: none;")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 4)

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        if is_user:
            layout.addStretch(1)

        bubble = QWidget()
        bubble.setMaximumWidth(520)
        bubble.setStyleSheet(f"""
            background: {C.MSG_BG_USER if is_user else C.MSG_BG_AI};
            border: 1px solid {C.MSG_BORDER};
            border-radius: 12px;
            padding: 10px 14px;
        """)
        bl = QVBoxLayout(bubble)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(4)

        # Sender label
        sender = QLabel("You" if is_user else config.assistant_name)
        sender.setFont(QFont("Courier New", 7, QFont.Weight.Bold))
        sender.setStyleSheet(f"color: {C.PRI if is_user else C.GREEN}; background: transparent; border: none;")
        bl.addWidget(sender)

        # Content with basic markdown rendering
        content_label = QLabel(content)
        content_label.setWordWrap(True)
        content_label.setFont(QFont("Segoe UI", 10))
        content_label.setStyleSheet(f"color: {C.WHITE}; background: transparent; border: none;")
        content_label.setTextFormat(Qt.TextFormat.RichText if "<" in content else Qt.TextFormat.PlainText)
        bl.addWidget(content_label)

        # Actions row
        actions = QHBoxLayout()
        actions.setSpacing(6)

        tsl = QLabel(timestamp or datetime.now().strftime("%H:%M"))
        tsl.setFont(QFont("Courier New", 7))
        tsl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; border: none;")
        actions.addWidget(tsl)

        actions.addStretch()

        if not is_user:
            for tooltip, icon in [("Copy", "📋"), ("Regenerate", "🔄"), ("Favorite", "☆")]:
                btn = QPushButton(icon)
                btn.setFixedSize(22, 22)
                btn.setToolTip(tooltip)
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: transparent; color: {C.TEXT_DIM}; border: none;
                        font-size: 11px;
                    }}
                    QPushButton:hover {{ color: {C.PRI}; }}
                """)
                actions.addWidget(btn)
        else:
            edit_btn = QPushButton("✏")
            edit_btn.setFixedSize(22, 22)
            edit_btn.setToolTip("Edit")
            edit_btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent; color: {C.TEXT_DIM}; border: none; font-size: 11px;
                }}
                QPushButton:hover {{ color: {C.PRI}; }}
            """)
            actions.addWidget(edit_btn)

        bl.addLayout(actions)

        if not is_user:
            layout.addWidget(bubble, stretch=0)
            layout.addStretch(1)
        else:
            layout.addWidget(bubble, stretch=0)

    def set_content(self, text: str):
        pass


class ChatInputWidget(QWidget):
    message_sent = pyqtSignal(str)
    file_dropped = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(80)
        self.setStyleSheet(f"background: {C.PANEL}; border-top: 1px solid {C.BORDER};")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(8)

        # Attachment button
        attach_btn = QPushButton("📎")
        attach_btn.setFixedSize(36, 36)
        attach_btn.setToolTip("Attach file")
        attach_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.TEXT_MED}; border: 1px solid {C.BORDER};
                border-radius: 6px; font-size: 16px;
            }}
            QPushButton:hover {{ background: {C.PRI_GHO}; color: {C.PRI}; border: 1px solid {C.PRI_DIM}; }}
        """)
        attach_btn.clicked.connect(self._on_attach)
        layout.addWidget(attach_btn)

        # Voice input button
        voice_btn = QPushButton("🎤")
        voice_btn.setFixedSize(36, 36)
        voice_btn.setToolTip("Voice input")
        voice_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {C.TEXT_MED}; border: 1px solid {C.BORDER};
                border-radius: 6px; font-size: 16px;
            }}
            QPushButton:hover {{ background: {C.PRI_GHO}; color: {C.ACC}; border: 1px solid {C.ACC}; }}
        """)
        layout.addWidget(voice_btn)

        # Text input
        self._input = QTextEdit()
        self._input.setPlaceholderText("Type a message...")
        self._input.setFont(QFont("Segoe UI", 10))
        self._input.setFixedHeight(36)
        self._input.setStyleSheet(f"""
            QTextEdit {{
                background: {C.BG}; color: {C.WHITE};
                border: 1px solid {C.BORDER}; border-radius: 6px; padding: 6px 10px;
            }}
            QTextEdit:focus {{ border: 1px solid {C.PRI}; }}
        """)
        self._input.setAcceptRichText(False)
        layout.addWidget(self._input, stretch=1)

        # Send button
        send_btn = QPushButton("Send")
        send_btn.setFixedSize(60, 36)
        send_btn.setFont(QFont("Courier New", 9, QFont.Weight.Bold))
        send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        send_btn.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI}; color: #001218; border: none; border-radius: 6px;
            }}
            QPushButton:hover {{ background: {C.ACC2}; }}
        """)
        send_btn.clicked.connect(self._on_send)
        layout.addWidget(send_btn)

    def _on_send(self):
        text = self._input.toPlainText().strip()
        if text:
            self._input.clear()
            self.message_sent.emit(text)

    def _on_attach(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Attach File", str(Path.home()),
            "All Files (*.*);;Images (*.jpg *.jpeg *.png *.gif);;Documents (*.pdf *.docx *.txt)"
        )
        if path:
            self.file_dropped.emit(path)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Return and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self._on_send()
        else:
            super().keyPressEvent(event)


class ChatHistoryPanel(QWidget):
    chat_selected = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(240)
        self.setStyleSheet(f"background: {C.PANEL}; border-right: 1px solid {C.BORDER};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QWidget()
        header.setFixedHeight(44)
        header.setStyleSheet(f"background: {C.DARK}; border-bottom: 1px solid {C.BORDER};")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(10, 0, 10, 0)
        hl.addWidget(QLabel("Chat History"))
        hl.itemAt(0).widget().setStyleSheet(f"color: {C.PRI}; font-weight: bold; font-size: 11px; background: transparent;")
        new_btn = QPushButton("+")
        new_btn.setFixedSize(24, 24)
        new_btn.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI}; color: #001218; border: none; border-radius: 12px;
                font-weight: bold; font-size: 14px;
            }}
            QPushButton:hover {{ background: {C.ACC2}; }}
        """)
        hl.addWidget(new_btn)
        layout.addWidget(header)

        # Search bar
        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Search conversations...")
        search_bar.setStyleSheet(f"""
            QLineEdit {{
                background: {C.BG}; color: {C.TEXT_DIM};
                border: 1px solid {C.BORDER}; border-radius: 4px;
                padding: 6px 10px; margin: 6px 8px; font-size: 9px;
            }}
        """)
        layout.addWidget(search_bar)

        self._list = QListWidget()
        self._list.setStyleSheet(f"""
            QListWidget {{
                background: {C.PANEL}; border: none; outline: none;
            }}
            QListWidget::item {{
                color: {C.TEXT_DIM}; padding: 10px 12px; border-bottom: 1px solid {C.PANEL2};
                font-size: 9px;
            }}
            QListWidget::item:selected {{
                background: {C.PRI_GHO}; color: {C.PRI}; border: 1px solid {C.PRI_DIM};
            }}
            QListWidget::item:hover {{
                background: #001a28; color: {C.TEXT};
            }}
        """)
        self._list.itemClicked.connect(lambda item: self.chat_selected.emit(item.data(Qt.ItemDataRole.UserRole)))
        layout.addWidget(self._list, stretch=1)

        # Pinned section
        pinned_header = QLabel("📌  Pinned")
        pinned_header.setStyleSheet(f"color: {C.TEXT_MED}; padding: 6px 10px; font-size: 8px; background: {C.PANEL2}; border-top: 1px solid {C.BORDER};")
        layout.addWidget(pinned_header)

        self._pinned_list = QListWidget()
        self._pinned_list.setStyleSheet(f"""
            QListWidget {{
                background: {C.PANEL}; border: none; outline: none; max-height: 80px;
            }}
            QListWidget::item {{
                color: {C.ACC2}; padding: 6px 12px; font-size: 8px;
            }}
        """)
        layout.addWidget(self._pinned_list)

    def add_chat(self, title: str, chat_id: str):
        item = QListWidgetItem(f"{title}")
        item.setData(Qt.ItemDataRole.UserRole, chat_id)
        self._list.addItem(item)

    def pin_chat(self, chat_id: str, title: str):
        item = QListWidgetItem(f"📌 {title}")
        item.setData(Qt.ItemDataRole.UserRole, chat_id)
        self._pinned_list.addItem(item)


class ChatPanel(QWidget):
    message_sent = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background: {C.BG};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet(f"QSplitter::handle {{ background: {C.BORDER}; }}")

        self._history = ChatHistoryPanel()
        splitter.addWidget(self._history)

        # Main chat area
        chat_area = QWidget()
        chat_area.setStyleSheet(f"background: {C.BG};")
        chat_layout = QVBoxLayout(chat_area)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)

        # Chat header
        chat_header = QWidget()
        chat_header.setFixedHeight(44)
        chat_header.setStyleSheet(f"background: {C.DARK}; border-bottom: 1px solid {C.BORDER};")
        hl = QHBoxLayout(chat_header)
        hl.setContentsMargins(14, 0, 14, 0)

        status_dot = QLabel("●")
        status_dot.setStyleSheet(f"color: {C.GREEN}; font-size: 10px; background: transparent;")
        hl.addWidget(status_dot)

        self._chat_title = QLabel("New Conversation")
        self._chat_title.setStyleSheet(f"color: {C.TEXT}; font-weight: bold; font-size: 12px; background: transparent;")
        hl.addWidget(self._chat_title)
        hl.addStretch()

        for icon, tip in [("🔍", "Search"), ("☆", "Favorite"), ("⋯", "Menu")]:
            btn = QPushButton(icon)
            btn.setFixedSize(28, 28)
            btn.setToolTip(tip)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent; color: {C.TEXT_MED}; border: none; font-size: 13px;
                }}
                QPushButton:hover {{ color: {C.PRI}; }}
            """)
            hl.addWidget(btn)

        chat_layout.addWidget(chat_header)

        # Messages area
        self._messages_scroll = QScrollArea()
        self._messages_scroll.setWidgetResizable(True)
        self._messages_scroll.setStyleSheet(f"""
            QScrollArea {{
                background: {C.BG}; border: none;
            }}
            QScrollBar:vertical {{
                background: {C.BG}; width: 6px; border: none;
            }}
            QScrollBar::handle:vertical {{
                background: {C.BORDER_B}; border-radius: 3px; min-height: 30px;
            }}
        """)
        self._messages_container = QWidget()
        self._messages_container.setStyleSheet(f"background: {C.BG};")
        self._messages_layout = QVBoxLayout(self._messages_container)
        self._messages_layout.setContentsMargins(0, 8, 0, 8)
        self._messages_layout.setSpacing(4)
        self._messages_layout.addStretch()
        self._messages_scroll.setWidget(self._messages_container)

        chat_layout.addWidget(self._messages_scroll, stretch=1)

        # Input area
        self._input_widget = ChatInputWidget()
        self._input_widget.message_sent.connect(self._on_message_sent)
        self._input_widget.file_dropped.connect(self._on_file_dropped)
        chat_layout.addWidget(self._input_widget)

        splitter.addWidget(chat_area)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter)

        self._current_chat_id = None
        self._messages: list[dict] = []

    def _on_message_sent(self, text: str):
        self.add_message(text, is_user=True)
        self.message_sent.emit(text)

    def _on_file_dropped(self, path: str):
        self.add_message(f"[File: {Path(path).name}]", is_user=True)

    def add_message(self, text: str, is_user: bool = False, timestamp: str = ""):
        msg = ChatMessageWidget(text, is_user, timestamp)
        self._messages_layout.insertWidget(self._messages_layout.count() - 1, msg)
        self._messages.append({"text": text, "is_user": is_user, "timestamp": timestamp})
        self._auto_scroll()
        self._save_chat()

    def _auto_scroll(self):
        QTimer.singleShot(50, lambda: self._messages_scroll.verticalScrollBar().setValue(
            self._messages_scroll.verticalScrollBar().maximum()
        ))

    def add_typing_indicator(self):
        indicator = QLabel(config.format("{assistant_name} is typing..."))
        indicator.setStyleSheet(f"color: {C.TEXT_DIM}; padding: 8px 20px; font-size: 9px; background: transparent;")
        indicator.setObjectName("typing_indicator")
        self._messages_layout.insertWidget(self._messages_layout.count() - 1, indicator)
        self._auto_scroll()

    def remove_typing_indicator(self):
        for i in range(self._messages_layout.count()):
            item = self._messages_layout.itemAt(i)
            if item and item.widget() and item.widget().objectName() == "typing_indicator":
                item.widget().deleteLater()
                break

    def stream_response(self, chunk: str):
        last_idx = self._messages_layout.count() - 2
        if last_idx >= 0:
            item = self._messages_layout.itemAt(last_idx)
            if item and item.widget():
                pass
        self._auto_scroll()

    def clear_chat(self):
        while self._messages_layout.count() > 1:
            item = self._messages_layout.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()
        self._messages = []
        self._auto_scroll()

    def _save_chat(self):
        if not self._current_chat_id:
            self._current_chat_id = f"chat_{int(time.time())}"
        chat_file = CHAT_HISTORY_DIR / f"{self._current_chat_id}.json"
        chat_file.write_text(
            json.dumps({"messages": self._messages, "title": self._chat_title.text()}, indent=2),
            encoding="utf-8"
        )

    def load_chat(self, chat_id: str):
        chat_file = CHAT_HISTORY_DIR / f"{chat_id}.json"
        if chat_file.exists():
            data = json.loads(chat_file.read_text(encoding="utf-8"))
            self._current_chat_id = chat_id
            self.clear_chat()
            for msg in data.get("messages", []):
                self.add_message(msg["text"], msg.get("is_user", False), msg.get("timestamp", ""))
            self._chat_title.setText(data.get("title", "Conversation"))

    def set_chat_title(self, title: str):
        self._chat_title.setText(title)
