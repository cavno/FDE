"""内置 Web 控制台与在线调试台（GET /）。

在独立运行或挂载于 /projects/fde/ 等子路径下时，均可使用相对路径访问
./healthz、./v1/agents、./v1/chat 与 ./docs，无需硬编码域名或前缀。
"""

from __future__ import annotations

CONSOLE_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>FDE 中间壳网关 · 企业智能体统一接入控制台</title>
  <style>
    :root {
      --bg: #FAF9F5;
      --surface: #FFFFFF;
      --surface-muted: #F3F1E8;
      --ink: #141413;
      --ink-muted: #5F5D56;
      --border: #E3E0D5;
      --accent: #C15F3C;
      --accent-soft: #F7EAE4;
      --ok: #1E7A55;
      --ok-soft: #E6F4ED;
      --warn: #B26A00;
      --warn-soft: #FDF3E2;
      --err: #B8372B;
      --err-soft: #FCECEB;
      --radius: 14px;
      --mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      --serif: "Noto Serif SC", "Songti SC", "STSong", Georgia, serif;
    }

    * { box-sizing: border-box; }

    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--sans);
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }

    body.cv-embedded {
      padding-top: 68px;
    }

    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }

    .wrap {
      max-width: 1120px;
      margin: 0 auto;
      padding: 36px 24px 64px;
    }

    .hero {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 20px;
      padding-bottom: 24px;
      border-bottom: 1px solid var(--border);
      margin-bottom: 28px;
    }

    .eyebrow {
      font-size: 12px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--accent);
      font-weight: 600;
      margin-bottom: 6px;
    }

    h1 {
      margin: 0 0 8px;
      font-family: var(--serif);
      font-size: clamp(26px, 3.6vw, 36px);
      line-height: 1.2;
      letter-spacing: -0.01em;
    }

    .lede {
      margin: 0;
      color: var(--ink-muted);
      max-width: 680px;
      font-size: 15px;
    }

    .hero-actions {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
    }

    .badge {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 7px 13px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 500;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink-muted);
    }

    .badge.ok {
      background: var(--ok-soft);
      border-color: #BFE2D1;
      color: var(--ok);
    }

    .badge.err {
      background: var(--err-soft);
      border-color: #F2C3BF;
      color: var(--err);
    }

    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: currentColor;
    }

    .btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 9px 16px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      font-size: 14px;
      font-weight: 500;
      font-family: inherit;
      cursor: pointer;
      transition: background 0.15s, border-color 0.15s, transform 0.05s;
    }

    .btn:hover { background: var(--surface-muted); text-decoration: none; }
    .btn:active { transform: translateY(1px); }
    .btn:disabled { opacity: 0.55; cursor: not-allowed; }

    .btn-primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #FFF;
    }

    .btn-primary:hover {
      background: #A94F30;
      border-color: #A94F30;
    }

    .btn-sm {
      padding: 6px 11px;
      font-size: 12.5px;
      border-radius: 8px;
    }

    .grid {
      display: grid;
      grid-template-columns: minmax(0, 1.35fr) minmax(0, 0.95fr);
      gap: 22px;
      align-items: start;
    }

    @media (max-width: 900px) {
      .grid { grid-template-columns: 1fr; }
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px 22px;
      box-shadow: 0 2px 10px rgba(20, 20, 19, 0.03);
    }

    .card + .card { margin-top: 18px; }

    .card-hd {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-bottom: 14px;
    }

    .card-title {
      margin: 0;
      font-size: 16px;
      font-weight: 600;
    }

    .card-sub {
      font-size: 12.5px;
      color: var(--ink-muted);
    }

    .field { margin-bottom: 13px; }
    .field:last-child { margin-bottom: 0; }

    label {
      display: block;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--ink-muted);
      margin-bottom: 5px;
    }

    input[type="text"],
    input[type="password"],
    select,
    textarea {
      width: 100%;
      padding: 9px 12px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--ink);
      font-size: 14px;
      font-family: inherit;
      outline: none;
      transition: border-color 0.15s, background 0.15s;
    }

    input:focus, select:focus, textarea:focus {
      border-color: var(--accent);
      background: #FFF;
    }

    textarea {
      resize: vertical;
      min-height: 84px;
    }

    .row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }

    @media (max-width: 560px) {
      .row { grid-template-columns: 1fr; }
    }

    .inline-group {
      display: flex;
      gap: 8px;
      align-items: center;
    }

    .inline-group input { flex: 1; }

    .agents-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 10px;
    }

    .agent-pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 5px 11px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--bg);
      font-size: 12.5px;
      cursor: pointer;
    }

    .agent-pill.active {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
      font-weight: 600;
    }

    .status-note {
      margin-top: 10px;
      padding: 9px 12px;
      border-radius: 10px;
      font-size: 13px;
      display: none;
    }

    .status-note.show { display: block; }
    .status-note.ok { background: var(--ok-soft); color: var(--ok); }
    .status-note.err { background: var(--err-soft); color: var(--err); }
    .status-note.warn { background: var(--warn-soft); color: var(--warn); }

    .chat-log {
      display: flex;
      flex-direction: column;
      gap: 12px;
      min-height: 210px;
      max-height: 440px;
      overflow-y: auto;
      padding: 14px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--bg);
      margin-bottom: 14px;
    }

    .chat-empty {
      margin: auto;
      text-align: center;
      color: var(--ink-muted);
      font-size: 13.5px;
      padding: 24px 12px;
    }

    .msg {
      padding: 11px 14px;
      border-radius: 12px;
      font-size: 14px;
      white-space: pre-wrap;
      word-break: break-word;
    }

    .msg-user {
      align-self: flex-end;
      max-width: 85%;
      background: var(--accent);
      color: #FFF;
    }

    .msg-bot {
      align-self: flex-start;
      max-width: 92%;
      background: var(--surface);
      border: 1px solid var(--border);
    }

    .msg-err {
      background: var(--err-soft);
      border-color: #F2C3BF;
      color: var(--err);
    }

    .msg-meta {
      margin-top: 8px;
      padding-top: 7px;
      border-top: 1px dashed var(--border);
      font-size: 12px;
      color: var(--ink-muted);
      font-family: var(--mono);
    }

    .refs {
      margin-top: 8px;
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }

    .ref-tag {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 2px 8px;
      border-radius: 6px;
      background: var(--surface-muted);
      font-size: 12px;
      color: var(--ink);
    }

    .controls-foot {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-top: 10px;
    }

    .check-label {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      font-size: 13px;
      color: var(--ink-muted);
      margin: 0;
      cursor: pointer;
    }

    .arch {
      font-family: var(--mono);
      font-size: 12px;
      line-height: 1.55;
      background: var(--surface-muted);
      border-radius: 10px;
      padding: 12px 14px;
      overflow-x: auto;
      margin: 0;
      color: var(--ink);
    }

    .ep-list {
      display: grid;
      gap: 9px;
      margin: 0;
      padding: 0;
      list-style: none;
    }

    .ep-item {
      display: flex;
      align-items: baseline;
      gap: 10px;
      padding: 9px 11px;
      border-radius: 10px;
      background: var(--bg);
      border: 1px solid var(--border);
      font-size: 13px;
    }

    .method {
      font-family: var(--mono);
      font-size: 11px;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 6px;
      background: var(--accent-soft);
      color: var(--accent);
      flex: none;
    }

    .method.get {
      background: var(--ok-soft);
      color: var(--ok);
    }

    .ep-path {
      font-family: var(--mono);
      font-weight: 600;
      color: var(--ink);
    }

    .ep-desc {
      color: var(--ink-muted);
      margin-left: auto;
      text-align: right;
      font-size: 12.5px;
    }

    pre.code {
      position: relative;
      margin: 0;
      padding: 13px 14px;
      border-radius: 10px;
      background: #1C1B19;
      color: #F5F3EC;
      font-family: var(--mono);
      font-size: 12px;
      line-height: 1.55;
      overflow-x: auto;
    }

    .checklist {
      margin: 0;
      padding-left: 18px;
      font-size: 13.5px;
      color: var(--ink-muted);
    }

    .checklist li { margin-bottom: 6px; }
    .checklist code {
      font-family: var(--mono);
      font-size: 12px;
      background: var(--surface-muted);
      padding: 1px 5px;
      border-radius: 5px;
      color: var(--ink);
    }
  </style>
</head>
<body>
  <div class="wrap">
    <header class="hero">
      <div>
        <div class="eyebrow">FDE · Enterprise Agent Gateway</div>
        <h1>FDE 中间壳网关</h1>
        <p class="lede">
          把腾讯云智能体开发平台（ADP）等大厂智能体能力统一封装给企业客户：多租户 API Key 鉴权、会话隔离、统一 SSE 事件流与无正文审计日志。
        </p>
      </div>
      <div class="hero-actions">
        <span class="badge" id="healthBadge"><span class="dot"></span><span id="healthText">检查网关状态…</span></span>
        <a class="btn" href="./docs" target="_blank" rel="noopener">OpenAPI 文档 ↗</a>
        <a class="btn" href="https://github.com/cavno/FDE" target="_blank" rel="noopener">GitHub ↗</a>
      </div>
    </header>

    <div class="grid">
      <div>
        <section class="card">
          <div class="card-hd">
            <h2 class="card-title">1. 租户鉴权与智能体发现</h2>
            <span class="card-sub">POST/GET 使用 Bearer API Key</span>
          </div>
          <div class="field">
            <label for="apiKey">客户 API Key（仅存于当前浏览器内存）</label>
            <div class="inline-group">
              <input id="apiKey" type="password" placeholder="输入 fde_... 客户 API Key" autocomplete="off" />
              <button class="btn btn-primary" id="btnAuth" type="button">验证并加载</button>
            </div>
          </div>
          <div id="authNote" class="status-note"></div>
          <div id="agentsBar" class="agents-bar"></div>
        </section>

        <section class="card">
          <div class="card-hd">
            <h2 class="card-title">2. 在线对话调试台（/v1/chat）</h2>
            <button class="btn btn-sm" id="btnNewConv" type="button">新建会话</button>
          </div>

          <div class="row" style="margin-bottom: 12px;">
            <div class="field" style="margin-bottom:0">
              <label for="agentInput">智能体名称 (agent)</label>
              <input id="agentInput" type="text" value="kb-qa" placeholder="如 kb-qa" />
            </div>
            <div class="field" style="margin-bottom:0">
              <label for="userInput">用户标识 (user_id)</label>
              <input id="userInput" type="text" value="demo-user" placeholder="客户侧 user_id" />
            </div>
          </div>

          <div class="field">
            <label for="convInput">会话 ID (conversation_id，留空自动新建)</label>
            <input id="convInput" type="text" placeholder="首次提问后自动回填以支持多轮追问" />
          </div>

          <div class="chat-log" id="chatLog">
            <div class="chat-empty">填写客户 API Key 后，即可在此测试 SSE 流式或非流式智能体对话。</div>
          </div>

          <div class="field">
            <label for="msgInput">提问内容 (message)</label>
            <textarea id="msgInput" placeholder="例如：差旅报销需要哪些材料？"></textarea>
          </div>

          <div class="controls-foot">
            <label class="check-label">
              <input id="streamToggle" type="checkbox" checked />
              启用 SSE 流式返回（<code>stream: true</code>）
            </label>
            <div class="inline-group">
              <button class="btn" id="btnClear" type="button">清空记录</button>
              <button class="btn btn-primary" id="btnSend" type="button">发送测试</button>
            </div>
          </div>
        </section>
      </div>

      <div>
        <section class="card">
          <div class="card-hd">
            <h2 class="card-title">网关接口一览</h2>
            <span class="card-sub" id="basePathLabel"></span>
          </div>
          <ul class="ep-list">
            <li class="ep-item">
              <span class="method get">GET</span>
              <span class="ep-path">./healthz</span>
              <span class="ep-desc">健康检查</span>
            </li>
            <li class="ep-item">
              <span class="method get">GET</span>
              <span class="ep-path">./v1/agents</span>
              <span class="ep-desc">当前租户可用智能体</span>
            </li>
            <li class="ep-item">
              <span class="method">POST</span>
              <span class="ep-path">./v1/chat</span>
              <span class="ep-desc">统一流式 / JSON 对话</span>
            </li>
          </ul>
        </section>

        <section class="card">
          <div class="card-hd">
            <h2 class="card-title">cURL 快速调用</h2>
            <button class="btn btn-sm" id="btnCopyCurl" type="button">复制命令</button>
          </div>
          <pre class="code" id="curlSnippet"></pre>
        </section>

        <section class="card">
          <div class="card-hd">
            <h2 class="card-title">架构与隔离边界</h2>
          </div>
          <pre class="arch">客户系统 / 企业微信 / 网页
  │ POST /v1/chat (Bearer 客户 API Key)
  ▼
FDE 中间壳网关
  · 按 API Key SHA-256 识别租户
  · 租户 + 智能体 → 厂商适配器 & 环境变量密钥
  · 会话 ID / 用户 ID 哈希隔离后转发
  · 统一事件流：meta / delta / replace / reference / done / error
  · JSONL 审计日志（默认不记录问答正文）
  │ POST /adp/v2/chat (AppKey)
  ▼
腾讯云 ADP（公有云 / 私有化，可扩展 HiAgent）</pre>
        </section>

        <section class="card">
          <div class="card-hd">
            <h2 class="card-title">接入腾讯云 ADP 检查项</h2>
          </div>
          <ol class="checklist">
            <li>在腾讯云 ADP 控制台发布应用，复制「应用发布 &gt; 调用信息」中的 <code>AppKey</code>。</li>
            <li>将 <code>AppKey</code> 写入服务端环境变量（如 <code>DEMO_KB_QA_APPKEY</code>），不入库、不下发客户端。</li>
            <li>使用 <code>python -m gateway.keys new</code> 为客户签发独立 API Key，仅将 SHA-256 写入 <code>tenants.yaml</code>。</li>
          </ol>
        </section>
      </div>
    </div>
  </div>

  <script>
    (function () {
      const basePath = window.location.pathname.endsWith('/')
        ? window.location.pathname
        : window.location.pathname + '/';
      const apiBase = window.location.origin + basePath.replace(/\/$/, '');

      const $ = (id) => document.getElementById(id);
      $('basePathLabel').textContent = basePath;

      function updateCurl() {
        const agent = $('agentInput').value.trim() || 'kb-qa';
        const userId = $('userInput').value.trim() || 'zhangsan';
        const snippet = [
          `curl -N ${apiBase}/v1/chat \\`,
          `  -H 'Authorization: Bearer <客户 API Key>' \\`,
          `  -H 'Content-Type: application/json' \\`,
          `  -d '{"agent":"${agent}","user_id":"${userId}","message":"差旅报销需要哪些材料？"}'`
        ].join('\n');
        $('curlSnippet').textContent = snippet;
      }
      updateCurl();
      $('agentInput').addEventListener('input', updateCurl);
      $('userInput').addEventListener('input', updateCurl);

      $('btnCopyCurl').addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText($('curlSnippet').textContent);
          $('btnCopyCurl').textContent = '已复制';
          setTimeout(() => { $('btnCopyCurl').textContent = '复制命令'; }, 1500);
        } catch (_) {}
      });

      async function checkHealth() {
        const badge = $('healthBadge');
        const text = $('healthText');
        try {
          const res = await fetch(basePath + 'healthz', { cache: 'no-store' });
          const data = await res.json();
          if (res.ok && data.ok) {
            badge.className = 'badge ok';
            text.textContent = '网关在线 · /healthz OK';
            return;
          }
          throw new Error('HTTP ' + res.status);
        } catch (err) {
          badge.className = 'badge err';
          text.textContent = '状态异常 · ' + err.message;
        }
      }
      checkHealth();

      function showAuthNote(kind, msg) {
        const el = $('authNote');
        el.className = 'status-note show ' + kind;
        el.textContent = msg;
      }

      async function loadAgents() {
        const key = $('apiKey').value.trim();
        if (!key) {
          showAuthNote('warn', '请先输入客户 API Key。');
          return;
        }
        $('btnAuth').disabled = true;
        try {
          const res = await fetch(basePath + 'v1/agents', {
            headers: { 'Authorization': 'Bearer ' + key }
          });
          const data = await res.json().catch(() => ({}));
          if (!res.ok) {
            showAuthNote('err', `鉴权失败（HTTP ${res.status}）：${data.detail || '请检查 API Key'}`);
            $('agentsBar').innerHTML = '';
            return;
          }
          const agents = data.agents || [];
          showAuthNote('ok', `已连接租户：${data.tenant}（共 ${agents.length} 个智能体）`);
          const bar = $('agentsBar');
          bar.innerHTML = '';
          agents.forEach((a, idx) => {
            const btn = document.createElement('button');
            btn.type = 'button';
            btn.className = 'agent-pill' + (idx === 0 ? ' active' : '');
            btn.textContent = a.description ? `${a.name} · ${a.description}` : a.name;
            btn.addEventListener('click', () => {
              $('agentInput').value = a.name;
              updateCurl();
              bar.querySelectorAll('.agent-pill').forEach((p) => p.classList.remove('active'));
              btn.classList.add('active');
            });
            bar.appendChild(btn);
            if (idx === 0) {
              $('agentInput').value = a.name;
              updateCurl();
            }
          });
        } catch (err) {
          showAuthNote('err', '请求失败：' + err.message);
        } finally {
          $('btnAuth').disabled = false;
        }
      }

      $('btnAuth').addEventListener('click', loadAgents);
      $('apiKey').addEventListener('keydown', (e) => {
        if (e.key === 'Enter') loadAgents();
      });

      function clearEmpty() {
        const empty = $('chatLog').querySelector('.chat-empty');
        if (empty) empty.remove();
      }

      function appendMsg(cls, text) {
        clearEmpty();
        const div = document.createElement('div');
        div.className = 'msg ' + cls;
        div.textContent = text;
        $('chatLog').appendChild(div);
        $('chatLog').scrollTop = $('chatLog').scrollHeight;
        return div;
      }

      function appendRefs(parent, refs) {
        if (!refs || !refs.length) return;
        const wrap = document.createElement('div');
        wrap.className = 'refs';
        refs.forEach((r) => {
          const el = r.url ? document.createElement('a') : document.createElement('span');
          el.className = 'ref-tag';
          el.textContent = `[${r.index ?? '*'}] ${r.name || r.type || '引用'}`;
          if (r.url) {
            el.href = r.url;
            el.target = '_blank';
            el.rel = 'noopener';
          }
          wrap.appendChild(el);
        });
        parent.appendChild(wrap);
      }

      function appendMeta(parent, text) {
        const div = document.createElement('div');
        div.className = 'msg-meta';
        div.textContent = text;
        parent.appendChild(div);
      }

      $('btnNewConv').addEventListener('click', () => {
        $('convInput').value = '';
      });

      $('btnClear').addEventListener('click', () => {
        $('chatLog').innerHTML = '<div class="chat-empty">对话记录已清空。</div>';
      });

      async function sendChat() {
        const key = $('apiKey').value.trim();
        const agent = $('agentInput').value.trim();
        const userId = $('userInput').value.trim();
        const message = $('msgInput').value.trim();
        const convId = $('convInput').value.trim();
        const stream = $('streamToggle').checked;

        if (!key) {
          showAuthNote('warn', '发送前请先填写客户 API Key。');
          return;
        }
        if (!agent || !userId || !message) {
          showAuthNote('warn', '请填写智能体名称、用户标识与提问内容。');
          return;
        }

        appendMsg('msg-user', message);
        $('msgInput').value = '';
        const botEl = appendMsg('msg-bot', '等待网关响应…');
        const textNode = document.createElement('div');
        botEl.textContent = '';
        botEl.appendChild(textNode);

        $('btnSend').disabled = true;
        try {
          const payload = { agent, user_id: userId, message, stream };
          if (convId) payload.conversation_id = convId;

          const res = await fetch(basePath + 'v1/chat', {
            method: 'POST',
            headers: {
              'Authorization': 'Bearer ' + key,
              'Content-Type': 'application/json'
            },
            body: JSON.stringify(payload)
          });

          const ctype = res.headers.get('content-type') || '';
          if (!res.ok || !ctype.includes('text/event-stream')) {
            const data = await res.json().catch(() => ({}));
            if (!res.ok) {
              botEl.classList.add('msg-err');
              const errMsg = data.error
                ? `${data.error.code}: ${data.error.message}`
                : (data.detail || `HTTP ${res.status}`);
              textNode.textContent = '请求失败：' + errMsg;
              return;
            }
            if (data.conversation_id) $('convInput').value = data.conversation_id;
            textNode.textContent = data.text || '(空回复)';
            appendRefs(botEl, data.references);
            appendMeta(botEl, `conversation_id=${data.conversation_id || '-'} | usage=${JSON.stringify(data.usage || {})}`);
            return;
          }

          const reader = res.body.getReader();
          const decoder = new TextDecoder('utf-8');
          let buffer = '';
          let fullText = '';
          const refs = [];
          let metaInfo = {};

          while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });
            const blocks = buffer.split('\n\n');
            buffer = blocks.pop() || '';
            for (const block of blocks) {
              let evName = 'message';
              const dataLines = [];
              for (const line of block.split('\n')) {
                if (line.startsWith('event:')) evName = line.slice(6).trim();
                else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim());
              }
              if (!dataLines.length) continue;
              let evData = {};
              try { evData = JSON.parse(dataLines.join('\n')); } catch (_) { continue; }

              if (evName === 'meta') {
                metaInfo = evData;
                if (evData.conversation_id) $('convInput').value = evData.conversation_id;
              } else if (evName === 'delta') {
                fullText += evData.text || '';
                textNode.textContent = fullText;
              } else if (evName === 'replace') {
                fullText = evData.text || '';
                textNode.textContent = fullText;
              } else if (evName === 'reference' && evData.reference) {
                refs.push(evData.reference);
              } else if (evName === 'error') {
                botEl.classList.add('msg-err');
                textNode.textContent = `上游错误 [${evData.code || 'error'}]: ${evData.message || ''}`;
              } else if (evName === 'done') {
                if (evData.text) textNode.textContent = evData.text;
                appendRefs(botEl, refs);
                appendMeta(
                  botEl,
                  `conversation_id=${metaInfo.conversation_id || '-'} | request_id=${metaInfo.request_id || '-'} | usage=${JSON.stringify(evData.usage || {})}`
                );
              }
              $('chatLog').scrollTop = $('chatLog').scrollHeight;
            }
          }
        } catch (err) {
          botEl.classList.add('msg-err');
          textNode.textContent = '网络异常：' + err.message;
        } finally {
          $('btnSend').disabled = false;
        }
      }

      $('btnSend').addEventListener('click', sendChat);
      $('msgInput').addEventListener('keydown', (e) => {
        if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') sendChat();
      });
    })();
  </script>
  <script>
    if (window.location.pathname.indexOf('/projects/') === 0) {
      window.addEventListener('DOMContentLoaded', function () {
        if (document.getElementById('cavno-projects-shell')) return;
        var s = document.createElement('script');
        s.src = '/projects-shell.js';
        s.async = true;
        document.body.appendChild(s);
      });
    }
  </script>
</body>
</html>
"""
