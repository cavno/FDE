"""加载租户与厂商配置。密钥只通过环境变量读取。"""

from __future__ import annotations

import hmac
import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .keys import hash_key


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class AgentConfig:
    name: str
    vendor: str
    app_key_env: str
    description: str = ""

    def app_key(self) -> str:
        value = os.environ.get(self.app_key_env, "")
        if not value:
            raise ConfigError(f"环境变量 {self.app_key_env} 未设置（智能体 {self.name}）")
        return value


@dataclass(frozen=True)
class Tenant:
    id: str
    name: str
    api_key_sha256: str
    agents: dict[str, AgentConfig] = field(default_factory=dict)


@dataclass(frozen=True)
class VendorConfig:
    name: str
    base_url: str
    timeout_seconds: float = 120.0


@dataclass(frozen=True)
class Settings:
    tenants: list[Tenant]
    vendors: dict[str, VendorConfig]

    def authenticate(self, api_key: str) -> Tenant | None:
        """按 API Key 找租户。比较哈希，用常量时间比较。"""
        digest = hash_key(api_key)
        found = None
        for tenant in self.tenants:
            if hmac.compare_digest(digest, tenant.api_key_sha256):
                found = tenant
        return found


def parse_settings(data: dict) -> Settings:
    vendors = {}
    for name, raw in (data.get("vendors") or {}).items():
        if "base_url" not in raw:
            raise ConfigError(f"厂商 {name} 缺少 base_url")
        vendors[name] = VendorConfig(
            name=name,
            base_url=str(raw["base_url"]).rstrip("/"),
            timeout_seconds=float(raw.get("timeout_seconds", 120)),
        )

    tenants = []
    seen = set()
    for raw in data.get("tenants") or []:
        tid = raw.get("id")
        if not tid or tid in seen:
            raise ConfigError(f"租户 id 缺失或重复: {tid!r}")
        seen.add(tid)
        agents = {}
        for aname, araw in (raw.get("agents") or {}).items():
            vendor = araw.get("vendor")
            if vendor not in vendors:
                raise ConfigError(f"租户 {tid} 的智能体 {aname} 使用了未配置的厂商 {vendor!r}")
            if not araw.get("app_key_env"):
                raise ConfigError(f"租户 {tid} 的智能体 {aname} 缺少 app_key_env")
            agents[aname] = AgentConfig(
                name=aname,
                vendor=vendor,
                app_key_env=araw["app_key_env"],
                description=araw.get("description", ""),
            )
        key_hash = str(raw.get("api_key_sha256", "")).lower()
        if len(key_hash) != 64:
            raise ConfigError(f"租户 {tid} 的 api_key_sha256 无效")
        tenants.append(Tenant(id=tid, name=raw.get("name", tid), api_key_sha256=key_hash, agents=agents))

    return Settings(tenants=tenants, vendors=vendors)


def load_settings(path: str | os.PathLike | None = None) -> Settings:
    path = Path(path or os.environ.get("FDE_TENANTS_FILE", "config/tenants.yaml"))
    if not path.exists():
        raise ConfigError(f"找不到配置文件 {path}，可从 config/tenants.example.yaml 复制")
    with path.open(encoding="utf-8") as f:
        return parse_settings(yaml.safe_load(f) or {})
