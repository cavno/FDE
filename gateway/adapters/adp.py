"""腾讯云智能体开发平台（ADP）对话接口适配器。

对接的是 ADP 新版 HTTP SSE 对话接口 POST {base_url}/adp/v2/chat：
https://www.tencentcloud.com/zh/document/product/1254/81449
鉴权方式是请求体里的 AppKey（应用发布后在「调用信息」中获取）。
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from ..sse import parse_sse
from .base import ChatEvent, ChatRequest, VendorError

CHAT_PATH = "/adp/v2/chat"
# 这些消息类型不是给最终用户看的回复正文（例如思考过程、工具调用）。
NON_REPLY_MESSAGE_TYPES = {"thought", "tool_call", "tool_result"}


class ADPAdapter:
    def __init__(self, base_url: str, client: httpx.AsyncClient, timeout_seconds: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self.client = client
        self.timeout = timeout_seconds

    def build_body(self, req: ChatRequest) -> dict[str, Any]:
        contents: list[dict[str, Any]] = [{"Type": "text", "Text": req.message}]
        body: dict[str, Any] = {
            "RequestId": req.request_id,
            "ConversationId": req.conversation_id,
            "AppKey": req.app_key,
            "VisitorId": req.visitor_id,
            "Contents": contents,
            "Incremental": True,
            "Stream": "enable",
        }
        return body

    async def chat(self, req: ChatRequest) -> AsyncIterator[ChatEvent]:
        body = self.build_body(req)
        async with self.client.stream(
            "POST",
            self.base_url + CHAT_PATH,
            json=body,
            headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
            timeout=self.timeout,
        ) as resp:
            if resp.status_code != 200:
                detail = (await resp.aread()).decode("utf-8", "replace")[:500]
                raise VendorError(f"http_{resp.status_code}", detail or "ADP 返回非 200")
            async for event in self._translate(parse_sse(resp.aiter_lines())):
                yield event

    async def _translate(self, messages) -> AsyncIterator[ChatEvent]:
        message_types: dict[str, str] = {}
        buffers: dict[tuple[str, int], str] = {}
        order: list[tuple[str, int]] = []
        final_reply: str | None = None
        usage: dict[str, Any] | None = None
        finished = False

        def is_reply(message_id: str) -> bool:
            return message_types.get(message_id, "reply") not in NON_REPLY_MESSAGE_TYPES

        async for msg in messages:
            if msg.data.strip() == "[DONE]" or msg.event == "done":
                break
            try:
                data = json.loads(msg.data) if msg.data else {}
            except json.JSONDecodeError:
                continue
            etype = msg.event if msg.event != "message" else data.get("Type", "")

            if etype == "error":
                err = data.get("Error") or {}
                yield ChatEvent(
                    type="error",
                    code=str(err.get("Code", "adp_error")),
                    message=str(err.get("Message", "ADP 返回错误")),
                )
                return

            if etype == "message.added":
                m = data.get("Message") or {}
                if data.get("MessageId") or m.get("MessageId"):
                    message_types[data.get("MessageId") or m.get("MessageId")] = m.get("Type", "reply")

            elif etype in ("text.delta", "text.replace"):
                mid = data.get("MessageId", "")
                if not is_reply(mid):
                    continue
                key = (mid, int(data.get("ContentIndex", 0)))
                if key not in buffers:
                    buffers[key] = ""
                    order.append(key)
                text = data.get("Text", "")
                if etype == "text.delta":
                    buffers[key] += text
                    if text:
                        yield ChatEvent(type="delta", text=text)
                else:
                    buffers[key] = text
                    yield ChatEvent(type="replace", text="".join(buffers[k] for k in order))

            elif etype == "message.done":
                m = data.get("Message") or {}
                if m.get("Type", "reply") == "reply":
                    texts = [c.get("Text", "") for c in m.get("Contents") or [] if c.get("Type") == "text"]
                    if texts:
                        final_reply = (final_reply + "\n" if final_reply else "") + "".join(texts)

            elif etype == "reference.added":
                ref = data.get("Reference") or {}
                yield ChatEvent(type="reference", reference=_simplify_reference(ref))

            elif etype == "response.completed":
                r = data.get("Response") or {}
                usage = r.get("StatInfo")
                finished = True
                if r.get("Status") not in (None, "success"):
                    yield ChatEvent(type="error", code="adp_failed", message=str(r.get("StatusDesc") or r.get("Status")))
                    return

        if not finished and not buffers and final_reply is None:
            raise VendorError("adp_empty", "ADP 流在返回任何内容前结束")
        text = final_reply if final_reply is not None else "".join(buffers[k] for k in order)
        yield ChatEvent(type="done", text=text, usage=usage)


def _simplify_reference(ref: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "index": ref.get("Index"),
        "type": ref.get("Type"),
        "name": ref.get("Name"),
    }
    for key in ("DocRefer", "QaRefer", "WebSearchRefer", "GraphRAGRefer"):
        detail = ref.get(key)
        if isinstance(detail, dict):
            url = detail.get("Url") or detail.get("URL")
            if url:
                out["url"] = url
            break
    return {k: v for k, v in out.items() if v is not None}
