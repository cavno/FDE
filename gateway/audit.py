"""调用审计：每次对话写一行 JSON，便于按客户统计用量和排障。不记录 AppKey。"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any


class AuditLog:
    def __init__(self, path: str | os.PathLike | None, record_content: bool = False):
        self.path = Path(path) if path else None
        self.record_content = record_content
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, **fields: Any) -> None:
        if not self.path:
            return
        if not self.record_content:
            fields.pop("question", None)
            fields.pop("answer", None)
        fields.setdefault("ts", time.time())
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(fields, ensure_ascii=False) + "\n")
