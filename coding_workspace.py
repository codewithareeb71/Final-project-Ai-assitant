from __future__ import annotations

import sys
import os
import subprocess
import tempfile
import threading
import time
import json
from pathlib import Path
from datetime import datetime

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QSyntaxHighlighter, QTextCharFormat, QColor, QAction
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTextEdit, QPlainTextEdit, QTreeWidget, QTreeWidgetItem,
    QSplitter, QTabWidget, QFileDialog, QMessageBox,
    QMenu, QInputDialog, QComboBox, QFrame, QListWidget,
    QListWidgetItem, QLineEdit,
)


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR = _base_dir()
PROJECTS_DIR = BASE_DIR / "projects"
DATA_DIR = BASE_DIR / "data"


class C:
    BG = "#00060a"; PANEL = "#010d14"; PANEL2 = "#010f18"
    BORDER = "#0d3347"; BORDER_B = "#1a5c7a"
    PRI = "#00d4ff"; PRI_DIM = "#007a99"; PRI_GHO = "#001f2e"
    ACC = "#ff6b00"; ACC2 = "#ffcc00"; GREEN = "#00ff88"
    RED = "#ff3355"; TEXT = "#8ffcff"; TEXT_DIM = "#3a8a9a"
    TEXT_MED = "#5ab8cc"; WHITE = "#d8f8ff"; DARK = "#000d14"


LANG_EXT_MAP = {
    "python": ".py", "javascript": ".js", "typescript": ".ts",
    "html": ".html", "css": ".css", "c": ".c", "cpp": ".cpp",
    "csharp": ".cs", "java": ".java", "go": ".go", "rust": ".rs",
    "php": ".php", "sql": ".sql", "bash": ".sh", "powershell": ".ps1",
    "json": ".json", "yaml": ".yaml", "markdown": ".md",
}

LANG_INTERPRETER = {
    ".py": [sys.executable], ".js": ["node"], ".ts": ["ts-node"],
    ".sh": ["bash"], ".ps1": ["powershell", "-File"],
    ".rb": ["ruby"], ".php": ["php"], ".go": ["go", "run"],
    ".rs": ["rustc"], ".java": ["java"],
}


class PythonHighlighter(QSyntaxHighlighter):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._rules = []
        kw_fmt = QTextCharFormat()
        kw_fmt.setForeground(QColor(C.PRI))
        kw_fmt.setFontWeight(QFont.Weight.Bold)
        keywords = [
            "and", "as", "assert", "async", "await", "break", "class", "continue",
            "def", "del", "elif", "else", "except", "finally", "for", "from",
            "global", "if", "import", "in", "is", "lambda", "nonlocal", "not",
            "or", "pass", "raise", "return", "try", "while", "with", "yield",
            "True", "False", "None", "self",
        ]
        for kw in keywords:
            self._rules.append((rf"\b{kw}\b", kw_fmt))

        str_fmt = QTextCharFormat()
        str_fmt.setForeground(QColor(C.GREEN))
        self._rules.append((r'"[^"]*"', str_fmt))
        self._rules.append((r"'[^']*'", str_fmt))

        comment_fmt = QTextCharFormat()
        comment_fmt.setForeground(QColor(C.TEXT_DIM))
        self._rules.append((r"#.*", comment_fmt))

        dec_fmt = QTextCharFormat()
        dec_fmt.setForeground(QColor(C.ACC))
        dec_fmt.setFontWeight(QFont.Weight.Bold)
        self._rules.append((r"@\w+", dec_fmt))

        num_fmt = QTextCharFormat()
        num_fmt.setForeground(QColor(C.ACC2))
        self._rules.append((r"\b\d+\.?\d*\b", num_fmt))

    def highlightBlock(self, text: str):
        import re
        for pattern, fmt in self._rules:
            for m in re.finditer(pattern, text):
                self.setFormat(m.start(), m.end() - m.start(), fmt)


class CodeEditor(QPlainTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        font = QFont("Courier New", 11)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)
        self.setStyleSheet(f"""
            QPlainTextEdit {{
                background: {C.PANEL2}; color: {C.TEXT};
                border: none; padding: 8px;
                selection-background-color: {C.PRI_GHO};
            }}
        """)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._highlighter = PythonHighlighter(self.document())
        self._file_path: Path | None = None

    def open_file(self, path: Path):
        self._file_path = path
        self.setPlainText(path.read_text(encoding="utf-8", errors="replace"))

    def save(self):
        if self._file_path:
            self._file_path.write_text(self.toPlainText(), encoding="utf-8")
            return True
        return False

    def save_as(self, path: Path):
        self._file_path = path
        path.write_text(self.toPlainText(), encoding="utf-8")

    def current_file(self) -> str:
        return str(self._file_path) if self._file_path else "Untitled"


class ConsoleOutput(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(4, 4, 4, 4)
        label = QLabel("Console Output")
        label.setStyleSheet(f"color: {C.TEXT_MED}; font-family: 'Courier New'; font-size: 9px;")
        toolbar.addWidget(label)
        toolbar.addStretch()
        self._stop_btn = QPushButton("Stop")
        self._stop_btn.setStyleSheet(self._btn_style(C.RED))
        self._stop_btn.setEnabled(False)
        toolbar.addWidget(self._stop_btn)
        clear_btn = QPushButton("Clear")
        clear_btn.setStyleSheet(self._btn_style())
        clear_btn.clicked.connect(self._clear)
        toolbar.addWidget(clear_btn)
        layout.addLayout(toolbar)

        self._output = QTextEdit()
        self._output.setReadOnly(True)
        self._output.setFont(QFont("Courier New", 10))
        self._output.setStyleSheet(f"""
            QTextEdit {{
                background: #000005; color: {C.GREEN};
                border: 1px solid {C.BORDER}; padding: 6px;
            }}
        """)
        layout.addWidget(self._output)

        self._process = None
        self._stop_btn.clicked.connect(self._stop)

    def _btn_style(self, color=None):
        c = color or C.PRI
        return f"""
            QPushButton {{
                background: transparent; color: {c};
                border: 1px solid {c}55; border-radius: 3px; padding: 4px 10px;
                font-family: 'Courier New'; font-size: 9px;
            }}
            QPushButton:hover {{ background: {c}22; }}
        """

    def _clear(self):
        self._output.clear()

    def write(self, text: str):
        self._output.append(text)

    def _stop(self):
        if self._process and self._process.poll() is None:
            self._process.terminate()
            self.write("--- Execution stopped ---")
            self._stop_btn.setEnabled(False)

    def execute(self, code: str, file_ext: str = ".py"):
        self._output.clear()
        self.write("--- Running ---")
        self._stop_btn.setEnabled(True)

        ext = file_ext if file_ext.startswith(".") else f".{file_ext}"
        interp = LANG_INTERPRETER.get(ext, [sys.executable])

        def run():
            tmp = tempfile.NamedTemporaryFile(suffix=ext, delete=False, mode="w", encoding="utf-8")
            tmp.write(code)
            tmp.close()
            try:
                self._process = subprocess.Popen(
                    interp + [tmp.name],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, cwd=str(PROJECTS_DIR) if PROJECTS_DIR.exists() else None,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                out, err = self._process.communicate(timeout=30)
                if out:
                    self.write(out)
                if err:
                    self.write(f"\n[Error]\n{err}")
                self._process = None
            except subprocess.TimeoutExpired:
                if self._process:
                    self._process.kill()
                self.write("\n--- Timeout (30s) ---")
            except Exception as e:
                self.write(f"\n[Error] {e}")
            finally:
                try:
                    os.unlink(tmp.name)
                except Exception:
                    pass
                self._stop_btn.setEnabled(False)
                self.write("--- Done ---")

        threading.Thread(target=run, daemon=True).start()


class CodingWorkspace(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
        DATA_DIR.mkdir(parents=True, exist_ok=True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Main toolbar
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(8, 6, 8, 6)
        toolbar.setSpacing(6)

        self._lang_combo = QComboBox()
        self._lang_combo.addItems(sorted(LANG_EXT_MAP.keys()))
        self._lang_combo.setCurrentText("python")
        self._lang_combo.setStyleSheet(f"""
            QComboBox {{
                background: {C.PANEL2}; color: {C.WHITE};
                border: 1px solid {C.BORDER}; border-radius: 4px; padding: 4px 8px;
                font-family: 'Courier New'; font-size: 9px;
            }}
            QComboBox::drop-down {{ border: none; width: 20px; }}
        """)
        toolbar.addWidget(QLabel("Language:"))
        toolbar.addWidget(self._lang_combo)

        new_btn = QPushButton("New File")
        new_btn.setStyleSheet(self._btn_style())
        new_btn.clicked.connect(self._new_file)
        toolbar.addWidget(new_btn)

        open_btn = QPushButton("Open")
        open_btn.setStyleSheet(self._btn_style())
        open_btn.clicked.connect(self._open_file)
        toolbar.addWidget(open_btn)

        save_btn = QPushButton("Save")
        save_btn.setStyleSheet(self._btn_style(C.GREEN))
        save_btn.clicked.connect(self._save_file)
        toolbar.addWidget(save_btn)

        run_btn = QPushButton("Run")
        run_btn.setStyleSheet(f"""
            QPushButton {{
                background: {C.PRI}; color: #001218; border: none;
                border-radius: 4px; padding: 6px 16px;
                font-family: 'Courier New'; font-size: 9px; font-weight: bold;
            }}
            QPushButton:hover {{ background: {C.ACC2}; }}
        """)
        run_btn.clicked.connect(self._run_code)
        toolbar.addWidget(run_btn)

        layout.addLayout(toolbar)

        # Splitter: Project tree + Editor + Console
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        main_splitter.setStyleSheet(f"background: {C.BG};")

        # Project tree
        self._project_tree = QTreeWidget()
        self._project_tree.setHeaderLabel("Project Files")
        self._project_tree.setMinimumWidth(180)
        self._project_tree.setMaximumWidth(300)
        self._project_tree.setStyleSheet(f"""
            QTreeWidget {{
                background: {C.PANEL}; color: {C.TEXT}; border: none;
                font-family: 'Courier New'; font-size: 9px;
            }}
            QTreeWidget::item {{ padding: 4px; }}
            QTreeWidget::item:hover {{ background: {C.PRI_GHO}; }}
            QTreeWidget::item:selected {{ background: {C.PRI_GHO}; color: {C.PRI}; }}
        """)
        self._project_tree.itemDoubleClicked.connect(self._on_tree_item)
        main_splitter.addWidget(self._project_tree)

        # Editor + Console splitter
        editor_splitter = QSplitter(Qt.Orientation.Vertical)

        # Tab widget for editors
        self._editor_tabs = QTabWidget()
        self._editor_tabs.setTabsClosable(True)
        self._editor_tabs.setStyleSheet(f"""
            QTabWidget::pane {{ background: {C.PANEL2}; border: none; }}
            QTabBar::tab {{
                background: {C.PANEL}; color: {C.TEXT_MED}; padding: 6px 12px;
                font-family: 'Courier New'; font-size: 9px;
                border: 1px solid {C.BORDER}; border-bottom: none;
            }}
            QTabBar::tab:selected {{ background: {C.PANEL2}; color: {C.PRI}; }}
        """)
        self._editor_tabs.tabCloseRequested.connect(self._close_tab)
        editor_splitter.addWidget(self._editor_tabs)

        # Console
        self._console = ConsoleOutput()
        editor_splitter.addWidget(self._console)
        editor_splitter.setSizes([400, 150])

        main_splitter.addWidget(editor_splitter)
        layout.addWidget(main_splitter, stretch=1)

        # Status bar
        status_bar = QHBoxLayout()
        status_bar.setContentsMargins(8, 4, 8, 4)
        self._status_label = QLabel("Ready")
        self._status_label.setStyleSheet(f"color: {C.TEXT_DIM}; font-family: 'Courier New'; font-size: 8px;")
        status_bar.addWidget(self._status_label)
        status_bar.addStretch()
        self._cursor_label = QLabel("Ln 1, Col 1")
        self._cursor_label.setStyleSheet(f"color: {C.TEXT_DIM}; font-family: 'Courier New'; font-size: 8px;")
        status_bar.addWidget(self._cursor_label)
        layout.addLayout(status_bar)

        self._open_project(PROJECTS_DIR)
        self._new_file()

    def _btn_style(self, color=None):
        c = color or C.PRI
        return f"""
            QPushButton {{
                background: transparent; color: {c};
                border: 1px solid {c}55; border-radius: 4px; padding: 6px 12px;
                font-family: 'Courier New'; font-size: 9px;
            }}
            QPushButton:hover {{ background: {c}22; }}
        """

    def _open_project(self, path: Path):
        self._project_tree.clear()
        root_item = QTreeWidgetItem([path.name])
        root_item.setData(0, Qt.ItemDataRole.UserRole, str(path))
        self._project_tree.addTopLevelItem(root_item)
        self._populate_tree(path, root_item)
        root_item.setExpanded(True)

    def _populate_tree(self, path: Path, parent_item: QTreeWidgetItem):
        try:
            for entry in sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
                if entry.name.startswith(".") or entry.name.startswith("__pycache__"):
                    continue
                item = QTreeWidgetItem([entry.name])
                item.setData(0, Qt.ItemDataRole.UserRole, str(entry))
                parent_item.addChild(item)
                if entry.is_dir():
                    self._populate_tree(entry, item)
        except Exception:
            pass

    def _on_tree_item(self, item: QTreeWidgetItem, col: int):
        path_str = item.data(0, Qt.ItemDataRole.UserRole)
        if path_str:
            path = Path(path_str)
            if path.is_file():
                self._open_in_editor(path)

    def _new_file(self):
        editor = CodeEditor()
        idx = self._editor_tabs.addTab(editor, "Untitled")
        self._editor_tabs.setCurrentIndex(idx)
        editor.cursorPositionChanged.connect(self._update_cursor)
        self._status_label.setText("New file created")

    def _open_file(self):
        path_str, _ = QFileDialog.getOpenFileName(self, "Open File", str(PROJECTS_DIR))
        if path_str:
            self._open_in_editor(Path(path_str))

    def _open_in_editor(self, path: Path):
        for i in range(self._editor_tabs.count()):
            w = self._editor_tabs.widget(i)
            if isinstance(w, CodeEditor) and w._file_path == path:
                self._editor_tabs.setCurrentIndex(i)
                return
        editor = CodeEditor()
        editor.open_file(path)
        idx = self._editor_tabs.addTab(editor, path.name)
        self._editor_tabs.setCurrentIndex(idx)
        editor.cursorPositionChanged.connect(self._update_cursor)
        self._status_label.setText(f"Opened: {path.name}")

    def _save_file(self):
        editor = self._editor_tabs.currentWidget()
        if not isinstance(editor, CodeEditor):
            return
        if editor._file_path:
            editor.save()
            self._status_label.setText(f"Saved: {editor._file_path.name}")
        else:
            lang = self._lang_combo.currentText()
            ext = LANG_EXT_MAP.get(lang, ".txt")
            path_str, _ = QFileDialog.getSaveFileName(self, "Save File", str(PROJECTS_DIR / f"untitled{ext}"))
            if path_str:
                editor.save_as(Path(path_str))
                self._editor_tabs.setTabText(self._editor_tabs.currentIndex(), Path(path_str).name)
                self._status_label.setText(f"Saved: {Path(path_str).name}")
                self._open_project(PROJECTS_DIR)

    def _close_tab(self, idx: int):
        editor = self._editor_tabs.widget(idx)
        if isinstance(editor, CodeEditor) and editor.document().isModified():
            r = QMessageBox.question(self, "Unsaved Changes", "Save before closing?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel)
            if r == QMessageBox.StandardButton.Cancel:
                return
            if r == QMessageBox.StandardButton.Yes:
                editor.save()
        self._editor_tabs.removeTab(idx)

    def _run_code(self):
        editor = self._editor_tabs.currentWidget()
        if not isinstance(editor, CodeEditor):
            return
        code = editor.toPlainText()
        if not code.strip():
            return
        lang = self._lang_combo.currentText()
        ext = LANG_EXT_MAP.get(lang, ".py")
        self._console.execute(code, ext)
        self._status_label.setText(f"Running {lang}...")

    def _update_cursor(self):
        editor = self._editor_tabs.currentWidget()
        if isinstance(editor, CodeEditor):
            cursor = editor.textCursor()
            self._cursor_label.setText(f"Ln {cursor.blockNumber() + 1}, Col {cursor.columnNumber() + 1}")
