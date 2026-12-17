import json

import httpx
import pytest
from fastapi.testclient import TestClient

from gateway.app import create_app
from gateway.audit import AuditLog
from gateway.config import parse_settings
from gateway.portal.store import Store
from gateway.keys import hash_key

API_KEY = "test-key"


def sse(event: str, data) -> str:
    payload = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {payload}\n\n"


HAPPY_STREAM = "".join(
    [
        sse("request_ack", {"Type": "request_ack"}),
        sse("response.created", {"Type": "response.created", "Response": {"Status": "processing"}}),
        sse("message.added", {"Type": "message.added", "MessageId": "th_1", "Message": {"Type": "thought"}}),
        sse("text.delta", {"Type": "text.delta", "MessageId": "th_1", "ContentIndex": 0, "Text": "思考中"}),
        sse("message.added", {"Type": "message.added", "MessageId": "rpl_1", "Message": {"Type": "reply"}}),
        sse("text.delta", {"Type": "text.delta", "MessageId": "rpl_1", "ContentIndex": 0, "Text": "您好，"}),
        sse("text.delta", {"Type": "text.delta", "MessageId": "rpl_1", "ContentIndex": 0, "Text": "报销需要发票。"}),
        sse(
            "reference.added",
            {
                "Type": "reference.added",
                "MessageId": "rpl_1",
                "Reference": {"Index": 1, "Type": "doc", "Name": "报销制度.pdf", "DocRefer": {"Url": "https://x/doc"}},
            },
        ),
        sse(
            "message.done",
            {
                "Type": "message.done",
                "MessageId": "rpl_1",
                "Message": {"Type": "reply", "Status": "success", "Contents": [{"Type": "text", "Text": "您好，报销需要发票。"}]},
            },
        ),
        sse("response.completed", {"Type": "response.completed", "Response": {"Status": "success", "StatInfo": {"TokenCount": 42}}}),
        sse("done", "[DONE]"),
    ]
)


class FakeADP:
    def __init__(self, body: str = HAPPY_STREAM, status: int = 200):
        self.body = body
        self.status = status
        self.requests: list[dict] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append({"url": str(request.url), "json": json.loads(request.content)})
        return httpx.Response(self.status, text=self.body, headers={"content-type": "text/event-stream"})


@pytest.fixture
def settings():
    return parse_settings(
        {
            "vendors": {"adp": {"base_url": "https://adp.example/"}},
            "tenants": [
                {
                    "id": "acme",
                    "api_key_sha256": hash_key(API_KEY),
                    "agents": {"kb-qa": {"vendor": "adp", "app_key_env": "ACME_APPKEY", "description": "知识库"}},
                }
            ],
        }
    )


@pytest.fixture
def make_client(settings, monkeypatch, tmp_path):
    monkeypatch.setenv("ACME_APPKEY", "secret-appkey")

    def _make(fake: FakeADP):
        http = httpx.AsyncClient(transport=httpx.MockTransport(fake.handler))
        audit = AuditLog(tmp_path / "audit.jsonl")
        app = create_app(settings=settings, client=http, audit=audit, store=Store(None))
        return TestClient(app), tmp_path / "audit.jsonl"

    return _make


AUTH = {"Authorization": f"Bearer {API_KEY}"}
