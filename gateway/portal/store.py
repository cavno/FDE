"""门户数据存储。演示阶段用一个 JSON 文件；路径为空时只存在内存里。"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import secrets
import threading
import time
from pathlib import Path
from typing import Any

from . import seed

SERVICE_STATES = ("hidden", "apply", "direct")


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${digest}"


def check_password(password: str, stored: str) -> bool:
    salt, _, _ = stored.partition("$")
    return secrets.compare_digest(hash_password(password, salt), stored)


def initial_data() -> dict[str, Any]:
    users = []
    admin_pw = os.environ.get("FDE_PORTAL_ADMIN_PASSWORD")
    for u in seed.USERS:
        pw = admin_pw if (u["role"] == "admin" and admin_pw) else u["password"]
        users.append({k: v for k, v in u.items() if k != "password"} | {"password_hash": hash_password(pw)})
    return {
        "services": copy.deepcopy(seed.SERVICES),
        "solutions": copy.deepcopy(seed.SOLUTIONS),
        "practices": copy.deepcopy(seed.PRACTICES),
        "customers": copy.deepcopy(seed.CUSTOMERS),
        "users": users,
        "templates": copy.deepcopy(seed.TEMPLATES),
        "applications": [],
        "usage": [],
    }


class Store:
    def __init__(self, path: str | os.PathLike | None = None):
        self.path = Path(path) if path else None
        self.lock = threading.RLock()
        self.sessions: dict[str, dict[str, Any]] = {}
        self.data = self._load()

    def _load(self) -> dict[str, Any]:
        if self.path and self.path.exists():
            with self.path.open(encoding="utf-8") as f:
                return json.load(f)
        data = initial_data()
        self._write(data)
        return data

    def _write(self, data: dict[str, Any]) -> None:
        if not self.path:
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            # 只读环境下退化为内存存储，演示仍可用。
            self.path = None

    def save(self) -> None:
        with self.lock:
            self._write(self.data)

    def reset(self) -> None:
        with self.lock:
            self.data = initial_data()
            self.sessions.clear()
            self._write(self.data)

    # ---- 查询 ----
    def find(self, kind: str, item_id: str) -> dict[str, Any] | None:
        return next((x for x in self.data[kind] if x["id"] == item_id), None)

    def customer(self, customer_id: str) -> dict[str, Any] | None:
        return self.find("customers", customer_id)

    # ---- 会话 ----
    def login(self, username: str, password: str) -> tuple[str, dict[str, Any]] | None:
        user = next((u for u in self.data["users"] if u["username"] == username), None)
        if not user or not check_password(password, user["password_hash"]):
            return None
        token = secrets.token_urlsafe(24)
        self.sessions[token] = {"username": username, "created": time.time()}
        return token, user

    def user_for(self, token: str | None) -> dict[str, Any] | None:
        if not token or token not in self.sessions:
            return None
        name = self.sessions[token]["username"]
        return next((u for u in self.data["users"] if u["username"] == name), None)

    def logout(self, token: str | None) -> None:
        self.sessions.pop(token or "", None)
