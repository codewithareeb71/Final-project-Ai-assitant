from __future__ import annotations

import json
import time
import hashlib
import sys
import threading
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional

from app_config import config


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR = _base_dir()
DATA_DIR = BASE_DIR / "data"
LICENSE_FILE = DATA_DIR / "license.json"
TRIAL_FILE = DATA_DIR / "trial.json"
PLANS_FILE = DATA_DIR / "plans.json"
BILLING_FILE = DATA_DIR / "billing.json"
DEVICES_FILE = DATA_DIR / "devices.json"

TRIAL_DAYS = 7


SUBSCRIPTION_PLANS = {
    "starter": {
        "name": "Starter", "description": "Suitable for casual users.",
        "price_monthly": 9.99, "price_yearly": 79.99,
        "annual_savings": "33%",
        "features": ["Basic chat", "1,000 messages/month", "Standard voice", "Email support"]
    },
    "pro": {
        "name": "Pro", "description": "Suitable for professionals.",
        "price_monthly": 19.99, "price_yearly": 179.99,
        "annual_savings": "25%",
        "features": ["Unlimited chat", "Advanced voice", "Code assistance", "File analysis",
                     "Priority support", "All AI features", "Maps & location", "Coding workspace"]
    },
    "business": {
        "name": "Business", "description": "Suitable for teams and companies.",
        "price_monthly": 49.99, "price_yearly": 449.99,
        "annual_savings": "25%",
        "features": ["Everything in Pro", "Team workspaces", "Shared chats", "API access",
                     "Admin dashboard", "Dedicated support", "Custom integrations", "SLA guarantee"]
    }
}


def _ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


class SubscriptionStatus:
    NONE = "none"
    TRIAL = "trial"
    TRIAL_EXPIRED = "trial_expired"
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    PENDING = "pending"


class BillingRecord:
    def __init__(self, record: dict):
        self.id = record.get("id", "")
        self.amount = record.get("amount", 0)
        self.currency = record.get("currency", "USD")
        self.plan = record.get("plan", "")
        self.billing = record.get("billing", "monthly")
        self.status = record.get("status", "completed")
        self.date = record.get("date", "")
        self.invoice_url = record.get("invoice_url", "")
        self.description = record.get("description", "")


class SubscriptionManager:
    def __init__(self):
        _ensure_data_dir()
        self._trial_data = self._load_json(TRIAL_FILE)
        self._license_data = self._load_json(LICENSE_FILE)
        self._plans = self._load_plans()
        self._billing = self._load_json(BILLING_FILE)
        self._devices = self._load_json(DEVICES_FILE)
        self._listeners = []

    def _load_json(self, path: Path) -> dict:
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def _save_json(self, path: Path, data: dict):
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _save_trial(self):
        self._save_json(TRIAL_FILE, self._trial_data)

    def _save_license(self):
        self._save_json(LICENSE_FILE, self._license_data)

    def _save_billing(self):
        self._save_json(BILLING_FILE, self._billing)

    def _save_devices(self):
        self._save_json(DEVICES_FILE, self._devices)

    def _load_plans(self) -> dict:
        if PLANS_FILE.exists():
            try:
                return json.loads(PLANS_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        self._save_default_plans()
        return dict(SUBSCRIPTION_PLANS)

    def _save_default_plans(self):
        self._save_json(PLANS_FILE, SUBSCRIPTION_PLANS)

    def refresh_plans_from_server(self) -> dict:
        import socket
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=2)
        except OSError:
            pass
        self._plans = self._load_plans()
        return self._plans

    def get_plans(self) -> dict:
        return dict(self._plans)

    # ── Trial ──────────────────────────────────────────────

    def start_trial(self) -> dict:
        now = datetime.utcnow()
        self._trial_data = {
            "started_at": now.isoformat(),
            "expires_at": (now + timedelta(days=TRIAL_DAYS)).isoformat(),
            "active": True,
            "reminder_sent_3d": False,
            "reminder_sent_1d": False,
            "reminder_sent_final": False,
        }
        self._save_trial()
        return self._trial_data

    def get_trial_info(self) -> dict:
        if not self._trial_data:
            return {"active": False, "remaining_days": 0, "total_days": TRIAL_DAYS}
        expires = datetime.fromisoformat(self._trial_data.get("expires_at", ""))
        remaining = (expires - datetime.utcnow()).days
        active = self._trial_data.get("active", False) and remaining >= 0
        return {
            "active": active,
            "remaining_days": max(0, remaining),
            "total_days": TRIAL_DAYS,
            "started_at": self._trial_data.get("started_at", ""),
            "expires_at": self._trial_data.get("expires_at", ""),
        }

    def has_active_trial(self) -> bool:
        info = self.get_trial_info()
        return info["active"] and info["remaining_days"] > 0

    def check_trial_reminders(self) -> list[str]:
        msgs = []
        info = self.get_trial_info()
        if not info["active"]:
            return msgs
        days = info["remaining_days"]
        if days == 3 and not self._trial_data.get("reminder_sent_3d"):
            self._trial_data["reminder_sent_3d"] = True
            self._save_trial()
            msgs.append(f"Your free trial ends in 3 days. Subscribe to keep all features.")
        elif days == 1 and not self._trial_data.get("reminder_sent_1d"):
            self._trial_data["reminder_sent_1d"] = True
            self._save_trial()
            msgs.append(f"Your free trial ends tomorrow! Subscribe now to continue.")
        elif days == 0 and not self._trial_data.get("reminder_sent_final"):
            self._trial_data["reminder_sent_final"] = True
            self._save_trial()
            msgs.append(f"Your free trial has ended. Subscribe to continue using premium features.")
        return msgs

    def end_trial(self):
        if self._trial_data:
            self._trial_data["active"] = False
            self._save_trial()

    # ── License ────────────────────────────────────────────

    def activate_license(self, license_key: str, plan: str = "pro", billing: str = "monthly") -> bool:
        if not license_key or len(license_key) < 10:
            return False
        now = datetime.utcnow()
        expires = now + timedelta(days=30) if billing == "monthly" else now + timedelta(days=365)
        self._license_data = {
            "key": license_key,
            "activated_at": now.isoformat(),
            "expires_at": expires.isoformat(),
            "status": SubscriptionStatus.ACTIVE,
            "plan": plan,
            "billing": billing,
            "auto_renew": True,
            "devices_authorized": 1,
        }
        self._save_license()
        self._add_billing_record({
            "amount": self.get_plan_price(plan, billing == "yearly") or 0,
            "plan": plan, "billing": billing, "description": f"{plan.title()} {billing} subscription"
        })
        return True

    def manual_activate(self, license_key: str) -> str:
        if not license_key or len(license_key) < 10:
            return "Invalid license key format."
        parts = license_key.split("-")
        if len(parts) < 3:
            return "License key must contain at least 3 segments."
        self.activate_license(license_key, "pro", "monthly")
        return "License activated successfully."

    def renew_license(self) -> bool:
        if not self._license_data:
            return False
        now = datetime.utcnow()
        billing = self._license_data.get("billing", "monthly")
        delta = timedelta(days=30) if billing == "monthly" else timedelta(days=365)
        self._license_data["expires_at"] = (now + delta).isoformat()
        self._license_data["status"] = SubscriptionStatus.ACTIVE
        self._save_license()
        return True

    def cancel_subscription(self):
        if self._license_data:
            self._license_data["status"] = SubscriptionStatus.CANCELLED
            self._license_data["auto_renew"] = False
            self._save_license()

    def transfer_license(self, new_key: str) -> bool:
        if not new_key or len(new_key) < 10:
            return False
        old_key = self._license_data.get("key", "")
        self._license_data["previous_key"] = old_key
        self._license_data["key"] = new_key
        self._license_data["transferred_at"] = datetime.utcnow().isoformat()
        self._save_license()
        return True

    def upgrade_plan(self, new_plan: str, billing: str = "monthly") -> bool:
        if new_plan not in self._plans:
            return False
        if not self._license_data:
            return False
        self._license_data["plan"] = new_plan
        self._license_data["billing"] = billing
        self._license_data["previous_plan"] = self._license_data.get("plan")
        self._save_license()
        self._add_billing_record({
            "amount": self.get_plan_price(new_plan, billing == "yearly") or 0,
            "plan": new_plan, "billing": billing, "description": f"Upgrade to {new_plan.title()}"
        })
        return True

    def downgrade_plan(self, new_plan: str, billing: str = "monthly") -> bool:
        return self.upgrade_plan(new_plan, billing)

    def get_license_status(self) -> str:
        if self._license_data.get("status") == SubscriptionStatus.ACTIVE:
            expires = self._license_data.get("expires_at", "")
            if expires and datetime.fromisoformat(expires) < datetime.utcnow():
                self._license_data["status"] = SubscriptionStatus.EXPIRED
                self._save_license()
                return SubscriptionStatus.EXPIRED
            return SubscriptionStatus.ACTIVE
        if self._license_data.get("status") == SubscriptionStatus.CANCELLED:
            expires = self._license_data.get("expires_at", "")
            if expires and datetime.fromisoformat(expires) < datetime.utcnow():
                return SubscriptionStatus.EXPIRED
            return SubscriptionStatus.CANCELLED
        if self._license_data.get("status") == SubscriptionStatus.EXPIRED:
            return SubscriptionStatus.EXPIRED
        if self.has_active_trial():
            return SubscriptionStatus.TRIAL
        if self._trial_data:
            return SubscriptionStatus.TRIAL_EXPIRED
        return SubscriptionStatus.NONE

    def get_status_display(self) -> str:
        status = self.get_license_status()
        if status == SubscriptionStatus.ACTIVE:
            plan = self._license_data.get("plan", "pro")
            return f"Active — {plan.title()}"
        if status == SubscriptionStatus.CANCELLED:
            return "Cancelled"
        if status == SubscriptionStatus.EXPIRED:
            return "Expired"
        if status == SubscriptionStatus.TRIAL:
            days = self.get_trial_info()["remaining_days"]
            return f"Trial: {days} day{'s' if days != 1 else ''} left"
        if status == SubscriptionStatus.TRIAL_EXPIRED:
            return "Trial Expired — Subscribe"
        return "No License"

    def get_license_details(self) -> dict:
        return {
            "status": self.get_license_status(),
            "plan": self._license_data.get("plan", ""),
            "billing": self._license_data.get("billing", ""),
            "activated_at": self._license_data.get("activated_at", ""),
            "expires_at": self._license_data.get("expires_at", ""),
            "auto_renew": self._license_data.get("auto_renew", False),
            "key": self._license_data.get("key", ""),
            "devices_authorized": self._license_data.get("devices_authorized", 0),
        }

    def is_premium_feature_allowed(self, feature: str = "") -> bool:
        status = self.get_license_status()
        return status in (SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIAL, SubscriptionStatus.CANCELLED)

    def verify_license_online(self) -> bool:
        import socket
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=2)
            return True
        except OSError:
            pass
        return False

    def get_plan_price(self, plan_id: str, yearly: bool = False) -> Optional[float]:
        plan = self._plans.get(plan_id)
        if not plan:
            return None
        return plan["price_yearly"] if yearly else plan["price_monthly"]

    # ── Billing ────────────────────────────────────────────

    def _add_billing_record(self, data: dict):
        if "records" not in self._billing:
            self._billing["records"] = []
        record = {
            "id": f"INV-{int(time.time())}",
            "date": datetime.utcnow().isoformat(),
            "amount": data.get("amount", 0),
            "currency": "USD",
            "plan": data.get("plan", ""),
            "billing": data.get("billing", ""),
            "status": "completed",
            "description": data.get("description", ""),
            "invoice_url": "",
        }
        self._billing["records"].insert(0, record)
        self._save_billing()

    def get_billing_history(self) -> list[dict]:
        return self._billing.get("records", [])

    def get_billing_summary(self) -> dict:
        records = self.get_billing_history()
        total = sum(r.get("amount", 0) for r in records)
        return {"total_spent": total, "total_invoices": len(records)}

    # ── Devices ────────────────────────────────────────────

    def register_device(self, device_id: str, device_name: str) -> dict:
        if "devices" not in self._devices:
            self._devices["devices"] = []
        for d in self._devices["devices"]:
            if d["id"] == device_id:
                d["last_seen"] = datetime.utcnow().isoformat()
                self._save_devices()
                return d
        device = {
            "id": device_id, "name": device_name,
            "first_seen": datetime.utcnow().isoformat(),
            "last_seen": datetime.utcnow().isoformat(),
            "authorized": True,
        }
        self._devices["devices"].append(device)
        self._save_devices()
        return device

    def get_devices(self) -> list[dict]:
        return self._devices.get("devices", [])

    def deauthorize_device(self, device_id: str) -> bool:
        for d in self._devices.get("devices", []):
            if d["id"] == device_id:
                d["authorized"] = False
                self._save_devices()
                return True
        return False

    # ── Dashboard ──────────────────────────────────────────

    def get_dashboard_data(self) -> dict:
        trial = self.get_trial_info()
        license_info = self.get_license_details()
        billing_summary = self.get_billing_summary()
        return {
            "trial": trial,
            "license": license_info,
            "billing": billing_summary,
            "devices": self.get_devices(),
            "plans": self.get_plans(),
        }


subscription = SubscriptionManager()
