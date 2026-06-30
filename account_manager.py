from __future__ import annotations

import json
import os
import sys
import time
import hashlib
import secrets
from pathlib import Path
from typing import Optional

from app_config import config


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent


BASE_DIR = _base_dir()
DATA_DIR = BASE_DIR / "data"
ACCOUNTS_FILE = DATA_DIR / "accounts.json"
SESSION_FILE = DATA_DIR / "session.json"
PROFILE_FILE = DATA_DIR / "profile.json"

_PW_SALT_LEN = 32
_HASH_ITERATIONS = 100000


def _ensure_data_dir():
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _hash_password(password: str, salt: Optional[str] = None) -> tuple[str, str]:
    if salt is None:
        salt = secrets.token_hex(_PW_SALT_LEN)
    key = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _HASH_ITERATIONS
    )
    return key.hex(), salt


class AccountError(Exception):
    pass


class AccountManager:
    def __init__(self):
        _ensure_data_dir()
        self._accounts = self._load_accounts()
        self._session = self._load_session()
        self._profile = self._load_profile()

    def _load_accounts(self) -> dict:
        if ACCOUNTS_FILE.exists():
            try:
                return json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def _save_accounts(self):
        ACCOUNTS_FILE.write_text(
            json.dumps(self._accounts, indent=2),
            encoding="utf-8"
        )

    def _load_session(self) -> dict:
        if SESSION_FILE.exists():
            try:
                return json.loads(SESSION_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def _save_session(self):
        SESSION_FILE.write_text(
            json.dumps(self._session, indent=2),
            encoding="utf-8"
        )

    def _load_profile(self) -> dict:
        if PROFILE_FILE.exists():
            try:
                return json.loads(PROFILE_FILE.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "display_name": "",
            "avatar": "",
            "preferences": {}
        }

    def _save_profile(self):
        PROFILE_FILE.write_text(
            json.dumps(self._profile, indent=2),
            encoding="utf-8"
        )

    def create_account(self, email: str, password: str) -> dict:
        email = email.strip().lower()
        if not email or "@" not in email:
            raise AccountError("Please enter a valid email address.")
        if len(password) < 6:
            raise AccountError("Password must be at least 6 characters.")
        if email in self._accounts:
            raise AccountError("An account with this email already exists.")

        pw_hash, salt = _hash_password(password)
        self._accounts[email] = {
            "password_hash": pw_hash,
            "salt": salt,
            "created_at": time.time(),
            "verified": False
        }
        self._save_accounts()
        return {"email": email, "created": True}

    def authenticate(self, email: str, password: str) -> bool:
        email = email.strip().lower()
        account = self._accounts.get(email)
        if not account:
            return False
        pw_hash, _ = _hash_password(password, account["salt"])
        return pw_hash == account["password_hash"]

    def login(self, email: str, password: str) -> bool:
        if not self.authenticate(email, password):
            return False
        self._session = {
            "email": email.strip().lower(),
            "login_time": time.time(),
            "expires": time.time() + 86400 * 30
        }
        self._save_session()
        return True

    def logout(self):
        self._session = {}
        if SESSION_FILE.exists():
            SESSION_FILE.unlink()
        try:
            import keyring
            email = self._profile.get("email", "")
            if email:
                keyring.delete_password(f"{config.assistant_name}Assistant", email)
        except Exception:
            pass

    def is_logged_in(self) -> bool:
        if not self._session:
            return False
        if time.time() > self._session.get("expires", 0):
            self._session = {}
            self._save_session()
            return False
        return True

    def get_current_user(self) -> Optional[str]:
        if self.is_logged_in():
            return self._session.get("email")
        return None

    def change_password(self, email: str, old_password: str, new_password: str) -> bool:
        if not self.authenticate(email, old_password):
            return False
        if len(new_password) < 6:
            raise AccountError("New password must be at least 6 characters.")
        pw_hash, salt = _hash_password(new_password)
        email = email.strip().lower()
        self._accounts[email]["password_hash"] = pw_hash
        self._accounts[email]["salt"] = salt
        self._save_accounts()
        return True

    def reset_password(self, email: str) -> bool:
        email = email.strip().lower()
        if email not in self._accounts:
            return False
        return True

    def update_profile(self, data: dict):
        self._profile.update(data)
        self._save_profile()

    def get_profile(self) -> dict:
        return dict(self._profile)

    def delete_account(self, email: str, password: str) -> bool:
        if not self.authenticate(email, password):
            return False
        email = email.strip().lower()
        self._accounts.pop(email, None)
        self._save_accounts()
        self.logout()
        return True

    def get_session_token(self) -> Optional[str]:
        if self.is_logged_in():
            return self._session.get("email")
        return None


account = AccountManager()
