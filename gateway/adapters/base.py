"""厂商适配器接口。新增厂商（如火山引擎 HiAgent）只需实现 VendorAdapter。"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any, Literal, Protocol

EventType = Literal["delta", "replace", "reference", "done", "error"]


@dataclass
class ChatRequest:
    app_key: str
    conversation_id: str
    visitor_id: str
    request_id: str
    message: str


@dataclass
class ChatEvent:
    """统一事件，对客户屏蔽各厂商的协议差异。

    - delta: 回复的增量文本（text）
    - replace: 厂商要求整体替换已输出的文本（text 为替换后的全文）
    - reference: 引用来源（reference）
    - done: 结束，text 为完整回复，usage 为用量
    - error: 出错（code、message）
    """

    type: EventType
    text: str = ""
    reference: dict[str, Any] | None = None
    usage: dict[str, Any] | None = None
    code: str | None = None
    message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"type": self.type}
        for key in ("text", "reference", "usage", "code", "message"):
            value = getattr(self, key)
            if value not in (None, "") or (key == "text" and self.type in ("delta", "replace", "done")):
                out[key] = value
        return out


class VendorError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


class VendorAdapter(Protocol):
    def chat(self, req: ChatRequest) -> AsyncIterator[ChatEvent]: ...
