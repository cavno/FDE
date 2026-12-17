"""门户接口：客户视角与超管视角。

客户接口不返回任何厂商信息（厂商名、厂商产品、密钥、成本）；
这些字段只出现在 /api/admin/* 中。
"""

from __future__ import annotations

import os
import re
import time
import uuid
from collections.abc import Callable
from typing import Any

import httpx
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from ..adapters import ChatRequest, VendorError
from ..adapters.adp import ADPAdapter
from ..app_helpers import conversation_key, visitor_key
from .store import SERVICE_STATES, Store, hash_password

COOKIE = "fde_portal"
VENDOR_FIELDS = ("vendor", "vendor_product", "app_key_env", "cost_note")
DEFAULT_ADP_BASE = "https://wss.lke.cloud.tencent.com"


class LoginIn(BaseModel):
    username: str
    password: str


class ApplyIn(BaseModel):
    service_id: str | None = None
    solution_id: str | None = None
    note: str = Field("", max_length=500)


class ChatIn(BaseModel):
    service_id: str
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: str | None = Field(None, max_length=128)


class ServiceIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=60)
    category: str = Field("智能体", max_length=20)
    summary: str = Field("", max_length=300)
    features: list[str] = []
    scenarios: list[str] = []
    direct_use_capable: bool = False
    vendor: str = Field("", max_length=40)
    vendor_product: str = Field("", max_length=80)
    app_key_env: str = Field("", max_length=80, pattern=r"^[A-Z0-9_]*$")
    cost_note: str = Field("", max_length=120)


class CustomerIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=60)
    type: str = Field("企业", pattern="^(企业|政府)$")
    contact: str = Field("", max_length=60)
    template: str | None = None
    admin_username: str = Field(..., min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_.-]+$")
    admin_password: str = Field(..., min_length=6, max_length=64)


class ConfigIn(BaseModel):
    services: dict[str, str]
    solutions: list[str]
    practices: list[str]


class DecisionIn(BaseModel):
    action: str = Field(..., pattern="^(approve|reject)$")
    enable_direct: bool = False
    reply: str = Field("", max_length=300)


def public_service(s: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in s.items() if k not in VENDOR_FIELDS}


def build_router(
    store: Store,
    get_client: Callable[[], httpx.AsyncClient],
    get_adp_base: Callable[[], str],
) -> APIRouter:
    r = APIRouter(prefix="/api")

    # ---------- 登录 ----------
    def current_user(fde_portal: str | None = Cookie(default=None)) -> dict[str, Any]:
        user = store.user_for(fde_portal)
        if not user:
            raise HTTPException(401, "请先登录")
        return user

    def customer_user(user=Depends(current_user)) -> dict[str, Any]:
        if user["role"] != "customer":
            raise HTTPException(403, "仅客户账号可用")
        return user

    def admin_user(user=Depends(current_user)) -> dict[str, Any]:
        if user["role"] != "admin":
            raise HTTPException(403, "仅超级管理员可用")
        return user

    def me_payload(user: dict[str, Any]) -> dict[str, Any]:
        out = {"username": user["username"], "display": user["display"], "role": user["role"]}
        if user["role"] == "customer":
            c = store.customer(user["customer_id"])
            out["customer"] = {"id": c["id"], "name": c["name"], "type": c["type"]}
        return out

    @r.get("/brand")
    def brand():
        return {"brand": os.environ.get("FDE_BRAND", "FDE 智能体服务平台")}

    @r.post("/login")
    def login(body: LoginIn, response: Response):
        result = store.login(body.username.strip(), body.password)
        if not result:
            raise HTTPException(401, "账号或密码错误")
        token, user = result
        response.set_cookie(COOKIE, token, httponly=True, samesite="lax", max_age=8 * 3600)
        return me_payload(user)

    @r.post("/logout")
    def logout(response: Response, fde_portal: str | None = Cookie(default=None)):
        store.logout(fde_portal)
        response.delete_cookie(COOKIE)
        return {"ok": True}

    @r.get("/me")
    def me(user=Depends(current_user)):
        return me_payload(user)

    # ---------- 客户视角 ----------
    def latest_app(customer_id: str, service_id: str) -> dict[str, Any] | None:
        apps = [a for a in store.data["applications"] if a["customer_id"] == customer_id and a["service_id"] == service_id]
        return apps[-1] if apps else None

    def customer_catalog(customer: dict[str, Any]) -> dict[str, Any]:
        states = customer["services"]
        services = []
        for s in store.data["services"]:
            state = states.get(s["id"], "hidden")
            if state == "hidden":
                continue
            app = latest_app(customer["id"], s["id"])
            services.append(public_service(s) | {"state": state, "application": app and {"status": app["status"], "reply": app.get("reply", "")}})
        visible = {s["id"] for s in services}
        solutions = [
            sol | {"services": [sid for sid in sol["services"] if sid in visible]}
            for sol in store.data["solutions"]
            if sol["id"] in customer["solutions"]
        ]
        sol_ids = {s["id"] for s in solutions}
        practices = [
            p | {"solution": p["solution"] if p["solution"] in sol_ids else None}
            for p in store.data["practices"]
            if p["id"] in customer["practices"]
        ]
        return {"services": services, "solutions": solutions, "practices": practices}

    @r.get("/catalog")
    def catalog(user=Depends(customer_user)):
        return customer_catalog(store.customer(user["customer_id"]))

    @r.get("/my")
    def my(user=Depends(customer_user)):
        c = store.customer(user["customer_id"])
        names = {s["id"]: s["name"] for s in store.data["services"]}
        apps = [
            {k: a[k] for k in ("id", "service_id", "status", "note", "reply", "created")} | {"service_name": names.get(a["service_id"], a["service_id"])}
            for a in store.data["applications"]
            if a["customer_id"] == c["id"]
        ]
        direct = [public_service(s) for s in store.data["services"] if c["services"].get(s["id"]) == "direct"]
        delivered = [
            public_service(s)
            for s in store.data["services"]
            if c["services"].get(s["id"]) == "apply" and (latest_app(c["id"], s["id"]) or {}).get("status") == "approved"
        ]
        members = [{"username": u["username"], "display": u["display"]} for u in store.data["users"] if u.get("customer_id") == c["id"]]
        return {"direct": direct, "delivered": delivered, "applications": list(reversed(apps)), "members": members}

    def create_application(customer: dict[str, Any], user: dict[str, Any], sid: str, note: str) -> dict[str, Any] | None:
        if customer["services"].get(sid) != "apply":
            return None
        current = latest_app(customer["id"], sid)
        if current and current["status"] in ("pending", "approved"):
            return None
        app = {
            "id": uuid.uuid4().hex[:12],
            "customer_id": customer["id"],
            "service_id": sid,
            "note": note,
            "status": "pending",
            "reply": "",
            "applicant": user["display"],
            "created": time.time(),
        }
        store.data["applications"].append(app)
        return app

    @r.post("/applications")
    def apply(body: ApplyIn, user=Depends(customer_user)):
        c = store.customer(user["customer_id"])
        with store.lock:
            if body.service_id:
                if c["services"].get(body.service_id) != "apply":
                    raise HTTPException(400, "该服务不可申请")
                app = create_application(c, user, body.service_id, body.note)
                if not app:
                    raise HTTPException(409, "已有处理中或已开通的申请")
                created = [app]
            elif body.solution_id:
                if body.solution_id not in c["solutions"]:
                    raise HTTPException(404, "方案不存在")
                sol = store.find("solutions", body.solution_id)
                created = [a for sid in sol["services"] if (a := create_application(c, user, sid, body.note or f"申请方案：{sol['name']}"))]
                if not created:
                    raise HTTPException(409, "方案内的服务都已申请、已开通或可直接使用")
            else:
                raise HTTPException(400, "缺少 service_id 或 solution_id")
            store.save()
        return {"created": len(created)}

    @r.post("/chat")
    async def chat(body: ChatIn, user=Depends(customer_user)):
        c = store.customer(user["customer_id"])
        if c["services"].get(body.service_id) != "direct":
            raise HTTPException(403, "该服务未开通直接使用")
        svc = store.find("services", body.service_id)
        conv = body.conversation_id or uuid.uuid4().hex
        app_key = os.environ.get(svc.get("app_key_env") or "", "")
        started = time.monotonic()
        if not app_key:
            text = (
                f"（演示模式）您好，我是「{svc['name']}」。这个服务还没有绑定后台应用，"
                "超级管理员在「服务目录」里填写应用密钥变量后，这里会返回真实回答。"
                f"\n\n您的问题是：{body.message}"
            )
            refs: list[dict[str, Any]] = []
            mode = "demo"
        else:
            adapter = ADPAdapter(get_adp_base(), get_client())
            req = ChatRequest(
                app_key=app_key,
                conversation_id=conversation_key(c["id"], svc["id"], conv),
                visitor_id=visitor_key(c["id"], user["username"]),
                request_id=uuid.uuid4().hex,
                message=body.message,
            )
            text, refs, mode = "", [], "live"
            try:
                async for ev in adapter.chat(req):
                    if ev.type == "reference":
                        refs.append(ev.reference)
                    elif ev.type == "error":
                        raise HTTPException(502, f"服务暂时不可用（{ev.code}）")
                    elif ev.type == "done":
                        text = ev.text
            except VendorError as e:
                raise HTTPException(502, f"服务暂时不可用（{e.code}）") from e
            except httpx.HTTPError as e:
                raise HTTPException(502, "服务暂时不可用（网络）") from e
        with store.lock:
            store.data["usage"].append(
                {"customer_id": c["id"], "service_id": svc["id"], "mode": mode, "ms": int((time.monotonic() - started) * 1000), "ts": time.time()}
            )
            store.save()
        return {"conversation_id": conv, "text": text, "references": refs, "mode": mode}

    # ---------- 超管视角 ----------
    @r.get("/admin/overview")
    def overview(_=Depends(admin_user)):
        d = store.data
        week = time.time() - 7 * 86400
        return {
            "customers": len(d["customers"]),
            "services": len(d["services"]),
            "enabled": sum(1 for c in d["customers"] for v in c["services"].values() if v != "hidden"),
            "pending": sum(1 for a in d["applications"] if a["status"] == "pending"),
            "usage_7d": sum(1 for u in d["usage"] if u["ts"] >= week),
        }

    @r.get("/admin/catalog")
    def admin_catalog(_=Depends(admin_user)):
        d = store.data
        return {"services": d["services"], "solutions": d["solutions"], "practices": d["practices"], "templates": list(d["templates"])}

    @r.get("/admin/templates")
    def templates(_=Depends(admin_user)):
        return store.data["templates"]

    def slug(name: str, kind: str) -> str:
        base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "item"
        sid = base
        while store.find(kind, sid):
            sid = f"{base}-{uuid.uuid4().hex[:4]}"
        return sid

    @r.post("/admin/services")
    def create_service(body: ServiceIn, _=Depends(admin_user)):
        with store.lock:
            svc = body.model_dump() | {"id": slug(body.name, "services")}
            store.data["services"].append(svc)
            store.save()
        return svc

    @r.put("/admin/services/{sid}")
    def update_service(sid: str, body: ServiceIn, _=Depends(admin_user)):
        with store.lock:
            svc = store.find("services", sid)
            if not svc:
                raise HTTPException(404, "服务不存在")
            svc.update(body.model_dump())
            if not svc["direct_use_capable"]:
                for c in store.data["customers"]:
                    if c["services"].get(sid) == "direct":
                        c["services"][sid] = "apply"
            store.save()
        return svc

    @r.get("/admin/customers")
    def customers(_=Depends(admin_user)):
        out = []
        for c in store.data["customers"]:
            states = list(c["services"].values())
            out.append(
                c
                | {
                    "counts": {
                        "apply": states.count("apply"),
                        "direct": states.count("direct"),
                        "pending": sum(1 for a in store.data["applications"] if a["customer_id"] == c["id"] and a["status"] == "pending"),
                    },
                    "users": [u["username"] for u in store.data["users"] if u.get("customer_id") == c["id"]],
                }
            )
        return out

    @r.post("/admin/customers")
    def create_customer(body: CustomerIn, _=Depends(admin_user)):
        with store.lock:
            if any(u["username"] == body.admin_username for u in store.data["users"]):
                raise HTTPException(409, "登录账号已存在")
            tpl = store.data["templates"].get(body.template or "", {"services": {}, "solutions": [], "practices": []})
            c = {
                "id": slug(body.admin_username, "customers"),
                "name": body.name,
                "type": body.type,
                "contact": body.contact,
                "services": dict(tpl["services"]),
                "solutions": list(tpl["solutions"]),
                "practices": list(tpl["practices"]),
            }
            store.data["customers"].append(c)
            store.data["users"].append(
                {
                    "username": body.admin_username,
                    "role": "customer",
                    "customer_id": c["id"],
                    "display": body.contact or body.name,
                    "password_hash": hash_password(body.admin_password),
                }
            )
            store.save()
        return c

    @r.put("/admin/customers/{cid}/config")
    def set_config(cid: str, body: ConfigIn, _=Depends(admin_user)):
        with store.lock:
            c = store.customer(cid)
            if not c:
                raise HTTPException(404, "客户不存在")
            services = {}
            for sid, state in body.services.items():
                svc = store.find("services", sid)
                if not svc or state not in SERVICE_STATES:
                    raise HTTPException(400, f"无效配置：{sid}={state}")
                if state == "direct" and not svc["direct_use_capable"]:
                    raise HTTPException(400, f"「{svc['name']}」不支持直接使用")
                if state != "hidden":
                    services[sid] = state
            for kind, ids in (("solutions", body.solutions), ("practices", body.practices)):
                if any(not store.find(kind, i) for i in ids):
                    raise HTTPException(400, f"无效的{kind}")
            c["services"], c["solutions"], c["practices"] = services, list(body.solutions), list(body.practices)
            store.save()
        return c

    @r.get("/admin/applications")
    def applications(_=Depends(admin_user)):
        names = {s["id"]: s for s in store.data["services"]}
        custs = {c["id"]: c["name"] for c in store.data["customers"]}
        out = []
        for a in reversed(store.data["applications"]):
            svc = names.get(a["service_id"], {})
            out.append(
                a
                | {
                    "service_name": svc.get("name", a["service_id"]),
                    "vendor_product": svc.get("vendor_product", ""),
                    "direct_use_capable": svc.get("direct_use_capable", False),
                    "customer_name": custs.get(a["customer_id"], a["customer_id"]),
                }
            )
        return out

    @r.post("/admin/applications/{aid}")
    def decide(aid: str, body: DecisionIn, _=Depends(admin_user)):
        with store.lock:
            app = next((a for a in store.data["applications"] if a["id"] == aid), None)
            if not app:
                raise HTTPException(404, "申请不存在")
            if app["status"] != "pending":
                raise HTTPException(409, "申请已处理")
            make_direct = body.action == "approve" and body.enable_direct
            if make_direct:
                svc = store.find("services", app["service_id"])
                if not svc or not svc["direct_use_capable"]:
                    raise HTTPException(400, "该服务不支持直接使用")
            app["status"] = "approved" if body.action == "approve" else "rejected"
            app["reply"] = body.reply
            app["decided"] = time.time()
            if make_direct:
                store.customer(app["customer_id"])["services"][app["service_id"]] = "direct"
            store.save()
        return app

    @r.post("/admin/reset")
    def reset(_=Depends(admin_user)):
        store.reset()
        return {"ok": True}

    return r
