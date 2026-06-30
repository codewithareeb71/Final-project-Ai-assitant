from __future__ import annotations

import secrets
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QWidget, QFrame, QScrollArea, QMessageBox, QLineEdit,
    QGroupBox, QRadioButton, QButtonGroup, QStackedWidget,
)

from app_config import config
from subscription_manager import subscription, SubscriptionStatus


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


class PurchaseDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(config.format("Subscribe — {assistant_name} AI"))
        self.setModal(True)
        self.setMinimumSize(700, 550)
        self.setStyleSheet(f"background: {C.BG}; color: {C.TEXT};")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel("Choose Your Plan")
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

        self._selected_plan = "pro"
        self._selected_billing = "monthly"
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

    def _build(self):
        c, cl = self._card()
        cl.addWidget(self._section_title("Billing Cycle"))
        self._billing_group = QButtonGroup(self)
        billing_row = QHBoxLayout()
        monthly = QRadioButton("Monthly Billing")
        monthly.setStyleSheet(f"color: {C.TEXT}; spacing: 8px;")
        monthly.setChecked(True)
        yearly = QRadioButton("Yearly Billing  (Save up to 33%)")
        yearly.setStyleSheet(f"color: {C.GREEN}; spacing: 8px;")
        self._billing_group.addButton(monthly, 0)
        self._billing_group.addButton(yearly, 1)
        billing_row.addWidget(monthly)
        billing_row.addWidget(yearly)
        billing_row.addStretch()
        cl.addLayout(billing_row)
        self._billing_group.buttonClicked.connect(self._on_billing_change)
        self._layout.addWidget(c)

        plans = subscription.get_plans()
        plans_row = QHBoxLayout()
        plans_row.setSpacing(12)
        for plan_id, plan in plans.items():
            card = self._plan_card(plan_id, plan)
            plans_row.addWidget(card)
        self._layout.addLayout(plans_row)

        self._summary_card, self._summary_layout = self._card()
        self._update_summary()
        self._layout.addWidget(self._summary_card)

        self._layout.addStretch()

    def _plan_card(self, plan_id: str, plan: dict) -> QWidget:
        card = QWidget()
        card.setMinimumWidth(180)
        is_selected = plan_id == self._selected_plan
        border_c = C.PRI if is_selected else C.BORDER
        card.setStyleSheet(f"""
            background: {C.PANEL}; border: 2px solid {border_c}; border-radius: 8px;
        """)
        card.setCursor(Qt.CursorShape.PointingHandCursor)

        cl = QVBoxLayout(card)
        cl.setContentsMargins(14, 12, 14, 12)
        cl.setSpacing(6)

        name = QLabel(plan["name"])
        name.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        name.setStyleSheet(f"color: {C.PRI}; background: transparent;")
        cl.addWidget(name)

        desc = QLabel(plan.get("description", ""))
        desc.setWordWrap(True)
        desc.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; font-size: 9px;")
        cl.addWidget(desc)

        price = self._get_price_label(plan)
        cl.addWidget(price)

        if plan.get("annual_savings"):
            savings = QLabel(f"Save {plan['annual_savings']} with yearly")
            savings.setStyleSheet(f"color: {C.GREEN}; background: transparent; font-size: 8px;")
            cl.addWidget(savings)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {C.BORDER};")
        cl.addWidget(sep)

        for feature in plan["features"]:
            fl = QLabel(f"✓  {feature}")
            fl.setStyleSheet(f"color: {C.TEXT_DIM}; background: transparent; font-size: 8px;")
            cl.addWidget(fl)

        cl.addStretch()

        select_btn = QPushButton("Select")
        select_btn.setStyleSheet(STYLE_BTN_PRIMARY if not is_selected else STYLE_BTN)
        select_btn.clicked.connect(lambda checked, pid=plan_id: self._select_plan(pid))
        cl.addWidget(select_btn)

        card.mousePressEvent = lambda e, pid=plan_id: self._select_plan(pid)
        return card

    def _get_price_label(self, plan: dict) -> QLabel:
        price_val = plan["price_yearly"] if self._selected_billing == "yearly" else plan["price_monthly"]
        period = "/yr" if self._selected_billing == "yearly" else "/mo"
        price = QLabel(f"${price_val:.2f}{period}")
        price.setFont(QFont("Courier New", 18, QFont.Weight.Bold))
        price.setStyleSheet(f"color: {C.WHITE}; background: transparent;")
        return price

    def _select_plan(self, plan_id: str):
        self._selected_plan = plan_id
        self._rebuild()

    def _on_billing_change(self):
        self._selected_billing = "yearly" if self._billing_group.checkedId() == 1 else "monthly"
        self._rebuild()

    def _update_summary(self):
        for i in reversed(range(self._summary_layout.count())):
            w = self._summary_layout.itemAt(i).widget()
            if w:
                w.setParent(None)

        plan = subscription.get_plans().get(self._selected_plan, {})
        price_val = plan.get("price_yearly" if self._selected_billing == "yearly" else "price_monthly", 0)
        period = "/year" if self._selected_billing == "yearly" else "/month"

        self._summary_layout.addWidget(self._section_title("Order Summary"))
        grid = QVBoxLayout()
        grid.setSpacing(4)
        for k, v in [("Plan", plan.get("name", "")),
                     ("Billing", self._selected_billing.title()),
                     ("Price", f"${price_val:.2f}{period}")]:
            r = QHBoxLayout()
            r.addWidget(QLabel(k + ":"), stretch=1)
            r.addWidget(QLabel(str(v)))
            grid.addLayout(r)
        self._summary_layout.addLayout(grid)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        activate = QPushButton("Activate License")
        activate.setStyleSheet(STYLE_BTN_PRIMARY)
        activate.clicked.connect(self._activate)
        btn_row.addWidget(activate)

        manual = QPushButton("Enter License Key")
        manual.setStyleSheet(STYLE_BTN)
        manual.clicked.connect(self._manual_activate)
        btn_row.addWidget(manual)

        btn_row.addStretch()
        self._summary_layout.addLayout(btn_row)

    def _activate(self):
        prefix = config.display_name_title
        key = f"{prefix}-{secrets.token_hex(8).upper()}-{secrets.token_hex(4).upper()}"
        if subscription.activate_license(key, self._selected_plan, self._selected_billing):
            QMessageBox.information(self, "Success",
                f"License activated!\n\nPlan: {self._selected_plan.title()}\n"
                f"Billing: {self._selected_billing}\nKey: {key}")
            self.accept()
        else:
            QMessageBox.warning(self, "Error", "License activation failed.")

    def _manual_activate(self):
        key, ok = QLineEdit.getText(self, "Enter License Key", "License key:")
        if ok and key.strip():
            result = subscription.manual_activate(key.strip())
            if "successfully" in result.lower():
                QMessageBox.information(self, "Success", result)
                self.accept()
            else:
                QMessageBox.warning(self, "Error", result)

    def _rebuild(self):
        for i in reversed(range(self._layout.count())):
            w = self._layout.itemAt(i).widget()
            if w:
                w.setParent(None)
        self._build()
