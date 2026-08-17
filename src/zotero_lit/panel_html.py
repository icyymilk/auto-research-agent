from __future__ import annotations


def render_panel_html() -> str:
    return _PANEL_HTML


_PANEL_HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>zotero-lit 控制面板</title>
<style>
  :root { --accent:#2f6fed; --bg:#f6f7f9; --card:#fff; --line:#e3e6ec; --muted:#6b7280; --danger:#d64545; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif; background:var(--bg); color:#1f2328; }
  header { background:var(--card); border-bottom:1px solid var(--line); padding:14px 24px; }
  header h1 { margin:0; font-size:18px; }
  header p { margin:4px 0 0; color:var(--muted); font-size:12px; }
  main { max-width:1100px; margin:0 auto; padding:20px; }
  section { background:var(--card); border:1px solid var(--line); border-radius:10px; margin-bottom:20px; padding:18px 20px; }
  section h2 { margin:0 0 12px; font-size:15px; border-bottom:1px solid var(--line); padding-bottom:8px; }
  .tabs { display:flex; gap:6px; margin-bottom:12px; }
  .tab { padding:6px 14px; border:1px solid var(--line); border-radius:999px; background:var(--card); cursor:pointer; font-size:13px; }
  .tab.active { background:var(--accent); border-color:var(--accent); color:#fff; }
  .tab-pane { display:none; }
  .tab-pane.active { display:block; }
  .topic-card { border:1px solid var(--line); border-radius:8px; padding:12px; margin-bottom:10px; background:#fafbfc; }
  .topic-card .topic-title { font-weight:600; margin-bottom:8px; }
  .entry-row { display:flex; gap:8px; align-items:center; margin-bottom:6px; }
  .entry-row input { flex:1; }
  input, select, textarea, button { font-size:13px; }
  input[type=text], input[type=number], textarea, select { padding:5px 8px; border:1px solid var(--line); border-radius:6px; background:#fff; }
  textarea { width:100%; min-height:160px; font-family:ui-monospace,Menlo,monospace; }
  .row { display:flex; gap:12px; flex-wrap:wrap; margin-bottom:8px; }
  .field { display:flex; flex-direction:column; gap:4px; }
  .field label { font-size:12px; color:var(--muted); }
  button { padding:5px 12px; border-radius:6px; border:1px solid var(--line); background:#fff; cursor:pointer; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; }
  button.danger { color:var(--danger); }
  button:hover { filter:brightness(0.97); }
  .rule-row { display:flex; align-items:center; gap:10px; padding:8px 0; border-bottom:1px dashed var(--line); }
  .rule-row:last-child { border-bottom:none; }
  .rule-row .rule-name { flex:0 0 240px; }
  .rule-row .rule-params { color:var(--muted); font-size:12px; }
  .toolbar { display:flex; gap:8px; align-items:center; margin-top:10px; flex-wrap:wrap; }
  pre.output { background:#0f172a; color:#dbeafe; padding:12px; border-radius:8px; font-size:12px; overflow:auto; max-height:420px; white-space:pre-wrap; word-break:break-all; }
  .msg { font-size:12px; margin-top:6px; }
  .msg.ok { color:#1a7f37; }
  .msg.err { color:var(--danger); }
  .hint { font-size:12px; color:var(--muted); margin:6px 0; }
  table.clusters { border-collapse:collapse; width:100%; font-size:13px; }
  table.clusters th, table.clusters td { border:1px solid var(--line); padding:5px 8px; text-align:left; }
  .empty { color:var(--muted); font-size:13px; padding:12px 0; }
</style>
</head>
<body>
<header>
  <h1>zotero-lit 控制面板</h1>
  <p>本地优先 Zotero → Obsidian 科研知识系统。面板只写 config/、build 输出目录与 Vault，绝不写真实 Zotero。</p>
</header>
<main>

  <section>
    <h2>① 配置区</h2>
    <div class="tabs">
      <button class="tab active" data-tab="keywords">关键词词表</button>
      <button class="tab" data-tab="enhance">增强策略</button>
      <button class="tab" data-tab="topic_map">主题映射</button>
      <button class="tab" data-tab="ai_enhance">AI 增强</button>
    </div>

    <div class="tab-pane active" id="tab-keywords">
      <div class="hint">词表按主题维护子核关键词：标题命中任一短语即归入该子核；文件存在时整体替换内置默认词表。保存后需重新 build 才生效。</div>
      <div class="row">
        <div class="field"><label>最小聚类篇数 (min_cluster_size)</label><input type="number" id="kw-min" min="1"></div>
        <div class="field"><label>每主题子核上限 (max_per_topic)</label><input type="number" id="kw-topic" min="1"></div>
        <div class="field"><label>每篇关键词上限 (max_per_paper)</label><input type="number" id="kw-paper" min="1"></div>
      </div>
      <div id="lexicon-editor"></div>
      <div class="toolbar">
        <button id="kw-add-topic">+ 添加主题</button>
        <button class="primary" id="kw-save">保存词表</button>
        <button id="kw-preview">预览聚类</button>
      </div>
      <div id="kw-msg" class="msg"></div>
    </div>

    <div class="tab-pane" id="tab-enhance">
      <div class="hint">增强策略是“安全旋钮”：每条规则可开关，少数标量参数可调；不暴露正则。文件存在时逐条覆盖内置默认，未提及的规则回落默认。</div>
      <div id="enhance-editor"></div>
      <div class="toolbar">
        <button class="primary" id="enhance-save">保存增强策略</button>
      </div>
      <div id="enhance-msg" class="msg"></div>
    </div>

    <div class="tab-pane" id="tab-topic_map">
      <div class="hint">主题 → collection 映射，JSON 对象形式，键为主题名，值为集合名数组。</div>
      <textarea id="topic-map-editor" spellcheck="false"></textarea>
      <div class="toolbar">
        <button class="primary" id="topicmap-save">保存主题映射</button>
      </div>
      <div id="topicmap-msg" class="msg"></div>
    </div>

    <div class="tab-pane" id="tab-ai_enhance">
      <div class="hint">AI 批量增强配置（patch 语义，只写改动的键）。AI 推断只补缺、不覆盖已有事实；写回 Zotero 时带 <code>ai-generated</code> 标注并走现有 <code>--confirm-write / --confirm-tags</code> 双重确认。需 <code>.env</code> 提供 <code>DEEPSEEK_API_KEY</code>。</div>
      <div class="row">
        <div class="field"><label>model（默认取 env / deepseek-v4-flash）</label><input type="text" id="ai-model" placeholder="deepseek-v4-flash"></div>
        <div class="field"><label>batch_size</label><input type="number" id="ai-batch" min="1"></div>
        <div class="field"><label>max_records（留空=全部）</label><input type="number" id="ai-max" min="0"></div>
      </div>
      <div class="row" style="gap:18px">
        <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)">topics <input type="range" id="ai-th-topics" min="0" max="1" step="0.05"></label>
        <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)">tags <input type="range" id="ai-th-tags" min="0" max="1" step="0.05"></label>
        <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)">keywords <input type="range" id="ai-th-keywords" min="0" max="1" step="0.05"></label>
        <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)">abstract <input type="range" id="ai-th-abstract" min="0" max="1" step="0.05"></label>
        <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)">year <input type="range" id="ai-th-year" min="0" max="1" step="0.05"></label>
        <label style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)">importance <input type="range" id="ai-th-importance" min="0" max="1" step="0.05"></label>
      </div>
      <div class="row">
        <div class="field"><label>cluster 描述</label><select id="ai-cd-enabled"><option value="true">开启</option><option value="false">关闭</option></select></div>
        <div class="field"><label>cluster batch_size</label><input type="number" id="ai-cd-batch" min="1"></div>
        <label style="display:flex;align-items:center;gap:6px;font-size:13px"><input type="checkbox" id="ai-apply-topics" checked> AI 主题写入 management</label>
      </div>
      <div class="toolbar">
        <button class="primary" id="ai-save">保存 AI 增强配置</button>
      </div>
      <div id="ai-msg" class="msg"></div>
    </div>
  </section>

  <section>
    <h2>② 预览区</h2>
    <div class="hint">不保存，直接按当前编辑的词表对 records 做只读聚类预览，看每个子核覆盖篇数。</div>
    <div id="preview-result"><div class="empty">尚未预览。编辑词表后点击“预览聚类”。</div></div>
  </section>

  <section>
    <h2>③ 动作区</h2>
    <h3>Build（默认 Zotero Local API 读入 → 五类产物 + obsidian/）</h3>
    <div class="row">
      <div class="field">
        <label>数据源</label>
        <select id="build-source">
          <option value="local">Zotero Local API（默认，需 Zotero 运行）</option>
          <option value="csv">CSV（已封存 archives/，legacy）</option>
        </select>
      </div>
      <div class="field"><label>CSV 路径</label><input type="text" id="build-csv" placeholder="archives/我的文库.csv"></div>
      <div class="field"><label>输出目录</label><input type="text" id="build-out"></div>
      <div class="field"><label>配置目录</label><input type="text" id="build-config"></div>
    </div>
    <div class="toolbar">
      <button class="primary" id="btn-build">执行 build</button>
    </div>
    <div id="build-msg" class="msg"></div>
    <pre class="output" id="build-output"></pre>

    <h3>Sync（records → Obsidian Vault，默认 dry-run）</h3>
    <div class="row">
      <div class="field"><label>records 路径</label><input type="text" id="sync-records"></div>
      <div class="field" style="flex:1"><label>Vault 目录</label><input type="text" id="sync-vault"></div>
    </div>
    <div class="toolbar">
      <button id="btn-sync-dry">dry-run</button>
      <button class="primary" id="btn-sync-apply">apply（无 conflict 才写）</button>
      <label><input type="checkbox" id="sync-records-check" checked> 用面板默认 records</label>
    </div>
    <div id="sync-msg" class="msg"></div>
    <pre class="output" id="sync-output"></pre>

    <h3>AI 增强（records → 批量推断写 management，写回 records.normalized.json）</h3>
    <div class="row">
      <div class="field"><label>records 路径</label><input type="text" id="ai-records"></div>
      <div class="field"><label>输出目录</label><input type="text" id="ai-out"></div>
    </div>
    <div class="toolbar">
      <button class="primary" id="btn-ai-run">AI 增强 run（付费）</button>
      <button id="btn-ai-reuse">reuse（零 API）</button>
    </div>
    <div id="ai-run-msg" class="msg"></div>
    <pre class="output" id="ai-output"></pre>

    <h3>最近一次 build 的 summary</h3>
    <div class="toolbar">
      <button id="btn-summary">读取 summary.json</button>
    </div>
    <pre class="output" id="summary-output"></pre>
  </section>
</main>

<script>
const $ = (id) => document.getElementById(id);
let RULE_LABELS = {};

async function api(path, options = {}) {
  const res = await fetch(path, options);
  const data = await res.json().catch(() => ({ error: "非 JSON 响应" }));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}
function esc(text) {
  return String(text ?? "").replace(/[&<>"']/g, (c) => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;",
  })[c]);
}

// ---------- 关键词词表编辑器 ----------
let KW = { topics: [], params: { min_cluster_size: 2, max_per_topic: 6, max_per_paper: 3 } };

function renderLexicon() {
  const el = $("lexicon-editor");
  el.innerHTML = "";
  if (!KW.topics.length) {
    const div = document.createElement("div");
    div.className = "empty";
    div.textContent = "当前词表为空。添加主题以开始。";
    el.appendChild(div);
  }
  KW.topics.forEach((topic, ti) => {
    const card = document.createElement("div");
    card.className = "topic-card";
    card.innerHTML = `
      <div class="entry-row">
        <input type="text" class="kw-topic-name" data-ti="${ti}" value="${esc(topic.name)}" placeholder="主题名">
        <button class="danger" data-remove-topic="${ti}">删除主题</button>
      </div>
      <div class="kw-entries" data-ti="${ti}"></div>
      <button data-add-entry="${ti}">+ 添加关键词</button>`;
    const entriesBox = card.querySelector(".kw-entries");
    topic.entries.forEach((entry, ei) => {
      entriesBox.appendChild(renderEntry(ti, ei, entry));
    });
    el.appendChild(card);
  });
}
function renderEntry(ti, ei, entry) {
  const row = document.createElement("div");
  row.className = "entry-row";
  row.innerHTML = `
    <input type="text" data-entry-label="${ti}-${ei}" value="${esc(entry.label)}" placeholder="子核名，如 tree search">
    <input type="text" data-entry-phrases="${ti}-${ei}" value="${esc(entry.phrases.join(", "))}" placeholder="标题命中短语，逗号分隔">
    <button class="danger" data-remove-entry="${ti}-${ei}">×</button>`;
  return row;
}
function collectKeywords() {
  const topics = [];
  document.querySelectorAll(".topic-card").forEach((card, ti) => {
    const name = card.querySelector(".kw-topic-name").value.trim();
    const entries = [];
    card.querySelectorAll(".kw-entries .entry-row").forEach((row, ei) => {
      const label = row.querySelector(`[data-entry-label="${ti}-${ei}"]`).value.trim();
      const phrases = row.querySelector(`[data-entry-phrases="${ti}-${ei}"]`).value.split(",")
        .map((p) => p.trim()).filter((p) => p);
      if (label && phrases.length) entries.push({ label, phrases });
    });
    if (name && entries.length) topics.push({ name, entries });
  });
  const payload = {
    lexicon: Object.fromEntries(topics.map((t) => [t.name, t.entries])),
    min_cluster_size: parseInt($("kw-min").value, 10),
    max_per_topic: parseInt($("kw-topic").value, 10),
    max_per_paper: parseInt($("kw-paper").value, 10),
  };
  return payload;
}
function renderKeywordParams(payload) {
  $("kw-min").value = payload.min_cluster_size;
  $("kw-topic").value = payload.max_per_topic;
  $("kw-paper").value = payload.max_per_paper;
  KW.topics = Object.entries(payload.lexicon).map(([name, entries]) => ({
    name, entries: entries.map((e) => ({ label: e.label, phrases: [...e.phrases] })),
  }));
  renderLexicon();
}

// ---------- 增强策略编辑器 ----------
let ENHANCE = { rules: [] };

function renderEnhance() {
  const el = $("enhance-editor");
  el.innerHTML = "";
  ENHANCE.rules.forEach((rule) => {
    const row = document.createElement("div");
    row.className = "rule-row";
    const label = RULE_LABELS[rule.name] || rule.name;
    let params = "";
    if (rule.name === "check_duplicate_dois") {
      params = `<label>min_group <input type="number" data-rule-param="min_group" data-rule="${rule.name}" value="${rule.min_group}" min="2" style="width:70px"></label>`;
    } else if (rule.name === "record_string_preservation") {
      params = `<label>fields <input type="text" data-rule-param="fields" data-rule="${rule.name}" value="${esc((rule.fields || []).join(", "))}" style="width:220px"></label>`;
    }
    row.innerHTML = `
      <input type="checkbox" data-rule-enable="${rule.name}" ${rule.enabled ? "checked" : ""}>
      <span class="rule-name" title="${esc(rule.name)}">${esc(label)}</span>
      <span class="rule-params">${params}</span>`;
    el.appendChild(row);
  });
}
function collectEnhance() {
  const rules = {};
  ENHANCE.rules.forEach((rule) => {
    const enabled = document.querySelector(`[data-rule-enable="${rule.name}"]`).checked;
    const item = { enabled };
    if (rule.name === "check_duplicate_dois") {
      const v = document.querySelector(`[data-rule-param="min_group"][data-rule="${rule.name}"]`).value;
      item.min_group = parseInt(v, 10) || 2;
    }
    if (rule.name === "record_string_preservation") {
      const v = document.querySelector(`[data-rule-param="fields"][data-rule="${rule.name}"]`).value;
      item.fields = v.split(",").map((s) => s.trim()).filter((s) => s);
    }
    rules[rule.name] = item;
  });
  return { rules };
}

// ---------- AI 增强配置编辑器 ----------
const AI_THRESHOLD_KEYS = ["topics", "tags", "keywords", "abstract", "year", "importance"];

function renderAIEnhance(config) {
  if (!config) return;
  $("ai-model").value = config.model || "";
  $("ai-batch").value = config.batch_size ?? 10;
  $("ai-max").value = config.max_records ?? "";
  const th = config.thresholds || {};
  AI_THRESHOLD_KEYS.forEach((key) => {
    if (th[key] !== undefined) $("ai-th-" + key).value = th[key];
  });
  const cd = config.cluster_descriptions || {};
  $("ai-cd-enabled").value = cd.enabled ? "true" : "false";
  $("ai-cd-batch").value = cd.batch_size ?? 10;
  $("ai-apply-topics").checked = config.apply_topics_to_management !== false;
}
function collectAIEnhance() {
  const payload = {};
  const model = $("ai-model").value.trim();
  if (model) payload.model = model;
  const batch = parseInt($("ai-batch").value, 10);
  if (!isNaN(batch) && batch >= 1) payload.batch_size = batch;
  const max = $("ai-max").value.trim();
  if (max !== "") {
    const mv = parseInt(max, 10);
    if (!isNaN(mv) && mv >= 0) payload.max_records = mv;
  }
  payload.thresholds = {};
  AI_THRESHOLD_KEYS.forEach((key) => {
    payload.thresholds[key] = parseFloat($("ai-th-" + key).value);
  });
  payload.cluster_descriptions = {
    enabled: $("ai-cd-enabled").value === "true",
    batch_size: parseInt($("ai-cd-batch").value, 10) || 10,
  };
  payload.apply_topics_to_management = $("ai-apply-topics").checked;
  return payload;
}

// ---------- 加载配置 ----------
async function loadConfig() {
  const [config, defaults] = await Promise.all([
    api("/api/config"),
    api("/api/defaults"),
  ]);
  RULE_LABELS = defaults.rule_labels || {};
  renderKeywordParams(config.keywords);
  ENHANCE.rules = Object.entries(config.enhance.rules).map(([name, rule]) => ({ name, ...rule }));
  renderEnhance();
  $("topic-map-editor").value = JSON.stringify(config.topic_map, null, 2);
  renderAIEnhance(config.ai_enhance);
}

// ---------- 动作区 ----------
function loadActionDefaults() {
  // 由后端通过 /api/defaults 之外的信息补齐：这里留空，action 默认值由后端兜底
}

// ---------- 事件绑定 ----------
document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
    tab.classList.add("active");
    $("tab-" + tab.dataset.tab).classList.add("active");
  });
});
$("kw-add-topic").addEventListener("click", () => {
  KW.topics.push({ name: "", entries: [{ label: "", phrases: [] }] });
  renderLexicon();
});
$("lexicon-editor").addEventListener("click", (ev) => {
  const target = ev.target;
  if (target.dataset.removeTopic !== undefined) {
    KW.topics.splice(parseInt(target.dataset.removeTopic, 10), 1);
    renderLexicon();
  } else if (target.dataset.removeEntry !== undefined) {
    const [ti, ei] = target.dataset.removeEntry.split("-").map(Number);
    KW.topics[ti].entries.splice(ei, 1);
    renderLexicon();
  } else if (target.dataset.addEntry !== undefined) {
    const ti = parseInt(target.dataset.addEntry, 10);
    KW.topics[ti].entries.push({ label: "", phrases: [] });
    renderLexicon();
  }
});
$("kw-save").addEventListener("click", async () => {
  const msg = $("kw-msg");
  try {
    await api("/api/config/keywords", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(collectKeywords()) });
    msg.className = "msg ok"; msg.textContent = "词表已保存（config/keywords.yaml）。重新 build 后生效。";
  } catch (e) { msg.className = "msg err"; msg.textContent = "保存失败：" + e.message; }
});
$("kw-preview").addEventListener("click", async () => {
  const msg = $("kw-msg");
  const out = $("preview-result");
  try {
    const data = await api("/api/preview/keywords", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(collectKeywords()) });
    msg.className = "msg ok"; msg.textContent = "预览完成（未落盘）。";
    const clusters = data.clusters;
    const topics = Object.keys(clusters);
    if (!topics.length) { out.innerHTML = '<div class="empty">没有命中任何子核。调低 min_cluster_size 或增加关键词。</div>'; return; }
    let html = '<table class="clusters"><tr><th>主题</th><th>子核</th><th>篇数</th></tr>';
    topics.forEach((topic) => {
      const labels = clusters[topic];
      Object.keys(labels).forEach((label) => {
        html += `<tr><td>${esc(topic)}</td><td>${esc(label)}</td><td>${labels[label]}</td></tr>`;
      });
    });
    html += "</table>";
    out.innerHTML = html;
  } catch (e) { msg.className = "msg err"; msg.textContent = "预览失败：" + e.message; }
});
$("enhance-save").addEventListener("click", async () => {
  const msg = $("enhance-msg");
  try {
    await api("/api/config/enhance", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(collectEnhance()) });
    msg.className = "msg ok"; msg.textContent = "增强策略已保存（config/enhance.yaml）。";
  } catch (e) { msg.className = "msg err"; msg.textContent = "保存失败：" + e.message; }
});
$("topicmap-save").addEventListener("click", async () => {
  const msg = $("topicmap-msg");
  try {
    const payload = JSON.parse($("topic-map-editor").value);
    await api("/api/config/topic_map", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    msg.className = "msg ok"; msg.textContent = "主题映射已保存（config/topic_map.yaml）。";
  } catch (e) { msg.className = "msg err"; msg.textContent = "保存失败：" + e.message; }
});
$("ai-save").addEventListener("click", async () => {
  const msg = $("ai-msg");
  try {
    await api("/api/config/ai_enhance", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(collectAIEnhance()) });
    msg.className = "msg ok"; msg.textContent = "AI 增强配置已保存（config/ai_enhance.yaml）。";
  } catch (e) { msg.className = "msg err"; msg.textContent = "保存失败：" + e.message; }
});

$("btn-build").addEventListener("click", async () => {
  const msg = $("build-msg");
  try {
    const payload = {
      source: $("build-source").value,
      csv: $("build-csv").value.trim() || null,
      out: $("build-out").value.trim() || null,
      config_dir: $("build-config").value.trim() || null,
    };
    msg.className = "msg"; msg.textContent = "build 执行中…";
    const data = await api("/api/build", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    msg.className = "msg ok"; msg.textContent = "build 完成。";
    $("build-output").textContent = JSON.stringify(data.summary, null, 2);
  } catch (e) { msg.className = "msg err"; msg.textContent = "build 失败：" + e.message; }
});
async function runSync(apply) {
  const msg = $("sync-msg");
  const payload = {
    records: $("sync-records-check").checked ? null : ($("sync-records").value.trim() || null),
    vault: $("sync-vault").value.trim() || null,
    apply,
  };
  try {
    const data = await api("/api/sync", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    msg.className = "msg ok";
    msg.textContent = apply ? "已 apply（无 conflict）。" : "dry-run 完成，未写盘。";
    $("sync-output").textContent = JSON.stringify(data.plan, null, 2);
  } catch (e) { msg.className = "msg err"; msg.textContent = "sync 失败：" + e.message; }
}
async function runAI(mode) {
  const msg = $("ai-run-msg");
  const payload = {
    records: $("ai-records").value.trim() || null,
    out: $("ai-out").value.trim() || null,
    mode,
  };
  try {
    msg.className = "msg"; msg.textContent = mode === "run" ? "AI 增强执行中…" : "reuse 构建中…";
    const data = await api("/api/ai-enhance", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    msg.className = "msg ok"; msg.textContent = mode === "run" ? "AI 增强完成（已写回 records.normalized.json）。" : "reuse 完成（零 API）。";
    $("ai-output").textContent = JSON.stringify(data, null, 2);
  } catch (e) { msg.className = "msg err"; msg.textContent = "AI 增强失败：" + e.message; }
}
$("btn-ai-run").addEventListener("click", () => runAI("run"));
$("btn-ai-reuse").addEventListener("click", () => runAI("reuse"));
$("btn-sync-dry").addEventListener("click", () => runSync(false));
$("btn-sync-apply").addEventListener("click", () => runSync(true));
$("btn-summary").addEventListener("click", async () => {
  try {
    const data = await api("/api/summary");
    $("summary-output").textContent = JSON.stringify(data.summary, null, 2);
  } catch (e) {
    $("summary-output").textContent = "读取失败：" + e.message;
  }
});

loadConfig();
</script>
</body>
</html>
"""
