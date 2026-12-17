# FDE 中间壳网关

把腾讯云智能体开发平台（ADP）等大厂的智能体能力，统一接入给我们的企业客户。
客户只对接这一个网关和自己的 API Key，看不到 ADP 的 AppKey 和控制台；
以后要换成或叠加火山引擎 HiAgent 等厂商，只需新增一个适配器，客户侧接口不变。

对接方案文档：<https://claude.ai/artifact/9qKPTMvhjuEG3QJhMmotKJ>

## 架构

```
客户系统 / 企业微信 / 网页
        │  POST /v1/chat（Bearer 客户 API Key）
        ▼
FDE 中间壳网关（本仓库）
  - 按 API Key 识别租户（客户）
  - 租户下的智能体 → 厂商 + 厂商密钥（环境变量）
  - 会话 ID、用户 ID 按租户隔离后转给厂商
  - 统一事件流：delta / replace / reference / done / error
  - 审计日志（JSONL，默认不记录问答内容）
        │  POST /adp/v2/chat（AppKey）
        ▼
腾讯云 ADP（公有云 / 云部署 / 私有化，地址可配）
```

## 目录

| 路径 | 说明 |
| --- | --- |
| `gateway/app.py` | HTTP 服务：`/healthz`、`/v1/agents`、`/v1/chat` |
| `gateway/adapters/adp.py` | ADP 新版 HTTP SSE 对话接口适配器 |
| `gateway/adapters/base.py` | 厂商适配器接口与统一事件 |
| `gateway/config.py` | 租户、厂商配置加载 |
| `gateway/keys.py` | 生成客户 API Key |
| `gateway/audit.py` | 审计日志 |
| `config/tenants.example.yaml` | 配置示例 |

## 本地运行

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
cp config/tenants.example.yaml config/tenants.yaml
cp .env.example .env            # 填入 ADP 应用的 AppKey
python -m gateway.keys new      # 生成客户 API Key，把哈希写进 tenants.yaml
set -a && . ./.env && set +a
uvicorn gateway.app:app_factory --factory --port 8080
```

调用示例：

```bash
curl -N http://localhost:8080/v1/chat \
  -H 'Authorization: Bearer <客户 API Key>' \
  -H 'Content-Type: application/json' \
  -d '{"agent":"kb-qa","user_id":"zhangsan","message":"差旅报销需要哪些材料？"}'
```

返回 SSE 事件：`meta`（会话 ID、请求 ID）→ 多个 `delta`（增量文本）→ `reference`（引用来源）→ `done`（完整回复和用量）。
传 `"stream": false` 则一次返回 JSON。同一会话继续追问时，带上 `meta` 里的 `conversation_id`。

## 接入 ADP 的准备

1. 在 ADP 控制台创建应用（知识库问答等），上传客户文档，调试后**发布**。
2. 在「应用发布 > 调用信息」中复制 AppKey，写入 `.env` 中对应的环境变量。
3. 确认对话接口域名：国内站默认 `https://wss.lke.cloud.tencent.com`，国际站为 `https://wss.lke.tencentcloud.com`，私有化部署改为客户环境的地址。**以控制台调用信息为准。**

接口参考：[ADP 对话端接口（HTTP SSE，新版）](https://www.tencentcloud.com/zh/document/product/1254/81449)

## 测试

```bash
pytest
```

测试用模拟的 ADP 事件流覆盖：鉴权、流式和非流式回复、思考过程过滤、引用、`text.replace`、ADP 报错和 HTTP 报错、会话按租户隔离、审计日志不含密钥。

## 部署

```bash
docker build -t fde-gateway .
docker run -p 8080:8080 --env-file .env \
  -v $PWD/config/tenants.yaml:/app/config/tenants.yaml:ro \
  -v $PWD/logs:/app/logs fde-gateway
```

生产环境请放在 HTTPS 反向代理之后，并只对客户的出口 IP 开放。

## 尚未包含

- 火山引擎 HiAgent 等其他厂商的适配器（接口已预留）
- 客户知识库文档的批量上传（走 ADP 云 API 3.0，`lke.tencentcloudapi.com`）
- 按租户限流和计费报表
