"""网关与门户共用的小工具。"""

from __future__ import annotations

import hashlib


def conversation_key(tenant_id: str, agent: str, client_conversation_id: str) -> str:
    """把客户的会话 ID 映射成 ADP 要求的 32–64 位 ID，并按租户隔离。"""
    raw = f"{tenant_id}\x00{agent}\x00{client_conversation_id}".encode()
    return hashlib.sha256(raw).hexdigest()[:48]


def visitor_key(tenant_id: str, user_id: str) -> str:
    return hashlib.sha256(f"{tenant_id}\x00{user_id}".encode()).hexdigest()[:40]
