"""门户前端：单页应用，客户视角与超管视角共用。

所有请求都用相对路径（./api/...），可独立运行，也可挂在 /projects/fde/ 等子路径下。
"""

from __future__ import annotations

PORTAL_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>智能体服务平台</title>
<style>
  :root {
    --bg: #FAF9F5; --surface: #FFFFFF; --muted: #F3F1E8; --ink: #141413; --ink2: #5F5D56;
    --border: #E3E0D5; --accent: #C15F3C; --accent-soft: #F7EAE4; --ok: #1E7A55; --ok-soft: #E6F4ED;
    --warn: #B26A00; --warn-soft: #FDF3E2; --err: #B8372B; --err-soft: #FCECEB; --radius: 12px;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--sans); line-height: 1.6; -webkit-font-smoothing: antialiased; }
  body.cv-embedded { padding-top: 68px; }
  a { color: var(--accent); text-decoration: none; cursor: pointer; }
  a:hover { text-decoration: underline; }
  button { font: inherit; cursor: pointer; border-radius: 8px; border: 1px solid var(--border); background: var(--surface); color: var(--ink); padding: 7px 14px; }
  button:hover { border-color: var(--ink2); }
  button.primary { background: var(--accent); border-color: var(--accent); color: #fff; }
  button.primary:hover { filter: brightness(0.95); }
  button.ghost { background: transparent; }
  button:disabled { opacity: .5; cursor: not-allowed; }
  input, select, textarea { font: inherit; padding: 8px 10px; border: 1px solid var(--border); border-radius: 8px; background: var(--surface); color: var(--ink); width: 100%; }
  textarea { resize: vertical; min-height: 72px; }
  label { display: block; font-size: 13px; color: var(--ink2); margin: 12px 0 4px; }
  header.top { background: var(--surface); border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 5; }
  body.cv-embedded header.top { top: 68px; }
  .top-in { max-width: 1160px; margin: 0 auto; padding: 0 24px; display: flex; align-items: center; gap: 28px; height: 60px; }
  .brand { font-weight: 700; font-size: 17px; white-space: nowrap; display: flex; align-items: center; gap: 8px; }
  .brand .dot { width: 22px; height: 22px; border-radius: 6px; background: var(--accent); display: inline-block; }
  nav.main { display: flex; gap: 4px; flex: 1; overflow-x: auto; }
  nav.main a { color: var(--ink2); padding: 6px 12px; border-radius: 8px; white-space: nowrap; }
  nav.main a.on { color: var(--ink); background: var(--muted); font-weight: 600; text-decoration: none; }
  .who { display: flex; align-items: center; gap: 12px; font-size: 13px; color: var(--ink2); white-space: nowrap; }
  .tag { display: inline-block; font-size: 12px; padding: 1px 8px; border-radius: 999px; background: var(--muted); color: var(--ink2); }
  .tag.accent { background: var(--accent-soft); color: var(--accent); }
  .tag.ok { background: var(--ok-soft); color: var(--ok); }
  .tag.warn { background: var(--warn-soft); color: var(--warn); }
  .tag.err { background: var(--err-soft); color: var(--err); }
  main { max-width: 1160px; margin: 0 auto; padding: 28px 24px 64px; }
  h1 { font-size: 24px; margin: 0 0 4px; }
  h2 { font-size: 18px; margin: 28px 0 12px; }
  .sub { color: var(--ink2); margin: 0 0 20px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 16px; }
  .card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 18px 20px; display: flex; flex-direction: column; gap: 8px; }
  .card.click { cursor: pointer; transition: border-color .15s; }
  .card.click:hover { border-color: var(--accent); }
  .card h3 { margin: 0; font-size: 16px; }
  .card p { margin: 0; color: var(--ink2); font-size: 14px; }
  .card .foot { margin-top: auto; display: flex; justify-content: space-between; align-items: center; gap: 8px; padding-top: 8px; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .hero { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 28px; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap; }
  .stats { display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 12px; }
  .stat { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 16px 18px; }
  .stat b { display: block; font-size: 28px; }
  .stat span { color: var(--ink2); font-size: 13px; }
  table { width: 100%; border-collapse: collapse; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); overflow: hidden; font-size: 14px; }
  th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }
  th { background: var(--muted); font-weight: 600; color: var(--ink2); font-size: 13px; }
  tr:last-child td { border-bottom: 0; }
  .seg { display: inline-flex; border: 1px solid var(--border); border-radius: 8px; overflow: hidden; }
  .seg button { border: 0; border-radius: 0; padding: 5px 12px; font-size: 13px; background: var(--surface); }
  .seg button + button { border-left: 1px solid var(--border); }
  .seg button.on { background: var(--ink); color: #fff; }
  .seg button.on.apply { background: var(--warn); }
  .seg button.on.direct { background: var(--ok); }
  .row { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }
  .spacer { flex: 1; }
  .muted { color: var(--ink2); font-size: 13px; }
  .modal-bg { position: fixed; inset: 0; background: rgba(20,20,19,.35); display: flex; align-items: flex-start; justify-content: center; padding: 6vh 16px; z-index: 50; overflow-y: auto; }
  .modal { background: var(--surface); border-radius: 14px; width: min(620px, 100%); padding: 24px 26px; box-shadow: 0 10px 40px rgba(0,0,0,.15); }
  .modal h2 { margin-top: 0; }
  .modal .actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 20px; }
  .login { max-width: 400px; margin: 10vh auto; }
  .login .card { padding: 28px; }
  .demo-acc { display: grid; gap: 6px; margin-top: 16px; font-size: 13px; }
  .demo-acc a { display: flex; justify-content: space-between; padding: 6px 10px; border: 1px dashed var(--border); border-radius: 8px; color: var(--ink); }
  .chat { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); display: flex; flex-direction: column; height: 60vh; min-height: 380px; }
  .chat .log { flex: 1; overflow-y: auto; padding: 18px; display: flex; flex-direction: column; gap: 12px; }
  .msg { max-width: 80%; padding: 10px 14px; border-radius: 12px; white-space: pre-wrap; font-size: 14px; }
  .msg.me { align-self: flex-end; background: var(--accent-soft); }
  .msg.bot { align-self: flex-start; background: var(--muted); }
  .msg .refs { margin-top: 8px; font-size: 12px; color: var(--ink2); }
  .chat .input { border-top: 1px solid var(--border); padding: 12px; display: flex; gap: 8px; }
  .chat .input button { white-space: nowrap; flex: none; }
  .toast { position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%); background: var(--ink); color: #fff; padding: 10px 18px; border-radius: 10px; z-index: 99; font-size: 14px; }
  .toast.err { background: var(--err); }
  .check-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 6px 16px; }
  .check-list label { display: flex; gap: 8px; align-items: center; margin: 0; color: var(--ink); font-size: 14px; }
  .check-list input { width: auto; }
  .note { background: var(--warn-soft); color: var(--warn); border-radius: 8px; padding: 8px 12px; font-size: 13px; }
  ul.plain { margin: 4px 0 0; padding-left: 18px; color: var(--ink2); font-size: 14px; }
</style>
</head>
<body>
<div id="app"></div>
<script>
(function () {
  const base = window.location.pathname.replace(/[^/]*$/, '');
  const app = document.getElementById('app');
  let me = null, brand = '智能体服务平台';

  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = (t) => t ? new Date(t * 1000).toLocaleString('zh-CN', { hour12: false }) : '';

  async function api(path, opts) {
    opts = opts || {};
    const res = await fetch(base + 'api/' + path, {
      method: opts.method || 'GET',
      headers: opts.body ? { 'Content-Type': 'application/json' } : {},
      body: opts.body ? JSON.stringify(opts.body) : undefined,
      credentials: 'same-origin',
    });
    let data = null;
    try { data = await res.json(); } catch (e) { /* empty */ }
    if (res.status === 401 && path !== 'login' && path !== 'me') { me = null; render(); throw new Error('请先登录'); }
    if (!res.ok) {
      const d = data && data.detail;
      throw new Error(typeof d === 'string' ? d : (Array.isArray(d) ? '填写内容不符合要求' : '请求失败（' + res.status + '）'));
    }
    return data;
  }

  function toast(text, err) {
    document.querySelectorAll('.toast').forEach((t) => t.remove());
    const el = document.createElement('div');
    el.className = 'toast' + (err ? ' err' : '');
    el.textContent = text;
    document.body.appendChild(el);
    setTimeout(() => el.remove(), 2600);
  }

  function modal(html, onMount) {
    const bg = document.createElement('div');
    bg.className = 'modal-bg';
    bg.innerHTML = '<div class="modal">' + html + '</div>';
    bg.addEventListener('click', (e) => { if (e.target === bg) bg.remove(); });
    document.body.appendChild(bg);
    bg.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', () => bg.remove()));
    if (onMount) onMount(bg, () => bg.remove());
    return bg;
  }

  const STATE_LABEL = { hidden: '隐藏', apply: '申请开通', direct: '直接使用' };
  const APP_LABEL = { pending: ['申请中', 'warn'], approved: ['已开通', 'ok'], rejected: ['未通过', 'err'] };

  function serviceBadge(s) {
    if (s.state === 'direct') return '<span class="tag ok">可直接使用</span>';
    const a = s.application;
    if (a && APP_LABEL[a.status]) return '<span class="tag ' + APP_LABEL[a.status][1] + '">' + APP_LABEL[a.status][0] + '</span>';
    return '<span class="tag accent">可申请开通</span>';
  }

  // ---------------- 外框 ----------------
  function shell(navItems, current, body) {
    const who = me.role === 'admin'
      ? '<span class="tag accent">超级管理员</span> ' + esc(me.display)
      : esc(me.customer.name) + ' · ' + esc(me.display);
    app.innerHTML =
      '<header class="top"><div class="top-in">' +
      '<div class="brand"><span class="dot"></span>' + esc(brand) + '</div>' +
      '<nav class="main">' + navItems.map((n) => '<a href="#' + n[0] + '" class="' + (current === n[0] ? 'on' : '') + '">' + n[1] + '</a>').join('') + '</nav>' +
      '<div class="who">' + who + '<a id="logout">退出</a></div>' +
      '</div></header><main id="main">' + body + '</main>';
    document.getElementById('logout').onclick = async () => { await api('logout', { method: 'POST' }); me = null; location.hash = ''; render(); };
  }

  // ---------------- 登录 ----------------
  function renderLogin() {
    app.innerHTML =
      '<div class="login"><div class="card">' +
      '<div class="brand" style="font-size:20px"><span class="dot"></span>' + esc(brand) + '</div>' +
      '<p class="muted">面向企业与政府机构的智能体服务平台</p>' +
      '<label>账号</label><input id="u" autocomplete="username" />' +
      '<label>密码</label><input id="p" type="password" autocomplete="current-password" />' +
      '<div style="margin-top:18px"><button class="primary" id="go" style="width:100%">登录</button></div>' +
      '<div class="demo-acc"><span class="muted">演示账号（点击填入）</span>' +
      '<a data-u="mfg" data-p="demo123"><span>华东某制造集团（企业客户）</span><span class="muted">mfg / demo123</span></a>' +
      '<a data-u="gov" data-p="demo123"><span>某市政务服务中心（政府客户）</span><span class="muted">gov / demo123</span></a>' +
      '<a data-u="admin" data-p="admin123"><span>我方超级管理员</span><span class="muted">admin / admin123</span></a>' +
      '</div></div></div>';
    const go = async () => {
      try {
        me = await api('login', { method: 'POST', body: { username: document.getElementById('u').value, password: document.getElementById('p').value } });
        location.hash = me.role === 'admin' ? '#/admin' : '#/home';
        render();
      } catch (e) { toast(e.message, true); }
    };
    document.getElementById('go').onclick = go;
    document.getElementById('p').addEventListener('keydown', (e) => { if (e.key === 'Enter') go(); });
    app.querySelectorAll('.demo-acc a').forEach((a) => a.onclick = () => {
      document.getElementById('u').value = a.dataset.u; document.getElementById('p').value = a.dataset.p;
    });
  }

  // ---------------- 客户视角 ----------------
  const CNAV = [['/home', '首页'], ['/services', '产品与服务'], ['/solutions', '解决方案'], ['/practices', '最佳实践'], ['/my', '我的服务']];

  function serviceCard(s) {
    return '<div class="card click" data-svc="' + esc(s.id) + '"><div class="row"><h3>' + esc(s.name) + '</h3><span class="spacer"></span>' + serviceBadge(s) + '</div>' +
      '<p>' + esc(s.summary) + '</p><div class="foot"><span class="tag">' + esc(s.category) + '</span><a>查看详情</a></div></div>';
  }

  function bindServiceCards(root, cat) {
    root.querySelectorAll('[data-svc]').forEach((el) => el.onclick = () => openService(cat.services.find((s) => s.id === el.dataset.svc)));
  }

  function openService(s) {
    let action = '';
    if (s.state === 'direct') action = '<button class="primary" data-use>立即使用</button>';
    else if (s.application && s.application.status === 'pending') action = '<button disabled>申请处理中</button>';
    else if (s.application && s.application.status === 'approved') action = '<button disabled>已开通，由我方交付</button>';
    else action = '<button class="primary" data-apply>申请开通</button>';
    modal(
      '<div class="row"><h2 style="margin:0">' + esc(s.name) + '</h2><span class="spacer"></span>' + serviceBadge(s) + '</div>' +
      '<p class="muted">' + esc(s.category) + '</p><p>' + esc(s.summary) + '</p>' +
      '<b>主要能力</b><ul class="plain">' + (s.features || []).map((f) => '<li>' + esc(f) + '</li>').join('') + '</ul>' +
      '<p style="margin-top:12px"><b>适用场景</b></p><div class="chips">' + (s.scenarios || []).map((f) => '<span class="tag">' + esc(f) + '</span>').join('') + '</div>' +
      (s.application && s.application.reply ? '<p class="note" style="margin-top:14px">平台回复：' + esc(s.application.reply) + '</p>' : '') +
      (s.state === 'apply' && !(s.application && ['pending', 'approved'].includes(s.application.status)) ? '<label>申请说明（选填）</label><textarea id="note" placeholder="例如：使用部门、预计人数、希望上线时间"></textarea>' : '') +
      '<div class="actions"><button data-close>关闭</button>' + action + '</div>',
      (bg, close) => {
        const a = bg.querySelector('[data-apply]');
        if (a) a.onclick = async () => {
          try { await api('applications', { method: 'POST', body: { service_id: s.id, note: bg.querySelector('#note').value } }); close(); toast('申请已提交，我们会尽快为您开通'); route(); }
          catch (e) { toast(e.message, true); }
        };
        const u = bg.querySelector('[data-use]');
        if (u) u.onclick = () => { close(); location.hash = '#/use/' + s.id; };
      });
  }

  async function cHome() {
    const cat = await api('catalog');
    const direct = cat.services.filter((s) => s.state === 'direct');
    shell(CNAV, '/home',
      '<div class="hero"><div><h1>您好，' + esc(me.customer.name) + '</h1><p class="sub" style="margin:0">这里是为贵' + (me.customer.type === '政府' ? '单位' : '公司') + '开放的智能体产品与解决方案。</p></div>' +
      '<div class="row">' + (direct.length ? '<button class="primary" onclick="location.hash=\'#/use/' + esc(direct[0].id) + '\'">打开「' + esc(direct[0].name) + '」</button>' : '') + '<button onclick="location.hash=\'#/my\'">我的服务</button></div></div>' +
      '<div class="stats" style="margin:16px 0">' +
      '<div class="stat"><b>' + cat.services.length + '</b><span>可用产品与服务</span></div>' +
      '<div class="stat"><b>' + direct.length + '</b><span>可直接使用</span></div>' +
      '<div class="stat"><b>' + cat.services.filter((s) => s.application && s.application.status === 'pending').length + '</b><span>申请处理中</span></div>' +
      '<div class="stat"><b>' + cat.solutions.length + '</b><span>推荐解决方案</span></div></div>' +
      '<h2>推荐服务</h2><div class="grid" id="svcs">' + cat.services.slice(0, 3).map(serviceCard).join('') + '</div>' +
      (cat.solutions.length ? '<h2>推荐方案</h2><div class="grid">' + cat.solutions.slice(0, 3).map((x) => solutionCard(x, cat)).join('') + '</div>' : ''));
    bindServiceCards(document.getElementById('main'), cat);
    bindSolutionButtons(cat);
  }

  async function cServices() {
    const cat = await api('catalog');
    const cats = [...new Set(cat.services.map((s) => s.category))];
    shell(CNAV, '/services',
      '<h1>产品与服务</h1><p class="sub">以下为贵机构可使用或可申请的服务。如需其他服务，请联系您的客户经理。</p>' +
      (cats.length ? cats.map((c) => '<h2>' + esc(c) + '</h2><div class="grid">' + cat.services.filter((s) => s.category === c).map(serviceCard).join('') + '</div>').join('') : '<p class="muted">暂无开放的服务。</p>'));
    bindServiceCards(document.getElementById('main'), cat);
  }

  function solutionCard(x, cat) {
    const names = x.services.map((id) => (cat.services.find((s) => s.id === id) || {}).name).filter(Boolean);
    return '<div class="card"><h3>' + esc(x.name) + '</h3><span class="muted">适用：' + esc(x.audience) + '</span><p>' + esc(x.summary) + '</p>' +
      '<div class="chips">' + names.map((n) => '<span class="tag">' + esc(n) + '</span>').join('') + '</div>' +
      '<div class="foot"><span></span><button data-sol="' + esc(x.id) + '">申请此方案</button></div></div>';
  }

  function bindSolutionButtons() {
    document.querySelectorAll('[data-sol]').forEach((b) => b.onclick = async () => {
      try { const r = await api('applications', { method: 'POST', body: { solution_id: b.dataset.sol } }); toast('已提交 ' + r.created + ' 项服务的开通申请'); route(); }
      catch (e) { toast(e.message, true); }
    });
  }

  async function cSolutions() {
    const cat = await api('catalog');
    shell(CNAV, '/solutions', '<h1>解决方案</h1><p class="sub">按场景组合好的服务包，可一键申请方案内的全部服务。</p>' +
      (cat.solutions.length ? '<div class="grid">' + cat.solutions.map((x) => solutionCard(x, cat)).join('') + '</div>' : '<p class="muted">暂无开放的解决方案。</p>'));
    bindSolutionButtons(cat);
  }

  async function cPractices() {
    const cat = await api('catalog');
    shell(CNAV, '/practices', '<h1>最佳实践</h1><p class="sub">同类机构的行业实践，供参考。</p>' +
      (cat.practices.length ? '<div class="grid">' + cat.practices.map((p) => {
        const sol = p.solution && cat.solutions.find((s) => s.id === p.solution);
        return '<div class="card"><div class="row"><span class="tag accent">' + esc(p.industry) + '</span><span class="tag">行业实践</span></div><h3>' + esc(p.title) + '</h3><p>' + esc(p.summary) + '</p>' +
          '<p><b style="color:var(--ink)">效果：</b>' + esc(p.results) + '</p>' +
          '<div class="foot"><span></span>' + (sol ? '<a href="#/solutions">相关方案：' + esc(sol.name) + '</a>' : '') + '</div></div>';
      }).join('') + '</div>' : '<p class="muted">暂无开放的最佳实践。</p>'));
  }

  async function cMy() {
    const my = await api('my');
    shell(CNAV, '/my', '<h1>我的服务</h1><p class="sub">已开通的服务和申请进度。</p>' +
      '<h2>可直接使用</h2>' + (my.direct.length ? '<div class="grid">' + my.direct.map((s) => '<div class="card"><h3>' + esc(s.name) + '</h3><p>' + esc(s.summary) + '</p><div class="foot"><span class="tag ok">已开通</span><button class="primary" onclick="location.hash=\'#/use/' + esc(s.id) + '\'">立即使用</button></div></div>').join('') + '</div>' : '<p class="muted">暂无。</p>') +
      '<h2>已开通（由我方交付）</h2>' + (my.delivered.length ? '<div class="grid">' + my.delivered.map((s) => '<div class="card"><h3>' + esc(s.name) + '</h3><p>' + esc(s.summary) + '</p><div class="foot"><span class="tag ok">已开通</span><span class="muted">如需调整请联系客户经理</span></div></div>').join('') + '</div>' : '<p class="muted">暂无。</p>') +
      '<h2>申请记录</h2>' + (my.applications.length ? '<table><tr><th>服务</th><th>提交时间</th><th>状态</th><th>平台回复</th></tr>' + my.applications.map((a) => '<tr><td>' + esc(a.service_name) + '</td><td>' + fmt(a.created) + '</td><td><span class="tag ' + APP_LABEL[a.status][1] + '">' + APP_LABEL[a.status][0] + '</span></td><td>' + esc(a.reply) + '</td></tr>').join('') + '</table>' : '<p class="muted">暂无申请。</p>') +
      '<h2>机构成员</h2><table><tr><th>账号</th><th>姓名</th></tr>' + my.members.map((m) => '<tr><td>' + esc(m.username) + '</td><td>' + esc(m.display) + '</td></tr>').join('') + '</table>');
  }

  const conversations = {};
  async function cUse(sid) {
    const cat = await api('catalog');
    const s = cat.services.find((x) => x.id === sid && x.state === 'direct');
    if (!s) { location.hash = '#/my'; return; }
    shell(CNAV, '/my', '<div class="row"><div><h1>' + esc(s.name) + '</h1><p class="sub">' + esc(s.summary) + '</p></div><span class="spacer"></span><button id="newc">新对话</button></div>' +
      '<div class="chat"><div class="log" id="log"><div class="msg bot">您好，请问有什么可以帮您？</div></div>' +
      '<div class="input"><input id="q" placeholder="输入问题，回车发送" /><button class="primary" id="send">发送</button></div></div>');
    const log = document.getElementById('log');
    const add = (cls, text) => { const d = document.createElement('div'); d.className = 'msg ' + cls; d.textContent = text; log.appendChild(d); log.scrollTop = log.scrollHeight; return d; };
    const send = async () => {
      const q = document.getElementById('q'); const text = q.value.trim(); if (!text) return;
      q.value = ''; add('me', text); const bot = add('bot', '思考中…');
      document.getElementById('send').disabled = true;
      try {
        const r = await api('chat', { method: 'POST', body: { service_id: sid, message: text, conversation_id: conversations[sid] } });
        conversations[sid] = r.conversation_id; bot.textContent = r.text;
        if (r.references && r.references.length) {
          const refs = document.createElement('div'); refs.className = 'refs';
          refs.textContent = '参考：' + r.references.map((x) => x.name).filter(Boolean).join('；'); bot.appendChild(refs);
        }
      } catch (e) { bot.textContent = e.message; bot.style.color = 'var(--err)'; }
      finally { document.getElementById('send').disabled = false; }
    };
    document.getElementById('send').onclick = send;
    document.getElementById('q').addEventListener('keydown', (e) => { if (e.key === 'Enter') send(); });
    document.getElementById('newc').onclick = () => { delete conversations[sid]; cUse(sid); };
  }

  // ---------------- 超管视角 ----------------
  const ANAV = [['/admin', '总览'], ['/admin/services', '服务目录'], ['/admin/customers', '客户管理'], ['/admin/applications', '开通申请']];

  async function aOverview() {
    const o = await api('admin/overview');
    const apps = (await api('admin/applications')).filter((a) => a.status === 'pending').slice(0, 5);
    shell(ANAV, '/admin', '<h1>总览</h1><p class="sub">只有我方超级管理员能看到这个后台，客户看不到厂商信息。</p>' +
      '<div class="stats">' +
      '<div class="stat"><b>' + o.customers + '</b><span>客户机构</span></div>' +
      '<div class="stat"><b>' + o.services + '</b><span>目录中的服务</span></div>' +
      '<div class="stat"><b>' + o.enabled + '</b><span>已对客户开放的服务项</span></div>' +
      '<div class="stat"><b>' + o.pending + '</b><span>待处理申请</span></div>' +
      '<div class="stat"><b>' + o.usage_7d + '</b><span>近 7 天使用次数</span></div></div>' +
      '<h2>待处理申请</h2>' + (apps.length ? appsTable(apps) : '<p class="muted">暂无待处理申请。</p>') +
      '<h2>演示数据</h2><p class="muted">把客户、配置和申请恢复成初始演示数据。</p><button id="reset">重置演示数据</button>');
    bindApps();
    document.getElementById('reset').onclick = async () => {
      if (!window.confirm('确定重置全部演示数据吗？')) return;
      await api('admin/reset', { method: 'POST' }); me = null; toast('已重置，请重新登录'); location.hash = ''; render();
    };
  }

  function appsTable(apps) {
    return '<table><tr><th>客户</th><th>服务</th><th>厂商产品</th><th>说明</th><th>提交时间</th><th>状态</th><th></th></tr>' + apps.map((a) =>
      '<tr><td>' + esc(a.customer_name) + '</td><td>' + esc(a.service_name) + '</td><td class="muted">' + esc(a.vendor_product) + '</td><td>' + esc(a.note) + '</td><td class="muted">' + fmt(a.created) + '</td>' +
      '<td><span class="tag ' + APP_LABEL[a.status][1] + '">' + APP_LABEL[a.status][0] + '</span></td>' +
      '<td>' + (a.status === 'pending' ? '<button data-app="' + esc(a.id) + '" data-direct="' + (a.direct_use_capable ? 1 : 0) + '" data-name="' + esc(a.customer_name + '：' + a.service_name) + '">处理</button>' : esc(a.reply)) + '</td></tr>').join('') + '</table>';
  }

  function bindApps() {
    document.querySelectorAll('[data-app]').forEach((b) => b.onclick = () => {
      const capable = b.dataset.direct === '1';
      modal('<h2>处理开通申请</h2><p>' + esc(b.dataset.name) + '</p>' +
        '<p class="muted">请先在厂商侧完成开通和交付，再在这里标记“已开通”。</p>' +
        (capable ? '<label style="display:flex;gap:8px;align-items:center;color:var(--ink)"><input type="checkbox" id="direct" style="width:auto" checked /> 同时改为“直接使用”，客户可在门户内使用</label>' : '') +
        '<label>回复客户（选填）</label><textarea id="reply"></textarea>' +
        '<div class="actions"><button data-close>取消</button><button data-act="reject">不通过</button><button class="primary" data-act="approve">已开通</button></div>',
        (bg, close) => bg.querySelectorAll('[data-act]').forEach((x) => x.onclick = async () => {
          try {
            const d = bg.querySelector('#direct');
            await api('admin/applications/' + b.dataset.app, { method: 'POST', body: { action: x.dataset.act, enable_direct: !!(d && d.checked && x.dataset.act === 'approve'), reply: bg.querySelector('#reply').value } });
            close(); toast('已处理'); route();
          } catch (e) { toast(e.message, true); }
        }));
    });
  }

  async function aApplications() {
    const apps = await api('admin/applications');
    shell(ANAV, '/admin/applications', '<h1>开通申请</h1><p class="sub">客户在门户中提交的申请。</p>' + (apps.length ? appsTable(apps) : '<p class="muted">暂无申请。</p>'));
    bindApps();
  }

  async function aServices() {
    const cat = await api('admin/catalog');
    shell(ANAV, '/admin/services', '<div class="row"><div><h1>服务目录</h1><p class="sub">对客户展示的名称与介绍，以及背后的厂商产品（仅超管可见）。</p></div><span class="spacer"></span><button class="primary" id="add">新增服务</button></div>' +
      '<table><tr><th>对客户的名称</th><th>类别</th><th>可直接使用</th><th>厂商 / 厂商产品</th><th>应用密钥变量</th><th>成本备注</th><th></th></tr>' +
      cat.services.map((s) => '<tr><td><b>' + esc(s.name) + '</b><div class="muted">' + esc(s.summary) + '</div></td><td>' + esc(s.category) + '</td><td>' + (s.direct_use_capable ? '<span class="tag ok">支持</span>' : '<span class="tag">需实施</span>') + '</td>' +
        '<td>' + esc(s.vendor) + '<div class="muted">' + esc(s.vendor_product) + '</div></td><td class="muted">' + (s.app_key_env ? esc(s.app_key_env) : '未绑定（演示回答）') + '</td><td class="muted">' + esc(s.cost_note) + '</td>' +
        '<td><button data-edit="' + esc(s.id) + '">编辑</button></td></tr>').join('') + '</table>');
    document.getElementById('add').onclick = () => editService(null);
    document.querySelectorAll('[data-edit]').forEach((b) => b.onclick = () => editService(cat.services.find((s) => s.id === b.dataset.edit)));
  }

  function editService(s) {
    s = s || { name: '', category: '智能体', summary: '', features: [], scenarios: [], direct_use_capable: false, vendor: '腾讯云', vendor_product: '', app_key_env: '', cost_note: '' };
    modal('<h2>' + (s.id ? '编辑服务' : '新增服务') + '</h2>' +
      '<label>对客户的名称</label><input id="f-name" value="' + esc(s.name) + '" />' +
      '<label>类别</label><input id="f-category" value="' + esc(s.category) + '" />' +
      '<label>简介</label><textarea id="f-summary">' + esc(s.summary) + '</textarea>' +
      '<label>主要能力（每行一条）</label><textarea id="f-features">' + esc((s.features || []).join('\n')) + '</textarea>' +
      '<label>适用场景（每行一条）</label><textarea id="f-scenarios">' + esc((s.scenarios || []).join('\n')) + '</textarea>' +
      '<label style="display:flex;gap:8px;align-items:center;color:var(--ink)"><input type="checkbox" id="f-direct" style="width:auto" ' + (s.direct_use_capable ? 'checked' : '') + ' /> 支持客户在门户内直接使用</label>' +
      '<p class="note" style="margin-top:16px">以下字段只在超管后台显示，客户看不到。</p>' +
      '<label>厂商</label><input id="f-vendor" value="' + esc(s.vendor) + '" />' +
      '<label>厂商产品</label><input id="f-vendor_product" value="' + esc(s.vendor_product) + '" />' +
      '<label>应用密钥环境变量名（如 ADP_QA_APPKEY，留空则直接使用时返回演示回答）</label><input id="f-app_key_env" value="' + esc(s.app_key_env) + '" />' +
      '<label>成本备注</label><input id="f-cost_note" value="' + esc(s.cost_note) + '" />' +
      '<div class="actions"><button data-close>取消</button><button class="primary" id="save">保存</button></div>',
      (bg, close) => bg.querySelector('#save').onclick = async () => {
        const v = (k) => bg.querySelector('#f-' + k).value.trim();
        const lines = (k) => v(k).split('\n').map((x) => x.trim()).filter(Boolean);
        const body = { name: v('name'), category: v('category'), summary: v('summary'), features: lines('features'), scenarios: lines('scenarios'), direct_use_capable: bg.querySelector('#f-direct').checked, vendor: v('vendor'), vendor_product: v('vendor_product'), app_key_env: v('app_key_env').toUpperCase(), cost_note: v('cost_note') };
        try { await api('admin/services' + (s.id ? '/' + s.id : ''), { method: s.id ? 'PUT' : 'POST', body }); close(); toast('已保存'); route(); }
        catch (e) { toast(e.message, true); }
      });
  }

  async function aCustomers() {
    const [list, cat] = await Promise.all([api('admin/customers'), api('admin/catalog')]);
    shell(ANAV, '/admin/customers', '<div class="row"><div><h1>客户管理</h1><p class="sub">点“配置”决定该客户能看到和使用哪些服务。</p></div><span class="spacer"></span><button class="primary" id="add">新建客户</button></div>' +
      '<table><tr><th>客户</th><th>类型</th><th>联系人</th><th>登录账号</th><th>可申请</th><th>直接使用</th><th>待处理</th><th></th></tr>' +
      list.map((c) => '<tr><td><b>' + esc(c.name) + '</b></td><td>' + esc(c.type) + '</td><td>' + esc(c.contact) + '</td><td class="muted">' + esc(c.users.join('、')) + '</td><td>' + c.counts.apply + '</td><td>' + c.counts.direct + '</td><td>' + c.counts.pending + '</td>' +
        '<td><button onclick="location.hash=\'#/admin/customer/' + esc(c.id) + '\'">配置</button></td></tr>').join('') + '</table>');
    document.getElementById('add').onclick = () => modal('<h2>新建客户</h2>' +
      '<label>机构名称</label><input id="n-name" />' +
      '<label>类型</label><select id="n-type"><option>企业</option><option>政府</option></select>' +
      '<label>联系人</label><input id="n-contact" />' +
      '<label>初始配置模板</label><select id="n-tpl"><option value="">不使用（全部隐藏）</option>' + cat.templates.map((t) => '<option>' + esc(t) + '</option>').join('') + '</select>' +
      '<label>客户管理员登录账号</label><input id="n-user" placeholder="字母、数字" />' +
      '<label>初始密码（至少 6 位）</label><input id="n-pass" />' +
      '<div class="actions"><button data-close>取消</button><button class="primary" id="save">创建</button></div>',
      (bg, close) => bg.querySelector('#save').onclick = async () => {
        const v = (k) => bg.querySelector('#n-' + k).value.trim();
        try {
          const c = await api('admin/customers', { method: 'POST', body: { name: v('name'), type: v('type'), contact: v('contact'), template: v('tpl') || null, admin_username: v('user'), admin_password: v('pass') } });
          close(); toast('已创建'); location.hash = '#/admin/customer/' + c.id;
        } catch (e) { toast(e.message, true); }
      });
  }

  async function aCustomer(cid) {
    const [list, cat] = await Promise.all([api('admin/customers'), api('admin/catalog')]);
    const c = list.find((x) => x.id === cid);
    if (!c) { location.hash = '#/admin/customers'; return; }
    const cfg = { services: Object.assign({}, c.services), solutions: new Set(c.solutions), practices: new Set(c.practices) };
    const draw = () => {
      shell(ANAV, '/admin/customers',
        '<a href="#/admin/customers">← 客户管理</a><div class="row" style="margin-top:8px"><div><h1>' + esc(c.name) + '</h1><p class="sub">' + esc(c.type) + ' · ' + esc(c.contact) + ' · 登录账号：' + esc(c.users.join('、')) + '</p></div><span class="spacer"></span>' +
        '<select id="tpl" style="width:auto"><option value="">套用模板…</option>' + cat.templates.map((t) => '<option>' + esc(t) + '</option>').join('') + '</select><button class="primary" id="save">保存配置</button></div>' +
        '<h2>产品与服务</h2><table><tr><th>服务</th><th>厂商产品</th><th>对该客户</th></tr>' +
        cat.services.map((s) => {
          const st = cfg.services[s.id] || 'hidden';
          return '<tr><td><b>' + esc(s.name) + '</b><div class="muted">' + esc(s.category) + '</div></td><td class="muted">' + esc(s.vendor_product) + '</td><td><div class="seg">' +
            ['hidden', 'apply', 'direct'].map((k) => '<button class="' + (st === k ? 'on ' + k : '') + '" data-s="' + esc(s.id) + '" data-k="' + k + '"' + (k === 'direct' && !s.direct_use_capable ? ' disabled title="该服务不支持直接使用"' : '') + '>' + STATE_LABEL[k] + '</button>').join('') +
            '</div></td></tr>';
        }).join('') + '</table>' +
        '<h2>解决方案</h2><div class="check-list">' + cat.solutions.map((x) => '<label><input type="checkbox" data-sol="' + esc(x.id) + '" ' + (cfg.solutions.has(x.id) ? 'checked' : '') + ' />' + esc(x.name) + '</label>').join('') + '</div>' +
        '<h2>最佳实践</h2><div class="check-list">' + cat.practices.map((x) => '<label><input type="checkbox" data-pr="' + esc(x.id) + '" ' + (cfg.practices.has(x.id) ? 'checked' : '') + ' />' + esc(x.industry) + '：' + esc(x.title) + '</label>').join('') + '</div>' +
        '<p class="muted" style="margin-top:24px">保存后，用该客户的账号登录即可看到效果。</p>');
      document.querySelectorAll('[data-s]').forEach((b) => b.onclick = () => { cfg.services[b.dataset.s] = b.dataset.k; draw(); });
      document.querySelectorAll('[data-sol]').forEach((b) => b.onchange = () => { b.checked ? cfg.solutions.add(b.dataset.sol) : cfg.solutions.delete(b.dataset.sol); });
      document.querySelectorAll('[data-pr]').forEach((b) => b.onchange = () => { b.checked ? cfg.practices.add(b.dataset.pr) : cfg.practices.delete(b.dataset.pr); });
      document.getElementById('tpl').onchange = (e) => {
        const name = e.target.value; const t = TEMPLATES_CACHE[name]; if (!t) return;
        cfg.services = Object.assign({}, t.services); cfg.solutions = new Set(t.solutions); cfg.practices = new Set(t.practices);
        draw(); toast('已套用「' + name + '」，记得保存');
      };
      document.getElementById('save').onclick = async () => {
        try {
          await api('admin/customers/' + cid + '/config', { method: 'PUT', body: { services: cfg.services, solutions: [...cfg.solutions], practices: [...cfg.practices] } });
          toast('配置已保存');
        } catch (e) { toast(e.message, true); }
      };
    };
    draw();
  }

  let TEMPLATES_CACHE = {};

  // ---------------- 路由 ----------------
  async function route() {
    const h = location.hash.replace(/^#/, '') || (me.role === 'admin' ? '/admin' : '/home');
    try {
      if (me.role === 'admin') {
        if (!Object.keys(TEMPLATES_CACHE).length) TEMPLATES_CACHE = (await api('admin/templates')) || {};
        if (h === '/admin/services') return await aServices();
        if (h === '/admin/customers') return await aCustomers();
        if (h.indexOf('/admin/customer/') === 0) return await aCustomer(decodeURIComponent(h.slice(16)));
        if (h === '/admin/applications') return await aApplications();
        return await aOverview();
      }
      if (h === '/services') return await cServices();
      if (h === '/solutions') return await cSolutions();
      if (h === '/practices') return await cPractices();
      if (h === '/my') return await cMy();
      if (h.indexOf('/use/') === 0) return await cUse(decodeURIComponent(h.slice(5)));
      return await cHome();
    } catch (e) { if (me) toast(e.message, true); }
  }

  async function render() {
    if (!me) {
      try { me = await api('me'); } catch (e) { me = null; }
    }
    if (!me) return renderLogin();
    if (me.role !== 'admin' && location.hash.indexOf('#/admin') === 0) location.hash = '#/home';
    route();
  }

  window.addEventListener('hashchange', () => { if (me) route(); });
  fetch(base + 'api/brand').then((r) => r.json()).then((d) => { brand = d.brand; document.title = brand; }).catch(() => {}).finally(render);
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
