"""租户 API Key 工具：生成新 Key 并打印其 SHA-256，供写入 tenants.yaml。"""

from __future__ import annotations

import hashlib
import secrets
import sys


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def new_key() -> str:
    return "fde_" + secrets.token_urlsafe(32)


def main(argv: list[str]) -> int:
    if argv[:1] == ["new"]:
        key = new_key()
        print(f"API Key（只显示一次，发给客户）: {key}")
        print(f"api_key_sha256（写入 tenants.yaml）: {hash_key(key)}")
        return 0
    if argv[:1] == ["hash"] and len(argv) == 2:
        print(hash_key(argv[1]))
        return 0
    print("用法: python -m gateway.keys new | hash <key>")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
