"""中间壳网关的 HTTP 服务。

客户只看到统一的 /v1/chat 接口和自己的 API Key；
ADP 的 AppKey、地址等都保存在网关的服务端配置里。
"""

from __future__ import annotations

import json
import os
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from .adapters import ChatEvent, ChatRequest, VendorAdapter, VendorError
from .adapters.adp import ADPAdapter
from .audit import AuditLog
from .config import AgentConfig, ConfigError, Settings, Tenant, load_settings
from .sse import format_sse
from .app_helpers import conversation_key, visitor_key  # noqa: F401  (re-exported)
from .portal.api import build_router
from .portal.store import Store
from .portal.ui import PORTAL_HTML
from .ui import CONSOLE_HTML


class ChatIn(BaseModel):
    agent: str = Field(..., description="租户下的智能体名，如 kb-qa")
    message: str = Field(..., min_length=1, max_length=20000)
    user_id: str = Field(..., min_length=1, max_length=64, description="客户侧的用户标识")
    conversation_id: str | None = Field(None, max_length=128, description="客户侧会话 ID，不传则新建")
    stream: bool = True




def build_adapter(vendor: str, settings: Settings, client: httpx.AsyncClient) -> VendorAdapter:
    vc = settings.vendors[vendor]
    if vendor == "adp":
        return ADPAdapter(vc.base_url, client, vc.timeout_seconds)
    raise ConfigError(f"暂不支持的厂商 {vendor}")


def create_app(
    settings: Settings | None = None,
    client: httpx.AsyncClient | None = None,
    audit: AuditLog | None = None,
    store: Store | None = None,
) -> FastAPI:
    state: dict = {}
    portal_store = store or Store(os.environ.get("FDE_PORTAL_DATA", "data/portal.json"))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings is not None:
            state["settings"] = settings
        else:
            try:
                state["settings"] = load_settings()
            except ConfigError:
                # 没有租户配置时，门户仍可运行；/v1/* 接口没有可用租户。
                state["settings"] = Settings(tenants=[], vendors={})
        state["client"] = client or httpx.AsyncClient()
        state["audit"] = audit or AuditLog(
            os.environ.get("FDE_AUDIT_LOG"),
            record_content=os.environ.get("FDE_AUDIT_CONTENT") == "1",
        )
        yield
        if client is None:
            await state["client"].aclose()

    app = FastAPI(
        title="FDE 智能体服务门户",
        version="0.1.0",
        root_path=os.environ.get("FDE_ROOT_PATH", ""),
        lifespan=lifespan,
    )

    def current_tenant(authorization: str = Header(default="")) -> Tenant:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise HTTPException(401, "缺少 Bearer API Key")
        tenant = state["settings"].authenticate(token.strip())
        if tenant is None:
            raise HTTPException(401, "API Key 无效")
        return tenant

    def adp_base() -> str:
        vc = state["settings"].vendors.get("adp")
        return vc.base_url if vc else os.environ.get("FDE_ADP_BASE_URL", "https://wss.lke.cloud.tencent.com")

    app.include_router(build_router(portal_store, lambda: state["client"], adp_base))

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    async def portal():
        return PORTAL_HTML

    @app.get("/console", response_class=HTMLResponse, include_in_schema=False)
    async def console():
        return CONSOLE_HTML

    @app.get("/healthz")
    async def healthz():
        return {"ok": True}

    @app.get("/v1/agents")
    async def list_agents(tenant: Tenant = Depends(current_tenant)):
        return {
            "tenant": tenant.id,
            "agents": [{"name": a.name, "description": a.description} for a in tenant.agents.values()],
        }

    @app.post("/v1/chat")
    async def chat(body: ChatIn, tenant: Tenant = Depends(current_tenant)):
        agent: AgentConfig | None = tenant.agents.get(body.agent)
        if agent is None:
            raise HTTPException(404, f"智能体 {body.agent} 不存在")
        try:
            app_key = agent.app_key()
            adapter = build_adapter(agent.vendor, state["settings"], state["client"])
        except ConfigError as e:
            raise HTTPException(500, f"网关配置错误：{e}") from e

        client_conv = body.conversation_id or uuid.uuid4().hex
        request_id = uuid.uuid4().hex
        req = ChatRequest(
            app_key=app_key,
            conversation_id=conversation_key(tenant.id, agent.name, client_conv),
            visitor_id=visitor_key(tenant.id, body.user_id),
            request_id=request_id,
            message=body.message,
        )
        meta = {"conversation_id": client_conv, "request_id": request_id}

        async def run() -> AsyncIterator[ChatEvent]:
            started = time.monotonic()
            final: ChatEvent | None = None
            try:
                async for ev in adapter.chat(req):
                    if ev.type in ("done", "error"):
                        final = ev
                    yield ev
            except VendorError as e:
                final = ChatEvent(type="error", code=e.code, message=e.message)
                yield final
            except httpx.HTTPError as e:
                final = ChatEvent(type="error", code="upstream_unreachable", message=type(e).__name__)
                yield final
            finally:
                state["audit"].write(
                    tenant=tenant.id,
                    agent=agent.name,
                    vendor=agent.vendor,
                    request_id=request_id,
                    conversation_id=client_conv,
                    user_id=body.user_id,
                    status=final.type if final else "aborted",
                    error_code=final.code if final and final.type == "error" else None,
                    elapsed_ms=int((time.monotonic() - started) * 1000),
                    usage=final.usage if final else None,
                    question=body.message,
                    answer=final.text if final and final.type == "done" else None,
                )

        if body.stream:

            async def sse() -> AsyncIterator[str]:
                yield format_sse("meta", json.dumps(meta))
                async for ev in run():
                    yield format_sse(ev.type, json.dumps(ev.to_dict(), ensure_ascii=False))

            return StreamingResponse(sse(), media_type="text/event-stream")

        references = []
        async for ev in run():
            if ev.type == "reference":
                references.append(ev.reference)
            elif ev.type == "error":
                return JSONResponse(
                    status_code=502,
                    content={**meta, "error": {"code": ev.code, "message": ev.message}},
                )
            elif ev.type == "done":
                return {**meta, "text": ev.text, "references": references, "usage": ev.usage}
        return JSONResponse(status_code=502, content={**meta, "error": {"code": "no_answer", "message": "上游没有返回结果"}})

    return app


def app_factory() -> FastAPI:
    return create_app()
