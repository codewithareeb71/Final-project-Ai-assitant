from __future__ import annotations

from datetime import datetime
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QWidget, QFrame, QScrollArea, QProgressBar, QMessageBox,
    QTableWidget, QTableWidgetItem, QHeaderView,
)

from app_config import config
from subscription_manager import subscription, SubscriptionStatus, SUBSCRIPTION_PLANS


class C:
    BG = "#00060a"; PANEL = "#010d14"; PANEL2 = "#010f18"
    BORDER = "#0d3347"; BORDER_B = "#1a5c7a"
    PRI = "#00d4ff"; PRI_DIM = "#007a99"; PRI_GHO = "#001f2e"
    ACC = "#ff6b00"; ACC2 = "#ffcc00"; GREEN = "#00ff88"
    RED = "#ff3355"; TEXT = "#8ffcff"; TEXT_DIM = "#3a8a9a"
    TEXT_MED = "#5ab8cc"; WHITE = "#d8f8ff"; DARK = "#000d14"


STYLE_BTN = f"""
    QPushButton {{
        background: transparent; color: {C.PRI};
        border: 1px solid {C.PRI_DIM}; border-radius: 4px; padding: 8px 16px;
        font-family: 'Courier New'; font-size: 9px;
    }}
    QPushButton:hover {{ background: {C.PRI_GHO}; border: 1px solid {C.PRI}; }}
"""

STYLE_BTN_PRIMARY = f"""
    QPushButton {{
        background: {C.PRI}; color: #001218; border: none;
        border-radius: 4px; padding: 10px 20px;
        font-family: 'Courier New'; font-size: 10px; font-weight: bold;
    }}
    QPushButton:hover {{ background: {C.ACC2}; }}
"""


class TrialLicenseDashboard(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(config.format("Trial & License Dashboard — {assistant_name} AI"))
        self.setModal(True)
        self.setMinimumSize(800, 600)
        self.setStyleSheet(f"background: {C.BG}; color: {C.TEXT};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel("Trial & License Dashboard")
        header.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.setStyleSheet(f"color: {C.PRI}; background: {C.DARK}; padding: 16px 20px; border-bottom: 1px solid {C.BORDER};")
        layout.addWidget(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"background: {C.BG}; border: none;")
        page = QWidget()
        page.setStyleSheet(f"background: {C.BG};")
        self._layout = QVBoxLayout(page)
        self._layout.setContentsMargins(24, 20, 24, 20)
        self._layout.setSpacing(14)
        scroll.setWidget(page)
        layout.addWidget(scroll)

        self._build()

    def _section_title(self, text: str) -> QLabel:
        l = QLabel(text)
        l.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        l.setStyleSheet(f"color: {C.TEXT}; background: transparent; border: none;")
        return l

    def _card(self) -> tuple[QWidget, QVBoxLayout]:
        c = QWidget()
        c.setStyleSheet(f"background: {C.PANEL}; border: 1px solid {C.BORDER}; border-radius: 8px;")
        lay = QVBoxLayout(c)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(8)
        return c, lay

    def _status_badge(self, text: str, color: str) -> QLabel:
        l = QLabel(text)
        l.setFont(QFont("Courier New", 8, QFont.Weight.Bold))
        l.setStyleSheet(f"color: {color}; background: {color}11; border: 1px solid {color}44; border-radius: 4px; padding: 4px 10px;")
        return l

    def _build(self):
        data = subscription.get_dashboard_data()
        trial = data["trial"]
        lic = data["license"]
        billing_summary = data["billing"]
        devices = data["devices"]

        # ── Status Summary ──
        c, cl = self._card()
        status = lic["status"]
        if status == SubscriptionStatus.ACTIVE:
            badge = self._status_badge("● ACTIVE", C.GREEN)
            detail = f"Plan: {lic['plan'].title()} — {lic['billing']}"
        elif status == SubscriptionStatus.TRIAL:
            badge = self._status_badge(f"◈ TRIAL — {trial['remaining_days']} days left", C.GREEN)
            detail = f"Started: {trial['started_at'][:10]} — Expires: {trial['expires_at'][:10]}"
        elif status == SubscriptionStatus.CANCELLED:
            badge = self._status_badge("● CANCELLED", C.ACC)
            detail = f"Access until: {lic['expires_at'][:10] if lic['expires_at'] else 'N/A'}"
        elif status == SubscriptionStatus.EXPIRED:
            badge = self._status_badge("● EXPIRED", C.RED)
            detail = "Renew to continue using premium features."
        elif status == SubscriptionStatus.TRIAL_EXPIRED:
            badge = self._status_badge("● TRIAL EXPIRED", C.RED)
            detail = "Subscribe to continue using all features."
        else:
            badge = self._status_badge("○ NOT ACTIVATED", C.TEXT_DIM)
            detail = "Start your free trial or activate a license."

        row = QHBoxLayout()
        row.addWidget(badge)
        row.addStretch()
        cl.addLayout(row)
        cl.addWidget(QLabel(detail))
        self._layout.addWidget(c)

        # ── Trial Progress ──
        if status == SubscriptionStatus.TRIAL:
            c2, cl2 = self._card()
            cl2.addWidget(self._section_title("Trial Progress"))
            progress = QProgressBar()
            progress.setRange(0, trial["total_days"])
            progress.setValue(trial["remaining_days"])
            progress.setTextVisible(True)
            progress.setFormat(f"{trial['remaining_days']} of {trial['total_days']} days remaining")
            progress.setStyleSheet(f"""
                QProgressBar {{
                    background: {C.PANEL2}; border: 1px solid {C.BORDER}; border-radius: 4px;
                    height: 22px; text-align: center; color: {C.WHITE}; font-family: 'Courier New';
                }}
                QProgressBar::chunk {{
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 {C.PRI_DIM}, stop:1 {C.PRI});
                    border-radius: 3px;
                }}
            """)
            cl2.addWidget(progress)
            self._layout.addWidget(c2)

        # ── License Info ──
        if lic["key"]:
            c3, cl3 = self._card()
            cl3.addWidget(self._section_title("License Information"))
            grid = QVBoxLayout()
            grid.setSpacing(4)
            for k, v in [("License Key", lic["key"]),
                         ("Plan", lic["plan"].title() if lic["plan"] else "—"),
                         ("Billing", lic["billing"].title() if lic["billing"] else "—"),
                         ("Activated", lic["activated_at"][:10] if lic["activated_at"] else "—"),
                         ("Expires", lic["expires_at"][:10] if lic["expires_at"] else "—"),
                         ("Auto-Renew", "Enabled" if lic.get("auto_renew") else "Disabled")]:
                r = QHBoxLayout()
                r.addWidget(QLabel(k + ":"), stretch=1)
                r.addWidget(QLabel(str(v)))
                grid.addLayout(r)
            cl3.addLayout(grid)
            self._layout.addWidget(c3)

        # ── Billing History ──
        records = data.get("billing", {}).get("total_invoices", 0)
        c4, cl4 = self._card()
        cl4.addWidget(self._section_title("Billing Summary"))
        bgrid = QHBoxLayout()
        spent = QLabel(f"${billing_summary.get('total_spent', 0):.2f}")
        spent.setFont(QFont("Courier New", 20, QFont.Weight.Bold))
        spent.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        bgrid.addWidget(spent)
        bcol = QVBoxLayout()
        bcol.addWidget(QLabel("Total Spent"))
        bcol.addWidget(QLabel(f"{records} invoice{'s' if records != 1 else ''}"))
        bgrid.addLayout(bcol)
        bgrid.addStretch()
        cl4.addLayout(bgrid)

        if records > 0:
            table = QTableWidget()
            table.setColumnCount(4)
            table.setHorizontalHeaderLabels(["Date", "Description", "Amount", "Status"])
            table.setStyleSheet(f"""
                QTableWidget {{
                    background: {C.PANEL2}; color: {C.TEXT}; border: 1px solid {C.BORDER};
                    font-family: 'Courier New'; font-size: 9px;
                }}
                QTableWidget::item {{ padding: 6px; }}
                QHeaderView::section {{
                    background: {C.PANEL}; color: {C.PRI}; border: 1px solid {C.BORDER};
                    padding: 6px; font-weight: bold;
                }}
            """)
            table.horizontalHeader().setStretchLastSection(True)
            table.verticalHeader().setVisible(False)
            table.setAlternatingRowColors(True)
            table.setStyleSheet(table.styleSheet() + f"""
                QTableWidget {{ alternate-background-color: {C.PANEL}; }}
            """)
            for i, rec in enumerate(subscription.get_billing_history()[:20]):
                table.insertRow(i)
                table.setItem(i, 0, QTableWidgetItem(rec.get("date", "")[:10]))
                table.setItem(i, 1, QTableWidgetItem(rec.get("description", "")))
                table.setItem(i, 2, QTableWidgetItem(f"${rec.get('amount', 0):.2f}"))
                table.setItem(i, 3, QTableWidgetItem(rec.get("status", "")))
            cl4.addWidget(table)
        self._layout.addWidget(c4)

        # ── Devices ──
        if devices:
            c5, cl5 = self._card()
            cl5.addWidget(self._section_title("Authorized Devices"))
            for d in devices:
                dr = QHBoxLayout()
                status_c = C.GREEN if d.get("authorized") else C.TEXT_DIM
                dr.addWidget(QLabel(f"{'●' if d.get('authorized') else '○'}  {d.get('name', 'Unknown')}"))
                dr.addStretch()
                dr.addWidget(QLabel(f"Last seen: {d.get('last_seen', '')[:10]}"))
                cl5.addLayout(dr)
            self._layout.addWidget(c5)

        # ── Actions ──
        c6, cl6 = self._card()
        cl6.addWidget(self._section_title("Actions"))
        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)

        if status in (SubscriptionStatus.TRIAL, SubscriptionStatus.TRIAL_EXPIRED, SubscriptionStatus.NONE, SubscriptionStatus.EXPIRED):
            btn = QPushButton("View Subscription Plans")
            btn.setStyleSheet(STYLE_BTN_PRIMARY)
            btn.clicked.connect(self._open_subscription)
            actions_row.addWidget(btn)

        if lic.get("key"):
            if lic.get("auto_renew"):
                btn2 = QPushButton("Cancel Auto-Renew")
                btn2.setStyleSheet(STYLE_BTN)
                btn2.clicked.connect(self._cancel_renew)
                actions_row.addWidget(btn2)
            btn3 = QPushButton("Renew License")
            btn3.setStyleSheet(STYLE_BTN)
            btn3.clicked.connect(self._renew)
            actions_row.addWidget(btn3)

        btn4 = QPushButton("Refresh")
        btn4.setStyleSheet(STYLE_BTN)
        btn4.clicked.connect(self._refresh)
        actions_row.addWidget(btn4)

        actions_row.addStretch()
        cl6.addLayout(actions_row)
        self._layout.addWidget(c6)

        self._layout.addStretch()

    def _open_subscription(self):
        from settings_dialog import SettingsDialog
        dlg = SettingsDialog(self)
        dlg.exec()

    def _cancel_renew(self):
        r = QMessageBox.question(self, "Cancel Auto-Renew", "Cancel automatic renewal?")
        if r == QMessageBox.StandardButton.Yes:
            subscription.cancel_subscription()
            self._rebuild()

    def _renew(self):
        if subscription.renew_license():
            QMessageBox.information(self, "Renewed", "License renewed successfully.")
            self._rebuild()
        else:
            QMessageBox.warning(self, "Error", "Could not renew license.")

    def _refresh(self):
        self._rebuild()

    def _rebuild(self):
        for i in reversed(range(self._layout.count())):
            w = self._layout.itemAt(i).widget()
            if w:
                w.setParent(None)
        self._build()
