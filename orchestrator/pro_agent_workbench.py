from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from orchestrator.artifact_review import ArtifactReviewService
from orchestrator.pro_agents import DEFAULT_RESEARCH_BRIEFS, ProAgentService


HTML = r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>DeepSeek Pro 研究员工作台</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f6f4ef;
      --panel: #ffffff;
      --ink: #1d2433;
      --muted: #667085;
      --line: #dedbd2;
      --accent: #0f766e;
      --accent-ink: #ffffff;
      --warn: #b45309;
      --user: #e7f6f3;
      --assistant: #f4f2ec;
      font-family: Inter, "Segoe UI", "Microsoft YaHei", system-ui, sans-serif;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--ink);
    }
    button, input, textarea, select {
      font: inherit;
    }
    .shell {
      min-height: 100vh;
      display: grid;
      grid-template-columns: 320px minmax(0, 1fr) 360px;
    }
    .sidebar, .tools {
      border-right: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.78);
      padding: 20px;
      overflow-y: auto;
    }
    .tools {
      border-right: 0;
      border-left: 1px solid var(--line);
    }
    .main {
      min-width: 0;
      display: grid;
      grid-template-rows: auto minmax(0, 1fr) auto;
      height: 100vh;
    }
    .topbar {
      padding: 18px 22px;
      border-bottom: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.72);
    }
    h1, h2, h3, p { margin: 0; }
    h1 { font-size: 20px; line-height: 1.25; }
    h2 { font-size: 15px; margin-bottom: 10px; }
    .subtitle {
      margin-top: 6px;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.5;
    }
    .agent-list {
      display: grid;
      gap: 10px;
      margin-top: 16px;
    }
    .agent {
      width: 100%;
      text-align: left;
      border: 1px solid var(--line);
      background: var(--panel);
      border-radius: 8px;
      padding: 12px;
      cursor: pointer;
      color: var(--ink);
    }
    .agent.active {
      border-color: var(--accent);
      box-shadow: 0 0 0 2px rgba(15, 118, 110, 0.12);
    }
    .agent strong { display: block; font-size: 14px; }
    .agent span {
      display: block;
      margin-top: 5px;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.45;
    }
    .memory {
      margin-top: 14px;
      padding: 12px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fbfaf7;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.55;
      white-space: pre-wrap;
    }
    .topbar-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 12px;
    }
    .dispatch-row {
      display: grid;
      gap: 10px;
      margin-top: 12px;
    }
    .agent-checks {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .agent-check {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      padding: 7px 9px;
      color: var(--ink);
      font-size: 12px;
      cursor: pointer;
    }
    .agent-check input {
      width: auto;
      margin: 0;
    }
    .quick-targets {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }
    .role-form {
      display: grid;
      gap: 8px;
    }
    .messages {
      min-height: 0;
      overflow-y: auto;
      padding: 22px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .msg {
      max-width: 780px;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px 14px;
      line-height: 1.6;
      white-space: pre-wrap;
      overflow-wrap: anywhere;
    }
    .msg.user {
      align-self: flex-end;
      background: var(--user);
      border-color: #b7dfd8;
    }
    .msg.assistant {
      align-self: flex-start;
      background: var(--assistant);
    }
    .msg.system, .msg.call {
      align-self: stretch;
      max-width: none;
      background: #fffdf8;
      border-color: #d7c6a0;
    }
    .msg.failed {
      border-color: #e4b8a8;
      background: #fff7f3;
    }
    .role {
      display: block;
      margin-bottom: 4px;
      color: var(--muted);
      font-size: 12px;
    }
    .call-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 8px;
      margin-top: 8px;
    }
    .call-chip {
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      padding: 8px;
      font-size: 12px;
    }
    .artifact-link {
      display: inline-flex;
      margin-top: 8px;
      color: var(--accent);
      border: 0;
      background: transparent;
      padding: 0;
      cursor: pointer;
      font-size: 12px;
    }
    .composer {
      padding: 16px 22px;
      border-top: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.78);
      display: grid;
      grid-template-columns: minmax(0, 1fr) 150px;
      gap: 10px;
      align-items: end;
    }
    textarea, input, select {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      color: var(--ink);
      padding: 10px 11px;
      resize: vertical;
    }
    textarea { min-height: 76px; max-height: 180px; }
    button.primary {
      border: 0;
      border-radius: 8px;
      background: var(--accent);
      color: var(--accent-ink);
      padding: 10px 14px;
      cursor: pointer;
      min-height: 42px;
    }
    button.secondary {
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      color: var(--ink);
      padding: 9px 12px;
      cursor: pointer;
    }
    button.danger {
      border-color: #e4b8a8;
      color: #9f3412;
    }
    button:disabled { opacity: 0.55; cursor: wait; }
    .tool-block {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      background: var(--panel);
      margin-bottom: 14px;
    }
    .tool-block p {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.5;
      margin: 6px 0 10px;
    }
    .result {
      margin-top: 10px;
      max-height: 320px;
      overflow: auto;
      border-radius: 8px;
      background: #1d2433;
      color: #f7f3e8;
      padding: 11px;
      font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
      font-size: 12px;
      white-space: pre-wrap;
    }
    .mini-list {
      display: grid;
      gap: 8px;
      margin-top: 10px;
    }
    .mini-item {
      width: 100%;
      text-align: left;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      color: var(--ink);
      padding: 9px 10px;
      cursor: pointer;
    }
    .mini-item strong {
      display: block;
      font-size: 12px;
      line-height: 1.35;
    }
    .mini-item span {
      display: block;
      margin-top: 4px;
      color: var(--muted);
      font-size: 11px;
      line-height: 1.4;
    }
    .status {
      color: var(--warn);
      font-size: 12px;
      min-height: 18px;
      margin-top: 8px;
    }
    @media (max-width: 1100px) {
      .shell { grid-template-columns: 280px minmax(0, 1fr); }
      .tools { display: none; }
    }
    @media (max-width: 760px) {
      .shell { display: block; }
      .sidebar { border-right: 0; border-bottom: 1px solid var(--line); }
      .main { height: calc(100vh - 300px); min-height: 620px; }
      .composer { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <aside class="sidebar">
      <h1>DeepSeek Pro 研究员</h1>
      <p class="subtitle">控制层工作台。对话会写入 `runs/pro_agents/pro_agents.db`，不会进入业务项目。</p>
      <div id="agents" class="agent-list"></div>
      <div id="memory" class="memory">加载中...</div>
      <div class="tool-block">
        <h2>角色注册表</h2>
        <div class="role-form">
          <input id="newAgentId" placeholder="agent_id，例如 architecture_researcher">
          <input id="newAgentName" placeholder="显示名">
          <input id="newAgentTitle" placeholder="头衔">
          <textarea id="newAgentMission" placeholder="长期任务/职责"></textarea>
          <textarea id="newAgentSeed" placeholder="初始记忆，可留空"></textarea>
          <input id="newAgentTools" placeholder="工具提示，用逗号分隔">
          <button id="createAgent" class="secondary" type="button">创建/更新角色</button>
          <div id="roleStatus" class="status"></div>
        </div>
      </div>
    </aside>
    <main class="main">
      <div class="topbar">
        <h2 id="activeTitle">长期 Pro 对话页</h2>
        <p id="activeMission" class="subtitle">勾选本轮要调用的 DeepSeek Pro，发送后会在对话流里直接显示调用对象和返回结果。</p>
        <div class="dispatch-row">
          <div id="agentChecks" class="agent-checks"></div>
          <div class="quick-targets">
            <button id="selectActiveOnly" class="secondary" type="button">只叫当前角色</button>
            <button id="selectAllAgents" class="secondary" type="button">叫全部 Pro</button>
            <button id="showActiveHistory" class="secondary" type="button">查看当前角色历史</button>
          </div>
        </div>
        <div class="topbar-actions">
          <button id="clearMemory" class="secondary" type="button">清空记忆</button>
          <button id="deleteAgent" class="secondary danger" type="button">删除角色</button>
        </div>
      </div>
      <section id="messages" class="messages"></section>
      <form id="composer" class="composer">
        <textarea id="message" placeholder="输入要交给 DeepSeek Pro 的消息。可以勾选一个或多个 Pro 同时讨论。"></textarea>
        <button id="send" class="primary" type="submit">发送给勾选的 Pro</button>
      </form>
    </main>
    <aside class="tools">
      <div class="tool-block">
        <h2>并行研究</h2>
        <p>把默认研究任务同时派给长期 Pro，适合启动一轮外部调研。</p>
        <button id="parallel" class="primary" type="button">一键并行下发</button>
        <div id="parallelStatus" class="status"></div>
        <div id="parallelResult" class="result" hidden></div>
      </div>
      <div class="tool-block">
        <h2>竞品闭环</h2>
        <p>自动执行：GitHub/官网工具检索 → README 抓取 → 竞品 Pro 详细报告 → Codex 采用/弃用评估 → 等你审批。</p>
        <button id="competitorWorkflow" class="primary" type="button">运行竞品研究闭环</button>
        <div id="workflowStatus" class="status"></div>
        <div id="workflowResult" class="result" hidden></div>
      </div>
      <div class="tool-block">
        <h2>四角色审批闭环</h2>
        <p>先由宿主执行工具，再交给对应 Pro 产出报告，最后由 Codex 生成采用/弃用评估，等待你最终决定。</p>
        <button id="coreFourWorkflow" class="primary" type="button">一键运行四角色总闭环</button>
        <button id="youngUxWorkflow" class="secondary" type="button">单跑年轻化体验 Pro</button>
        <button id="personaWorkflow" class="secondary" type="button">单跑人设资料 Pro</button>
        <button id="aiTechWorkflow" class="secondary" type="button">单跑 AI 技术 Pro</button>
        <div id="coreFourStatus" class="status"></div>
        <div id="coreFourResult" class="result" hidden></div>
      </div>
      <div class="tool-block">
        <h2>自我升级</h2>
        <p>架构自我升级 Pro 会调研 GitHub/Hacker News，输出可改善本控制层的脚本和功能建议。</p>
        <button id="todayResearch" class="secondary" type="button">查看今日调研结果</button>
        <button id="selfUpgradeWorkflow" class="primary" type="button">运行自我升级调研</button>
        <div id="selfUpgradeStatus" class="status"></div>
        <div id="selfUpgradeResult" class="result" hidden></div>
      </div>
      <div class="tool-block">
        <h2>AI 突破学习</h2>
        <p>AI 突破解读 Pro 会检索 arXiv、GitHub、Hacker News，整理成每日学习文档。</p>
        <button id="aiBreakthroughWorkflow" class="primary" type="button">生成今日 AI 突破文档</button>
        <div id="aiBreakthroughStatus" class="status"></div>
        <div id="aiBreakthroughResult" class="result" hidden></div>
      </div>
      <div class="tool-block">
        <h2>文档/产物</h2>
        <p>查看 DeepSeek Pro 生成的报告、工具说明和自动研究闭环文档。</p>
        <button id="generateManual" class="secondary" type="button">生成工具说明</button>
        <button id="refreshArtifacts" class="secondary" type="button">刷新文档</button>
        <div id="artifactStatus" class="status"></div>
        <div id="artifactList" class="mini-list"></div>
        <div id="artifactViewer" class="result" hidden></div>
      </div>
      <div class="tool-block">
        <h2>Artifact 待审核</h2>
        <p>只做控制层审核入口：查看详情、加入 backlog、标记状态；不生成可执行 task plan。</p>
        <button id="refreshArtifactReview" class="secondary" type="button">刷新待审核</button>
        <div id="artifactReviewStatus" class="status"></div>
        <div id="artifactReviewList" class="mini-list"></div>
      </div>
      <div class="tool-block">
        <h2>对话记录</h2>
        <p>按最近对话查看所有长期 Pro 的聊天入口。</p>
        <button id="refreshConversations" class="secondary" type="button">刷新对话</button>
        <div id="conversationList" class="mini-list"></div>
      </div>
      <div class="tool-block">
        <h2>宿主工具</h2>
        <p>DeepSeek Pro 只提出请求，工具由 Codex/宿主执行。</p>
        <select id="toolName">
          <option value="github_repo_search">github_repo_search</option>
          <option value="github_readme_fetch">github_readme_fetch</option>
          <option value="hackernews_search">hackernews_search</option>
          <option value="arxiv_search">arxiv_search</option>
          <option value="url_fetch">url_fetch</option>
          <option value="codex_evaluation_handoff">codex_evaluation_handoff</option>
        </select>
        <textarea id="toolArgs">{"query":"multi agent character chat","limit":5}</textarea>
        <button id="runTool" class="secondary" type="button">运行工具</button>
        <div id="toolStatus" class="status"></div>
        <div id="toolResult" class="result" hidden></div>
      </div>
    </aside>
  </div>
  <script>
    const state = { agents: [], active: null, selected: new Set(), liveEvents: [] };
    const $ = (id) => document.getElementById(id);

    async function api(path, options = {}) {
      const response = await fetch(path, {
        headers: { "Content-Type": "application/json" },
        ...options,
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || response.statusText);
      }
      return data;
    }

    function renderAgents() {
      $("agents").innerHTML = "";
      state.agents.forEach((agent) => {
        const button = document.createElement("button");
        button.className = "agent" + (state.active === agent.agent_id ? " active" : "");
        button.innerHTML = `<strong>${agent.name}</strong><span>${agent.title}</span>`;
        button.addEventListener("click", () => selectAgent(agent.agent_id));
        $("agents").appendChild(button);
      });
      renderAgentChecks();
    }

    function renderAgentChecks() {
      $("agentChecks").innerHTML = "";
      state.agents.forEach((agent) => {
        const label = document.createElement("label");
        label.className = "agent-check";
        label.innerHTML = `<input type="checkbox" value="${escapeHtml(agent.agent_id)}">${escapeHtml(agent.name)}`;
        const input = label.querySelector("input");
        input.checked = state.selected.has(agent.agent_id);
        input.addEventListener("change", () => {
          if (input.checked) {
            state.selected.add(agent.agent_id);
          } else {
            state.selected.delete(agent.agent_id);
          }
        });
        $("agentChecks").appendChild(label);
      });
    }

    function renderActive() {
      const agent = state.agents.find((item) => item.agent_id === state.active);
      if (!agent) {
        $("activeTitle").textContent = "尚未选择角色";
        $("activeMission").textContent = "可以从左侧创建一个长期 DeepSeek Pro 角色。";
        $("memory").textContent = "暂无长期记忆";
        $("clearMemory").disabled = true;
        $("deleteAgent").disabled = true;
        return;
      }
      $("activeTitle").textContent = `${agent.name} / ${agent.title}`;
      $("activeMission").textContent = agent.mission;
      $("memory").textContent = agent.memory || "暂无长期记忆";
      $("clearMemory").disabled = false;
      $("deleteAgent").disabled = false;
    }

    function renderMessages(messages, options = {}) {
      $("messages").innerHTML = "";
      messages.forEach((item) => {
        $("messages").appendChild(messageNode(item));
      });
      if (options.trailingEvents) {
        options.trailingEvents.forEach((item) => $("messages").appendChild(messageNode(item)));
      }
      $("messages").scrollTop = $("messages").scrollHeight;
    }

    function appendEvents(events) {
      state.liveEvents.push(...events);
      events.forEach((item) => $("messages").appendChild(messageNode(item)));
      $("messages").scrollTop = $("messages").scrollHeight;
    }

    function messageNode(item) {
      const node = document.createElement("article");
      const role = item.role || item.kind || "system";
      const kind = item.kind || role;
      const failed = item.ok === false ? " failed" : "";
      node.className = `msg ${role} ${kind}${failed}`;
      if (kind === "deepseek_call") {
        const agentIds = item.agent_ids || [];
        const chips = agentIds.map((agentId) => {
          const agent = state.agents.find((entry) => entry.agent_id === agentId);
          return `<div class="call-chip"><strong>${escapeHtml(agent?.name || agentId)}</strong><span>${escapeHtml(agent?.title || "")}</span></div>`;
        }).join("");
        node.innerHTML = `<span class="role">调用记录</span>${escapeHtml(item.content || "")}<div class="call-grid">${chips}</div>`;
        return node;
      }
      const label = item.agent_name
        ? `${item.agent_name} · ${item.model || "DeepSeek Pro"}`
        : role;
      const artifact = item.artifact_id
        ? `<button class="artifact-link" type="button" data-artifact="${escapeHtml(item.artifact_id)}">查看产物 ${escapeHtml(item.artifact_id)}</button>`
        : "";
      node.innerHTML = `<span class="role">${escapeHtml(label)}</span>${escapeHtml(item.content || "")}${artifact}`;
      const button = node.querySelector("[data-artifact]");
      if (button) {
        button.addEventListener("click", () => openArtifact(button.getAttribute("data-artifact")));
      }
      return node;
    }

    function renderArtifacts(artifacts) {
      $("artifactList").innerHTML = "";
      if (!artifacts.length) {
        $("artifactList").innerHTML = '<div class="subtitle">暂无文档/产物</div>';
        return;
      }
      artifacts.forEach((artifact) => {
        const button = document.createElement("button");
        button.className = "mini-item";
        button.innerHTML = `<strong>${escapeHtml(artifact.title)}</strong><span>${escapeHtml(artifact.agent_id)} · ${artifact.content_chars} chars</span>`;
        button.addEventListener("click", () => openArtifact(artifact.artifact_id));
        $("artifactList").appendChild(button);
      });
    }

    function renderArtifactReview(items) {
      $("artifactReviewList").innerHTML = "";
      if (!items.length) {
        $("artifactReviewList").innerHTML = '<div class="subtitle">暂无待审核 artifact</div>';
        return;
      }
      items.forEach((item) => {
        const wrapper = document.createElement("div");
        wrapper.className = "mini-item";
        const status = `${item.backlog_status || "not_in_backlog"} · ${item.danger_level || "low"}`;
        wrapper.innerHTML = `
          <strong>${escapeHtml(item.title || item.artifact_id)}</strong>
          <span>${escapeHtml(item.agent_id)} · ${escapeHtml(status)}</span>
          <button class="artifact-link" type="button" data-review-detail="${escapeHtml(item.artifact_id)}">查看详情</button>
          <button class="artifact-link" type="button" data-create-backlog="${escapeHtml(item.artifact_id)}">加入 backlog</button>
        `;
        const detail = wrapper.querySelector("[data-review-detail]");
        const create = wrapper.querySelector("[data-create-backlog]");
        detail.addEventListener("click", () => openArtifactReviewDetail(detail.getAttribute("data-review-detail")));
        create.addEventListener("click", () => createArtifactBacklog(create.getAttribute("data-create-backlog")));
        if (item.backlog_id || item.backlog_status === "deferred") {
          create.disabled = true;
        }
        $("artifactReviewList").appendChild(wrapper);
      });
    }

    function renderConversations(conversations) {
      $("conversationList").innerHTML = "";
      conversations.forEach((conversation) => {
        const button = document.createElement("button");
        button.className = "mini-item";
        button.innerHTML = `<strong>${escapeHtml(conversation.name)}</strong><span>${conversation.message_count} 条消息 · ${escapeHtml(conversation.title)}</span>`;
        button.addEventListener("click", () => selectAgent(conversation.agent_id));
        $("conversationList").appendChild(button);
      });
    }

    async function loadArtifacts() {
      const artifacts = await api("/api/artifacts?limit=30");
      renderArtifacts(artifacts);
    }

    async function loadTodayArtifacts() {
      return await api("/api/today?limit=80");
    }

    async function loadArtifactReview() {
      const items = await api("/api/artifact-review?limit=40");
      renderArtifactReview(items);
    }

    async function openArtifact(artifactId) {
      const artifact = await api(`/api/artifact?artifact_id=${encodeURIComponent(artifactId)}`);
      $("artifactViewer").hidden = false;
      $("artifactViewer").textContent = artifact.content || "";
    }

    async function openArtifactReviewDetail(artifactId) {
      const artifact = await api(`/api/artifact-review/detail?artifact_id=${encodeURIComponent(artifactId)}`);
      $("artifactViewer").hidden = false;
      $("artifactViewer").textContent = JSON.stringify(artifact, null, 2);
    }

    async function createArtifactBacklog(artifactId) {
      $("artifactReviewStatus").textContent = "正在加入 architecture_backlog。";
      try {
        const result = await api("/api/artifact-review/create-backlog", {
          method: "POST",
          body: JSON.stringify({ artifact_id: artifactId, project_id: "control_layer" }),
        });
        $("artifactReviewStatus").textContent = `已加入：${result.backlog_id}`;
        await loadArtifactReview();
      } catch (error) {
        $("artifactReviewStatus").textContent = error.message;
      }
    }

    async function loadConversations() {
      const conversations = await api("/api/conversations");
      renderConversations(conversations);
    }

    function escapeHtml(value) {
      return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
    }

    async function loadAgents() {
      state.agents = await api("/api/agents");
      if (!state.agents.some((agent) => agent.agent_id === state.active)) {
        state.active = state.agents[0]?.agent_id || null;
      }
      if (!state.selected.size && state.active) {
        state.selected.add(state.active);
      }
      renderAgents();
      renderActive();
      renderMessages(state.liveEvents.length ? state.liveEvents : []);
      await loadConversations();
    }

    async function loadHistory() {
      const data = await api(`/api/history?agent_id=${encodeURIComponent(state.active)}&limit=80`);
      renderMessages(data.messages || [], { trailingEvents: state.liveEvents });
    }

    async function selectAgent(agentId) {
      state.active = agentId;
      if (!state.selected.size) state.selected.add(agentId);
      renderAgents();
      renderActive();
      await loadHistory();
    }

    $("composer").addEventListener("submit", async (event) => {
      event.preventDefault();
      const message = $("message").value.trim();
      const agentIds = Array.from(state.selected);
      if (!agentIds.length || !message) return;
      $("send").disabled = true;
      try {
        const result = await api("/api/chat-dispatch", {
          method: "POST",
          body: JSON.stringify({ agent_ids: agentIds, message, max_workers: 5 }),
        });
        $("message").value = "";
        appendEvents(result.events || []);
        await loadAgents();
        await loadArtifacts();
      } finally {
        $("send").disabled = false;
      }
    });

    $("selectActiveOnly").addEventListener("click", () => {
      state.selected.clear();
      if (state.active) state.selected.add(state.active);
      renderAgents();
    });

    $("selectAllAgents").addEventListener("click", () => {
      state.selected = new Set(state.agents.map((agent) => agent.agent_id));
      renderAgents();
    });

    $("showActiveHistory").addEventListener("click", async () => {
      if (state.active) await loadHistory();
    });

    $("createAgent").addEventListener("click", async () => {
      $("createAgent").disabled = true;
      $("roleStatus").textContent = "正在保存角色。";
      try {
        const toolHints = $("newAgentTools").value
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean);
        const result = await api("/api/agents", {
          method: "POST",
          body: JSON.stringify({
            agent_id: $("newAgentId").value.trim(),
            name: $("newAgentName").value.trim(),
            title: $("newAgentTitle").value.trim(),
            mission: $("newAgentMission").value.trim(),
            seed_memory: $("newAgentSeed").value.trim(),
            tool_hints: toolHints,
          }),
        });
        if (!result.ok) throw new Error(result.error || "创建失败");
        state.active = result.agent.agent_id;
        $("roleStatus").textContent = "角色已保存。";
        await loadAgents();
      } catch (error) {
        $("roleStatus").textContent = error.message;
      } finally {
        $("createAgent").disabled = false;
      }
    });

    $("clearMemory").addEventListener("click", async () => {
      if (!state.active) return;
      if (!confirm("清空该角色的长期记忆和对话历史？")) return;
      $("clearMemory").disabled = true;
      try {
        await api("/api/clear-memory", {
          method: "POST",
          body: JSON.stringify({ agent_id: state.active, include_messages: true }),
        });
        await loadAgents();
      } finally {
        $("clearMemory").disabled = false;
      }
    });

    $("deleteAgent").addEventListener("click", async () => {
      if (!state.active) return;
      if (!confirm("删除该角色，并清除它的记忆、历史和产物？")) return;
      $("deleteAgent").disabled = true;
      try {
        await api("/api/delete-agent", {
          method: "POST",
          body: JSON.stringify({ agent_id: state.active }),
        });
        state.active = null;
        await loadAgents();
      } finally {
        $("deleteAgent").disabled = false;
      }
    });

    $("parallel").addEventListener("click", async () => {
      $("parallel").disabled = true;
      $("parallelStatus").textContent = "长期 Pro 正在并行研究，完成前请保持本页打开。";
      $("parallelResult").hidden = true;
      try {
        const result = await api("/api/parallel", {
          method: "POST",
          body: JSON.stringify({ default_briefs: true, max_workers: 4 }),
        });
        appendEvents(workflowEvents({
          title: "默认并行研究",
          agents: Object.keys(result.results || {}),
          result,
        }));
        $("parallelResult").hidden = false;
        $("parallelResult").textContent = JSON.stringify(result, null, 2);
        $("parallelStatus").textContent = result.ok ? "并行研究完成。" : "部分研究员返回失败，详情见结果。";
        await loadAgents();
        if (state.active) await loadHistory();
      } catch (error) {
        $("parallelStatus").textContent = error.message;
      } finally {
        $("parallel").disabled = false;
      }
    });

    async function runToolEvalWorkflow({ buttonId, statusId, resultId, path, title, activeAgent, doneText }) {
      $(buttonId).disabled = true;
      $(statusId).textContent = "正在执行宿主工具、Pro 报告和 Codex 详细评估，请稍等。";
      $(resultId).hidden = true;
      try {
        const result = await api(path, {
          method: "POST",
          body: JSON.stringify({ max_workers: 8 }),
        });
        appendEvents(workflowEvents({
          title,
          agents: result.results ? Object.keys(result.results) : [result.agent_id],
          result,
        }));
        $(resultId).hidden = false;
        $(resultId).textContent = JSON.stringify({
          artifact_id: result.artifact_id,
          report: result.report,
          results: result.results,
          codex_evaluation: result.codex_evaluation,
        }, null, 2);
        $(statusId).textContent = doneText;
        if (activeAgent) {
          state.active = activeAgent;
          await loadAgents();
          await loadHistory();
        } else {
          await loadAgents();
        }
        await loadArtifacts();
      } catch (error) {
        $(statusId).textContent = error.message;
      } finally {
        $(buttonId).disabled = false;
      }
    }

    $("competitorWorkflow").addEventListener("click", async () => {
      $("competitorWorkflow").disabled = true;
      $("workflowStatus").textContent = "正在执行工具检索、README 抓取、Pro 报告和 Codex 评估，请稍等。";
      $("workflowResult").hidden = true;
      try {
        const result = await api("/api/workflows/competitor-scout", {
          method: "POST",
          body: JSON.stringify({ max_workers: 8 }),
        });
        appendEvents(workflowEvents({
          title: "竞品研究闭环",
          agents: [result.agent_id],
          result,
        }));
        $("workflowResult").hidden = false;
        $("workflowResult").textContent = JSON.stringify({
          artifact_id: result.artifact_id,
          report: result.report,
          codex_evaluation: result.codex_evaluation,
        }, null, 2);
        $("workflowStatus").textContent = "竞品闭环完成，下面是 Pro 报告和 Codex 评估，等待你最终审批。";
        state.active = "similar_project_scout";
        await loadAgents();
        await loadHistory();
      } catch (error) {
        $("workflowStatus").textContent = error.message;
      } finally {
        $("competitorWorkflow").disabled = false;
      }
    });

    $("coreFourWorkflow").addEventListener("click", () => runToolEvalWorkflow({
      buttonId: "coreFourWorkflow",
      statusId: "coreFourStatus",
      resultId: "coreFourResult",
      path: "/api/workflows/core-four",
      title: "四角色工具审批闭环",
      activeAgent: "similar_project_scout",
      doneText: "四角色闭环完成：Pro 报告和 Codex 总评估已保存，等待你最终审批。",
    }));

    $("youngUxWorkflow").addEventListener("click", () => runToolEvalWorkflow({
      buttonId: "youngUxWorkflow",
      statusId: "coreFourStatus",
      resultId: "coreFourResult",
      path: "/api/workflows/young-ux-scout",
      title: "年轻化体验 Pro 工具闭环",
      activeAgent: "young_ux_scout",
      doneText: "年轻化体验闭环完成，Codex 已标注采用/暂缓/弃用项。",
    }));

    $("personaWorkflow").addEventListener("click", () => runToolEvalWorkflow({
      buttonId: "personaWorkflow",
      statusId: "coreFourStatus",
      resultId: "coreFourResult",
      path: "/api/workflows/persona-scout",
      title: "人设资料 Pro 工具闭环",
      activeAgent: "persona_scout",
      doneText: "人设资料闭环完成，Codex 已标注可选角色和版权/安全边界。",
    }));

    $("aiTechWorkflow").addEventListener("click", () => runToolEvalWorkflow({
      buttonId: "aiTechWorkflow",
      statusId: "coreFourStatus",
      resultId: "coreFourResult",
      path: "/api/workflows/ai-tech-scout",
      title: "AI 技术 Pro 工具闭环",
      activeAgent: "ai_tech_scout",
      doneText: "AI 技术闭环完成，Codex 已标注可落地架构和后置路线。",
    }));

    $("selfUpgradeWorkflow").addEventListener("click", async () => {
      $("selfUpgradeWorkflow").disabled = true;
      $("selfUpgradeStatus").textContent = "正在调研架构升级资料，并生成 Pro 报告与 Codex 评估。";
      $("selfUpgradeResult").hidden = true;
      try {
        const result = await api("/api/workflows/self-upgrade-scout", {
          method: "POST",
          body: JSON.stringify({ max_workers: 8 }),
        });
        appendEvents(workflowEvents({
          title: "架构自我升级调研",
          agents: [result.agent_id],
          result,
        }));
        $("selfUpgradeResult").hidden = false;
        $("selfUpgradeResult").textContent = JSON.stringify({
          artifact_id: result.artifact_id,
          report: result.report,
          codex_evaluation: result.codex_evaluation,
        }, null, 2);
        $("selfUpgradeStatus").textContent = "自我升级调研完成，报告已保存到文档/产物。";
        state.active = "architecture_self_upgrade_scout";
        await loadAgents();
        await loadArtifacts();
      } catch (error) {
        $("selfUpgradeStatus").textContent = error.message;
      } finally {
        $("selfUpgradeWorkflow").disabled = false;
      }
    });

    $("todayResearch").addEventListener("click", async () => {
      $("todayResearch").disabled = true;
      $("selfUpgradeStatus").textContent = "正在读取今日调研结果。";
      try {
        const artifacts = await loadTodayArtifacts();
        appendEvents(artifactSummaryEvents("今日调研结果", artifacts));
        $("selfUpgradeStatus").textContent = artifacts.length ? "今日调研结果已追加到对话流。" : "今天还没有调研产物。";
      } catch (error) {
        $("selfUpgradeStatus").textContent = error.message;
      } finally {
        $("todayResearch").disabled = false;
      }
    });

    $("aiBreakthroughWorkflow").addEventListener("click", async () => {
      $("aiBreakthroughWorkflow").disabled = true;
      $("aiBreakthroughStatus").textContent = "正在检索 AI 技术突破，并生成学习文档。";
      $("aiBreakthroughResult").hidden = true;
      try {
        const result = await api("/api/workflows/ai-breakthrough-scout", {
          method: "POST",
          body: JSON.stringify({ max_workers: 8 }),
        });
        appendEvents(workflowEvents({
          title: "AI 技术突破每日学习",
          agents: [result.agent_id],
          result,
        }));
        $("aiBreakthroughResult").hidden = false;
        $("aiBreakthroughResult").textContent = JSON.stringify({
          artifact_id: result.artifact_id,
          report: result.report,
          codex_evaluation: result.codex_evaluation,
        }, null, 2);
        $("aiBreakthroughStatus").textContent = "AI 突破学习文档已生成，并追加到主对话流。";
        state.active = "ai_breakthrough_scout";
        await loadAgents();
        await loadArtifacts();
      } catch (error) {
        $("aiBreakthroughStatus").textContent = error.message;
      } finally {
        $("aiBreakthroughWorkflow").disabled = false;
      }
    });

    $("generateManual").addEventListener("click", async () => {
      $("generateManual").disabled = true;
      $("artifactStatus").textContent = "正在生成 DeepSeek Pro 工具说明。";
      try {
        const result = await api("/api/manual", { method: "POST", body: JSON.stringify({}) });
        $("artifactStatus").textContent = `已生成：${result.output}`;
        await loadArtifacts();
      } catch (error) {
        $("artifactStatus").textContent = error.message;
      } finally {
        $("generateManual").disabled = false;
      }
    });

    $("refreshArtifacts").addEventListener("click", async () => {
      $("artifactStatus").textContent = "正在刷新文档。";
      try {
        await loadArtifacts();
        await loadArtifactReview();
        $("artifactStatus").textContent = "文档已刷新。";
      } catch (error) {
        $("artifactStatus").textContent = error.message;
      }
    });

    $("refreshConversations").addEventListener("click", async () => {
      await loadConversations();
    });

    $("refreshArtifactReview").addEventListener("click", async () => {
      $("artifactReviewStatus").textContent = "正在刷新待审核 artifact。";
      try {
        await loadArtifactReview();
        $("artifactReviewStatus").textContent = "Artifact 审核状态已刷新。";
      } catch (error) {
        $("artifactReviewStatus").textContent = error.message;
      }
    });

    $("runTool").addEventListener("click", async () => {
      $("runTool").disabled = true;
      $("toolStatus").textContent = "工具执行中。";
      $("toolResult").hidden = true;
      try {
        const result = await api("/api/tool", {
          method: "POST",
          body: JSON.stringify({
            name: $("toolName").value,
            arguments: JSON.parse($("toolArgs").value || "{}"),
          }),
        });
        appendEvents([{
          kind: "tool_result",
          role: "system",
          ok: result.ok,
          content: `宿主工具 ${$("toolName").value} 返回：\n${JSON.stringify(result, null, 2)}`,
        }]);
        $("toolResult").hidden = false;
        $("toolResult").textContent = JSON.stringify(result, null, 2);
        $("toolStatus").textContent = result.ok ? "工具完成。" : "工具返回错误。";
      } catch (error) {
        $("toolStatus").textContent = error.message;
      } finally {
        $("runTool").disabled = false;
      }
    });

    function workflowEvents({ title, agents, result }) {
      const calls = [
        {
          kind: "deepseek_call",
          role: "system",
          content: `${title}：调用 ${agents.length} 个 DeepSeek Pro，并执行宿主工具。`,
          agent_ids: agents,
        },
      ];
      if (result.report) {
        calls.push({
          kind: "agent_reply",
          role: "assistant",
          agent_id: result.agent_id,
          agent_name: result.agent_name,
          model: "DeepSeek Pro",
          artifact_id: result.artifact_id,
          ok: result.ok,
          content: result.report,
        });
      } else {
        Object.values(result.results || {}).forEach((item) => {
          calls.push({
            kind: "agent_reply",
            role: "assistant",
            agent_id: item.agent_id,
            agent_name: item.agent_name,
            model: item.model,
            artifact_id: item.artifact_id,
            ok: item.ok,
            content: item.reply || item.error || "",
          });
        });
      }
      return calls;
    }

    function artifactSummaryEvents(title, artifacts) {
      const events = [{
        kind: "deepseek_call",
        role: "system",
        content: `${title}：找到 ${artifacts.length} 个今日产物。`,
        agent_ids: [...new Set(artifacts.map((item) => item.agent_id))],
      }];
      artifacts.forEach((artifact) => {
        events.push({
          kind: "agent_reply",
          role: "assistant",
          agent_id: artifact.agent_id,
          agent_name: artifact.agent_id,
          model: "saved artifact",
          artifact_id: artifact.artifact_id,
          ok: true,
          content: `${artifact.title}\n\n${artifact.excerpt}`,
        });
      });
      return events;
    }

    $("toolName").addEventListener("change", () => {
      const examples = {
        github_repo_search: {"query": "multi agent character chat", "limit": 5, "sort": "stars", "order": "desc"},
        github_readme_fetch: {"repo": "agnaistic/agnai", "max_chars": 6000},
        hackernews_search: {"query": "AI breakthrough model paper", "limit": 5},
        arxiv_search: {"query": "cat:cs.AI OR cat:cs.CL OR cat:cs.LG", "limit": 10},
        url_fetch: {"url": "https://github.com/agnaistic/agnai", "max_chars": 6000},
        codex_evaluation_handoff: {"agent_id": "ai_tech_scout", "brief": "建议评估 MCP 工具层接入。"},
      };
      $("toolArgs").value = JSON.stringify(examples[$("toolName").value], null, 2);
    });

    loadAgents().then(async () => {
      await loadArtifacts();
      await loadArtifactReview();
    }).catch((error) => {
      $("memory").textContent = error.message;
    });
  </script>
</body>
</html>
"""


def make_handler(service: ProAgentService) -> type[BaseHTTPRequestHandler]:
    artifact_review = ArtifactReviewService(pro_db_path=service.store.db_path)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/":
                self._send_html(HTML)
                return
            if parsed.path == "/api/agents":
                self._send_json(service.list_agents())
                return
            if parsed.path == "/api/conversations":
                self._send_json(service.list_conversations())
                return
            if parsed.path == "/api/artifacts":
                params = parse_qs(parsed.query)
                agent_id = params.get("agent_id", [""])[0] or None
                limit = int(params.get("limit", ["40"])[0])
                self._send_json(service.list_artifacts(agent_id=agent_id, limit=limit))
                return
            if parsed.path == "/api/today":
                params = parse_qs(parsed.query)
                agent_id = params.get("agent_id", [""])[0] or None
                limit = int(params.get("limit", ["80"])[0])
                self._send_json(service.list_today_artifacts(agent_id=agent_id, limit=limit))
                return
            if parsed.path == "/api/artifact":
                params = parse_qs(parsed.query)
                artifact_id = params.get("artifact_id", [""])[0]
                artifact = service.get_artifact(artifact_id)
                if artifact is None:
                    self._send_json({"error": "artifact not found"}, status=404)
                    return
                self._send_json(artifact)
                return
            if parsed.path == "/api/artifact-review":
                params = parse_qs(parsed.query)
                agent_id = params.get("agent_id", [""])[0] or None
                status = params.get("status", [""])[0] or None
                limit = int(params.get("limit", ["40"])[0])
                self._send_json(
                    artifact_review.list_artifacts(agent_id=agent_id, status=status, limit=limit)
                )
                return
            if parsed.path == "/api/artifact-review/today":
                params = parse_qs(parsed.query)
                agent_id = params.get("agent_id", [""])[0] or None
                limit = int(params.get("limit", ["80"])[0])
                self._send_json(artifact_review.list_today_artifacts(agent_id=agent_id, limit=limit))
                return
            if parsed.path == "/api/artifact-review/detail":
                params = parse_qs(parsed.query)
                artifact_id = params.get("artifact_id", [""])[0]
                artifact = artifact_review.get_artifact_detail(artifact_id)
                if artifact is None:
                    self._send_json({"error": "artifact not found"}, status=404)
                    return
                self._send_json(artifact)
                return
            if parsed.path == "/api/history":
                params = parse_qs(parsed.query)
                agent_id = params.get("agent_id", [""])[0]
                limit = int(params.get("limit", ["80"])[0])
                if agent_id not in service.agents:
                    self._send_json({"error": f"unknown pro agent: {agent_id}"}, status=404)
                    return
                self._send_json({"messages": service.store.list_messages(agent_id, limit=limit)})
                return
            self._send_json({"error": "not found"}, status=404)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            try:
                body = self._read_json()
                if parsed.path == "/api/agents":
                    raw_tool_hints = body.get("tool_hints", [])
                    if not isinstance(raw_tool_hints, list):
                        raw_tool_hints = []
                    result = service.create_agent(
                        agent_id=str(body.get("agent_id", "")),
                        name=str(body.get("name", "")),
                        title=str(body.get("title", "")),
                        mission=str(body.get("mission", "")),
                        seed_memory=str(body.get("seed_memory", "")),
                        default_tool_hints=[
                            str(item)
                            for item in raw_tool_hints
                            if str(item).strip()
                        ],
                    )
                    self._send_json(result, status=200 if result.get("ok") else 400)
                    return
                if parsed.path == "/api/chat":
                    result = service.chat(str(body.get("agent_id", "")), str(body.get("message", "")))
                    self._send_json(result, status=200 if result.get("ok") else 400)
                    return
                if parsed.path == "/api/chat-dispatch":
                    raw_agent_ids = body.get("agent_ids", [])
                    if not isinstance(raw_agent_ids, list):
                        raw_agent_ids = []
                    result = service.dispatch_chat(
                        agent_ids=[str(agent_id) for agent_id in raw_agent_ids],
                        message=str(body.get("message", "")),
                        max_workers=int(body.get("max_workers", 4)),
                    )
                    self._send_json(result, status=200 if result.get("events") else 400)
                    return
                if parsed.path == "/api/clear-memory":
                    result = service.clear_memory(
                        str(body.get("agent_id", "")),
                        include_messages=bool(body.get("include_messages", True)),
                    )
                    self._send_json(result, status=200 if result.get("ok") else 404)
                    return
                if parsed.path == "/api/delete-agent":
                    result = service.delete_agent(str(body.get("agent_id", "")))
                    self._send_json(result, status=200 if result.get("ok") else 404)
                    return
                if parsed.path == "/api/parallel":
                    requests = (
                        DEFAULT_RESEARCH_BRIEFS
                        if body.get("default_briefs", True)
                        else {
                            str(agent_id): str(message)
                            for agent_id, message in dict(body.get("requests", {})).items()
                        }
                    )
                    result = service.chat_many(requests, max_workers=int(body.get("max_workers", 4)))
                    self._send_json(result, status=200 if result.get("results") else 400)
                    return
                if parsed.path == "/api/workflows/competitor-scout":
                    result = service.run_competitor_scout_workflow(
                        max_workers=int(body.get("max_workers", 8))
                    )
                    self._send_json(result, status=200 if result.get("ok") else 500)
                    return
                if parsed.path == "/api/workflows/young-ux-scout":
                    result = service.run_agent_tool_eval_workflow(
                        "young_ux_scout",
                        max_workers=int(body.get("max_workers", 8)),
                    )
                    self._send_json(result, status=200 if result.get("ok") else 500)
                    return
                if parsed.path == "/api/workflows/persona-scout":
                    result = service.run_agent_tool_eval_workflow(
                        "persona_scout",
                        max_workers=int(body.get("max_workers", 8)),
                    )
                    self._send_json(result, status=200 if result.get("ok") else 500)
                    return
                if parsed.path == "/api/workflows/ai-tech-scout":
                    result = service.run_agent_tool_eval_workflow(
                        "ai_tech_scout",
                        max_workers=int(body.get("max_workers", 8)),
                    )
                    self._send_json(result, status=200 if result.get("ok") else 500)
                    return
                if parsed.path == "/api/workflows/core-four":
                    result = service.run_core_four_tool_eval_workflow(
                        max_workers=int(body.get("max_workers", 8))
                    )
                    self._send_json(result, status=200 if result.get("ok") else 500)
                    return
                if parsed.path == "/api/workflows/self-upgrade-scout":
                    result = service.run_self_upgrade_scout_workflow(
                        max_workers=int(body.get("max_workers", 8))
                    )
                    self._send_json(result, status=200 if result.get("ok") else 500)
                    return
                if parsed.path == "/api/workflows/ai-breakthrough-scout":
                    result = service.run_ai_breakthrough_scout_workflow(
                        max_workers=int(body.get("max_workers", 8))
                    )
                    self._send_json(result, status=200 if result.get("ok") else 500)
                    return
                if parsed.path == "/api/manual":
                    output = service.write_tool_manual(Path("docs/deepseek_pro_tool_manual.md"))
                    self._send_json({"ok": True, "output": str(output)})
                    return
                if parsed.path == "/api/tool":
                    result = service.tools.run(
                        str(body.get("name", "")),
                        dict(body.get("arguments", {})),
                    )
                    self._send_json(result, status=200 if result.get("ok") else 400)
                    return
                if parsed.path == "/api/artifact-review/create-backlog":
                    result = artifact_review.create_backlog_from_artifact(
                        str(body.get("artifact_id", "")),
                        project_id=str(body.get("project_id", "control_layer")),
                    )
                    self._send_json(result)
                    return
                self._send_json({"error": "not found"}, status=404)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=500)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("content-length", "0"))
            if length <= 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8")
            return json.loads(raw or "{}")

        def _send_html(self, content: str) -> None:
            data = content.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _send_json(self, content: Any, status: int = 200) -> None:
            data = json.dumps(content, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description="DeepSeek Pro private chat workbench")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8777)
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--db", default="runs/pro_agents/pro_agents.db")
    args = parser.parse_args()

    service = ProAgentService(repo_root=args.repo_root, db_path=Path(args.db))
    server = ThreadingHTTPServer((args.host, args.port), make_handler(service))
    print(f"DeepSeek Pro workbench: http://{args.host}:{args.port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
