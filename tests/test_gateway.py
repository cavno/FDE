import json

from gateway.config import ConfigError, parse_settings

from .conftest import AUTH, FakeADP, sse


def parse_stream(text: str) -> list[tuple[str, dict]]:
    out = []
    for block in text.strip().split("\n\n"):
        lines = block.split("\n")
        event = lines[0].removeprefix("event: ")
        data = "\n".join(l.removeprefix("data: ") for l in lines[1:])
        out.append((event, json.loads(data)))
    return out


def test_requires_api_key(make_client):
    client, _ = make_client(FakeADP())
    with client:
        assert client.post("/v1/chat", json={"agent": "kb-qa", "message": "hi", "user_id": "u1"}).status_code == 401
        bad = {"Authorization": "Bearer wrong"}
        assert client.post("/v1/chat", json={"agent": "kb-qa", "message": "hi", "user_id": "u1"}, headers=bad).status_code == 401


def test_list_agents(make_client):
    client, _ = make_client(FakeADP())
    with client:
        r = client.get("/v1/agents", headers=AUTH)
    assert r.json() == {"tenant": "acme", "agents": [{"name": "kb-qa", "description": "知识库"}]}


def test_unknown_agent(make_client):
    client, _ = make_client(FakeADP())
    with client:
        r = client.post("/v1/chat", json={"agent": "nope", "message": "hi", "user_id": "u1"}, headers=AUTH)
    assert r.status_code == 404


def test_non_stream_chat_and_adp_request(make_client):
    fake = FakeADP()
    client, audit_path = make_client(fake)
    with client:
        r = client.post(
            "/v1/chat",
            json={"agent": "kb-qa", "message": "怎么报销？", "user_id": "u1", "conversation_id": "c1", "stream": False},
            headers=AUTH,
        )
    assert r.status_code == 200
    body = r.json()
    assert body["text"] == "您好，报销需要发票。"
    assert body["conversation_id"] == "c1"
    assert body["references"] == [{"index": 1, "type": "doc", "name": "报销制度.pdf", "url": "https://x/doc"}]
    assert body["usage"] == {"TokenCount": 42}

    sent = fake.requests[0]
    assert sent["url"] == "https://adp.example/adp/v2/chat"
    j = sent["json"]
    assert j["AppKey"] == "secret-appkey"
    assert j["Contents"] == [{"Type": "text", "Text": "怎么报销？"}]
    assert 32 <= len(j["ConversationId"]) <= 64
    assert 32 <= len(j["RequestId"]) <= 64

    record = json.loads(audit_path.read_text().strip())
    assert record["tenant"] == "acme" and record["status"] == "done"
    assert "secret-appkey" not in audit_path.read_text()
    assert "question" not in record


def test_stream_chat_hides_thoughts(make_client):
    client, _ = make_client(FakeADP())
    with client:
        r = client.post("/v1/chat", json={"agent": "kb-qa", "message": "hi", "user_id": "u1"}, headers=AUTH)
    events = parse_stream(r.text)
    names = [e for e, _ in events]
    assert names[0] == "meta"
    deltas = "".join(d["text"] for e, d in events if e == "delta")
    assert deltas == "您好，报销需要发票。"
    assert "思考中" not in r.text
    assert names[-1] == "done"


def test_same_conversation_maps_to_same_adp_id_per_tenant(make_client):
    fake = FakeADP()
    client, _ = make_client(fake)
    with client:
        for _ in range(2):
            client.post("/v1/chat", json={"agent": "kb-qa", "message": "hi", "user_id": "u1", "conversation_id": "c1", "stream": False}, headers=AUTH)
        client.post("/v1/chat", json={"agent": "kb-qa", "message": "hi", "user_id": "u1", "conversation_id": "c2", "stream": False}, headers=AUTH)
    ids = [r["json"]["ConversationId"] for r in fake.requests]
    assert ids[0] == ids[1] != ids[2]


def test_adp_error_event(make_client):
    body = sse("error", {"Type": "error", "Error": {"Code": 460004, "Message": "应用不存在"}})
    client, audit_path = make_client(FakeADP(body))
    with client:
        r = client.post("/v1/chat", json={"agent": "kb-qa", "message": "hi", "user_id": "u1", "stream": False}, headers=AUTH)
    assert r.status_code == 502
    assert r.json()["error"] == {"code": "460004", "message": "应用不存在"}
    assert json.loads(audit_path.read_text())["error_code"] == "460004"


def test_adp_http_error(make_client):
    client, _ = make_client(FakeADP("bad gateway", status=502))
    with client:
        r = client.post("/v1/chat", json={"agent": "kb-qa", "message": "hi", "user_id": "u1", "stream": False}, headers=AUTH)
    assert r.status_code == 502
    assert r.json()["error"]["code"] == "http_502"


def test_text_replace(make_client):
    body = "".join(
        [
            sse("text.delta", {"MessageId": "r", "ContentIndex": 0, "Text": "错字"}),
            sse("text.replace", {"MessageId": "r", "ContentIndex": 0, "Text": "正确的回答"}),
            sse("response.completed", {"Response": {"Status": "success"}}),
            sse("done", "[DONE]"),
        ]
    )
    client, _ = make_client(FakeADP(body))
    with client:
        r = client.post("/v1/chat", json={"agent": "kb-qa", "message": "hi", "user_id": "u1", "stream": False}, headers=AUTH)
    assert r.json()["text"] == "正确的回答"


def test_missing_appkey_env(make_client, monkeypatch):
    client, _ = make_client(FakeADP())
    monkeypatch.delenv("ACME_APPKEY")
    with client:
        r = client.post("/v1/chat", json={"agent": "kb-qa", "message": "hi", "user_id": "u1"}, headers=AUTH)
    assert r.status_code == 500


def test_config_rejects_unknown_vendor():
    import pytest

    with pytest.raises(ConfigError):
        parse_settings(
            {
                "vendors": {},
                "tenants": [{"id": "t", "api_key_sha256": "0" * 64, "agents": {"a": {"vendor": "adp", "app_key_env": "X"}}}],
            }
        )


def test_example_config_parses():
    import yaml

    with open("config/tenants.example.yaml", encoding="utf-8") as f:
        s = parse_settings(yaml.safe_load(f))
    assert s.authenticate("demo-key-change-me").id == "demo"


def test_console_and_healthz(make_client):
    client, _ = make_client(FakeADP())
    with client:
        h = client.get("/healthz")
        assert h.status_code == 200 and h.json() == {"ok": True}
        ui = client.get("/console")
        assert ui.status_code == 200
        assert "text/html" in ui.headers["content-type"]
        assert "FDE 中间壳网关" in ui.text
        portal = client.get("/")
        assert portal.status_code == 200 and "演示账号" in portal.text
        assert "/projects-shell.js" in ui.text

