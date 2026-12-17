import pytest

from .conftest import FakeADP

VENDOR_WORDS = ("腾讯云", "ADP", "app_key_env", "vendor", "4,880")


def login(client, user, pw):
    r = client.post("/api/login", json={"username": user, "password": pw})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture
def portal(make_client):
    client, _ = make_client(FakeADP())
    with client:
        yield client


def test_login_required_and_bad_password(portal):
    assert portal.get("/api/catalog").status_code == 401
    assert portal.post("/api/login", json={"username": "mfg", "password": "x"}).status_code == 401


def test_customer_sees_only_enabled_items_and_no_vendor_info(portal):
    me = login(portal, "mfg", "demo123")
    assert me["customer"]["name"] == "华东某制造集团"
    cat = portal.get("/api/catalog").json()
    ids = {s["id"] for s in cat["services"]}
    assert ids == {"qa-assistant", "workflow-automation", "knowledge-base", "channels", "integration-api"}
    assert {s["id"] for s in cat["solutions"]} == {"internal-admin", "customer-service"}
    assert {p["id"] for p in cat["practices"]} == {"property", "medical-device"}
    raw = portal.get("/api/catalog").text + portal.get("/api/my").text
    for word in VENDOR_WORDS:
        assert word not in raw, word


def test_customer_cannot_use_admin_api(portal):
    login(portal, "gov", "demo123")
    assert portal.get("/api/admin/customers").status_code == 403


def test_apply_then_admin_approves_as_direct(portal):
    login(portal, "gov", "demo123")
    assert portal.post("/api/applications", json={"service_id": "qa-assistant", "note": "办事大厅"}).status_code == 200
    assert portal.post("/api/applications", json={"service_id": "qa-assistant"}).status_code == 409
    assert portal.post("/api/chat", json={"service_id": "qa-assistant", "message": "hi"}).status_code == 403
    # 未对该客户开放的服务不能申请
    assert portal.post("/api/applications", json={"service_id": "multi-agent"}).status_code == 400

    login(portal, "admin", "admin123")
    apps = portal.get("/api/admin/applications").json()
    assert apps[0]["customer_name"] == "某市政务服务中心" and apps[0]["status"] == "pending"
    r = portal.post(f"/api/admin/applications/{apps[0]['id']}", json={"action": "approve", "enable_direct": True, "reply": "已开通"})
    assert r.status_code == 200

    login(portal, "gov", "demo123")
    svc = next(s for s in portal.get("/api/catalog").json()["services"] if s["id"] == "qa-assistant")
    assert svc["state"] == "direct"
    r = portal.post("/api/chat", json={"service_id": "qa-assistant", "message": "公积金怎么提取"})
    assert r.status_code == 200 and r.json()["mode"] == "demo"


def test_solution_apply_creates_applications(portal):
    login(portal, "mfg", "demo123")
    r = portal.post("/api/applications", json={"solution_id": "internal-admin"})
    # internal-admin 含 qa-assistant(直接使用，不需申请)、workflow-automation、integration-api
    assert r.json() == {"created": 2}


def test_admin_config_hides_service(portal):
    login(portal, "admin", "admin123")
    r = portal.put(
        "/api/admin/customers/mfg/config",
        json={"services": {"qa-assistant": "direct", "workflow-automation": "hidden"}, "solutions": [], "practices": []},
    )
    assert r.status_code == 200
    bad = portal.put("/api/admin/customers/mfg/config", json={"services": {"channels": "direct"}, "solutions": [], "practices": []})
    assert bad.status_code == 400  # 不支持直接使用
    login(portal, "mfg", "demo123")
    cat = portal.get("/api/catalog").json()
    assert [s["id"] for s in cat["services"]] == ["qa-assistant"]
    assert cat["solutions"] == [] and cat["practices"] == []


def test_admin_creates_customer_from_template(portal):
    login(portal, "admin", "admin123")
    r = portal.post(
        "/api/admin/customers",
        json={"name": "某区行政服务局", "type": "政府", "contact": "张主任", "template": "政务标准包", "admin_username": "district", "admin_password": "secret1"},
    )
    assert r.status_code == 200
    login(portal, "district", "secret1")
    cat = portal.get("/api/catalog").json()
    assert {s["id"] for s in cat["services"]} == {"qa-assistant", "knowledge-base", "channels", "security-audit"}
    assert [s["id"] for s in cat["solutions"]] == ["gov-services"]


def test_direct_chat_calls_adp_when_bound(make_client, monkeypatch):
    fake = FakeADP()
    client, _ = make_client(fake)
    monkeypatch.setenv("MFG_QA_KEY", "real-appkey")
    with client:
        login(client, "admin", "admin123")
        svc = next(s for s in client.get("/api/admin/catalog").json()["services"] if s["id"] == "qa-assistant")
        svc["app_key_env"] = "MFG_QA_KEY"
        body = {k: v for k, v in svc.items() if k != "id"}
        assert client.put("/api/admin/services/qa-assistant", json=body).status_code == 200
        login(client, "mfg", "demo123")
        r = client.post("/api/chat", json={"service_id": "qa-assistant", "message": "怎么报销？"})
    assert r.status_code == 200
    assert r.json()["mode"] == "live" and r.json()["text"] == "您好，报销需要发票。"
    assert fake.requests[0]["json"]["AppKey"] == "real-appkey"
    assert fake.requests[0]["url"] == "https://adp.example/adp/v2/chat"
