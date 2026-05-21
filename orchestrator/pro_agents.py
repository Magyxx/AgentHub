from __future__ import annotations

import json
import re
import sqlite3
import time
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from orchestrator.external_tools import ExternalToolRegistry
from orchestrator.llm_providers import DeepSeekClient, DeepSeekConfig, load_local_env


@dataclass(frozen=True)
class ProAgent:
    agent_id: str
    name: str
    title: str
    mission: str
    seed_memory: str
    default_tool_hints: list[str]


PRO_AGENTS: tuple[ProAgent, ...] = (
    ProAgent(
        agent_id="similar_project_scout",
        name="竞品侦察 Pro",
        title="类似项目与开源做法研究员",
        mission="研究 GitHub、Devpost、程序员社区中的相似多 Agent/角色群聊项目，提炼可学习做法，并交付给 Codex 评估。",
        seed_memory="已知方向：Agnai、Duo Chat AI、Botgroup.chat、ChatClaw 都可作为多角色/多 Agent 群聊参考。",
        default_tool_hints=["github_repo_search", "url_fetch", "codex_evaluation_handoff"],
    ),
    ProAgent(
        agent_id="young_ux_scout",
        name="年轻化体验 Pro",
        title="面向年轻用户的 UI/UX 研究员",
        mission="研究年轻人常用网站/App 的信息架构、视觉风格、交互节奏，并输出可落地的界面改造建议。",
        seed_memory="初始判断：界面应像社交工具加创作工具，而不是厚重后台；强调个性化、即时反馈和低学习成本。",
        default_tool_hints=["url_fetch", "codex_evaluation_handoff"],
    ),
    ProAgent(
        agent_id="persona_scout",
        name="人设雷达 Pro",
        title="经典/热门人设素材研究员",
        mission="寻找资料丰富、可学习的人设原型，区分公共领域、历史人物、现代版权角色和真人风险。",
        seed_memory="候选原型：孙悟空、福尔摩斯、鲁迅、爱丽丝/疯帽子、德古拉、诸葛亮、王熙凤、苏格拉底。",
        default_tool_hints=["url_fetch", "codex_evaluation_handoff"],
    ),
    ProAgent(
        agent_id="ai_tech_scout",
        name="AI 技术哨兵 Pro",
        title="AI 新架构与新功能研究员",
        mission="追踪 AI agent 架构、MCP、长期记忆、deep research、tool use 等新能力，判断能否提升当前架构。",
        seed_memory="重点方向：MCP/tool layer、deep research、长期记忆、Agent registry、artifact-first 输出、研究 job queue。",
        default_tool_hints=["url_fetch", "github_repo_search", "codex_evaluation_handoff"],
    ),
    ProAgent(
        agent_id="architecture_self_upgrade_scout",
        name="架构自我升级 Pro",
        title="多智能体架构与脚本升级研究员",
        mission=(
            "长期调研 GitHub、Hacker News 等程序员社区中与多 Agent 编排、长期记忆、"
            "MCP 工具层、任务队列、审查闭环和自我改进脚本相关的项目，提出能提升当前控制层的改造建议。"
        ),
        seed_memory=(
            "升级边界：只能提出建议和生成报告，不能自动改代码；Codex 负责评估、实现，"
            "用户负责最终审批。优先寻找能改善可观察性、工具回填、artifact 管理、任务队列和测试闭环的做法。"
        ),
        default_tool_hints=["github_repo_search", "github_readme_fetch", "hackernews_search", "codex_evaluation_handoff"],
    ),
    ProAgent(
        agent_id="ai_breakthrough_scout",
        name="AI 突破解读 Pro",
        title="AI 技术突破每日学习研究员",
        mission=(
            "每天检索 AI 技术领域最新突破，覆盖论文、开源项目、工程实践和程序员社区讨论，"
            "用中文做详细解读，并整理成可学习的文档。"
        ),
        seed_memory=(
            "输出偏好：先给结论，再讲原理、影响、学习路径和可操作建议。"
            "必须区分论文预印本、开源项目、社区讨论和已验证产品能力。"
        ),
        default_tool_hints=["arxiv_search", "hackernews_search", "github_repo_search", "url_fetch", "codex_evaluation_handoff"],
    ),
)

DEFAULT_RESEARCH_BRIEFS: dict[str, str] = {
    "similar_project_scout": (
        "请研究 GitHub、Devpost 或程序员交流平台里与 AI 角色群聊、多 Agent 群聊、"
        "角色扮演 Agent 编排相似的项目。先给出你建议调用的工具和搜索关键词，"
        "拿到资料后总结它们的架构、优点、可学习做法和不适合照搬的地方。"
    ),
    "young_ux_scout": (
        "请研究面向年轻用户的网站/App/创作工具/社交产品的主流界面做法。"
        "重点看信息架构、首屏体验、角色/群聊入口、反馈动效、审美风格和低学习成本设计，"
        "最后输出可交给 Codex 评估的界面改造建议。"
    ),
    "persona_scout": (
        "请寻找资料丰富、容易学习、适合做角色模板的人设原型，候选可以是真人、历史人物、"
        "公共领域角色或虚拟角色。请同时标注版权/肖像/模仿风险，并返回几个可供用户挑选的方向。"
    ),
    "ai_tech_scout": (
        "请研究最近 AI 圈的新功能、新架构和长期存在的经典 Agent 架构，重点关注 tool use、"
        "MCP、长期记忆、deep research、多 Agent 编排和安全控制，判断哪些可以显著提升当前控制层。"
    ),
    "architecture_self_upgrade_scout": (
        "请围绕当前 Muti-agent-Architecture 控制层做自我升级调研。重点找 GitHub 和程序员社区中"
        "可学习的多 Agent 编排、长期记忆、artifact 浏览、任务队列、工具调用、审查/审批、自我改进脚本。"
        "先提出工具调用计划；拿到真实资料后输出可交给 Codex 评估的升级路线。"
    ),
    "ai_breakthrough_scout": (
        "请检索并解读 AI 技术领域最新突破。重点覆盖 arXiv 最新论文、Hacker News/程序员社区讨论、"
        "高活跃 GitHub 项目和重要工程趋势。输出中文学习文档：结论、技术原理、影响、风险、学习路线和下一步阅读清单。"
    ),
}

COMPETITOR_SCOUT_TOOL_PLAN: tuple[dict[str, Any], ...] = (
    {
        "name": "github_repo_fetch",
        "arguments": {"repo": "agnaistic/agnai"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "agnai", "limit": 5, "sort": "stars"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "botgroup chat", "limit": 5, "sort": "stars"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "multi-agent chat roleplay orchestrator", "limit": 5, "sort": "stars"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "AI character chat open source", "limit": 5, "sort": "stars"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "character.ai group chat open source", "limit": 5, "sort": "updated"},
    },
    {
        "name": "url_fetch",
        "arguments": {"url": "https://agnai.chat", "max_chars": 3000},
    },
    {
        "name": "url_fetch",
        "arguments": {"url": "https://botgroup.chat", "max_chars": 3000},
    },
)

SELF_UPGRADE_TOOL_PLAN: tuple[dict[str, Any], ...] = (
    {
        "name": "github_repo_fetch",
        "arguments": {"repo": "langchain-ai/langgraph"},
    },
    {
        "name": "github_repo_fetch",
        "arguments": {"repo": "lastmile-ai/mcp-agent"},
    },
    {
        "name": "github_repo_fetch",
        "arguments": {"repo": "crewAIInc/crewAI"},
    },
    {
        "name": "github_repo_fetch",
        "arguments": {"repo": "microsoft/autogen"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "multi agent orchestrator memory tools Python", "limit": 8, "sort": "stars"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "MCP agent tool use workflow Python", "limit": 8, "sort": "stars"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "agent task queue human approval workflow", "limit": 8, "sort": "updated"},
    },
    {
        "name": "hackernews_search",
        "arguments": {"query": "LangGraph multi-agent workflow memory", "limit": 5},
    },
    {
        "name": "hackernews_search",
        "arguments": {"query": "MCP agent framework tool use", "limit": 5},
    },
)

AI_BREAKTHROUGH_TOOL_PLAN: tuple[dict[str, Any], ...] = (
    {
        "name": "arxiv_search",
        "arguments": {"query": "cat:cs.AI OR cat:cs.CL OR cat:cs.LG", "limit": 12},
    },
    {
        "name": "arxiv_search",
        "arguments": {"query": "all:large language model OR all:multimodal OR all:agent", "limit": 8},
    },
    {
        "name": "hackernews_search",
        "arguments": {"query": "AI breakthrough model paper", "limit": 8},
    },
    {
        "name": "hackernews_search",
        "arguments": {"query": "LLM agents multimodal reasoning", "limit": 8},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "AI agent multimodal LLM benchmark", "limit": 8, "sort": "updated"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "large language model inference agent framework", "limit": 8, "sort": "updated"},
    },
)

YOUNG_UX_TOOL_PLAN: tuple[dict[str, Any], ...] = (
    {
        "name": "github_repo_search",
        "arguments": {"query": "discord clone react ui", "limit": 8, "sort": "stars"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "chat app ui react tailwind", "limit": 8, "sort": "stars"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "social app design system react", "limit": 8, "sort": "stars"},
    },
    {
        "name": "url_fetch",
        "arguments": {"url": "https://www.smashingmagazine.com/2020/06/designing-for-generation-z/", "max_chars": 6000},
    },
    {
        "name": "url_fetch",
        "arguments": {"url": "https://www.nngroup.com/articles/gen-z-digital-behavior/", "max_chars": 6000},
    },
)

PERSONA_SCOUT_TOOL_PLAN: tuple[dict[str, Any], ...] = (
    {
        "name": "url_fetch",
        "arguments": {"url": "https://guides.library.cornell.edu/copyright/publicdomain", "max_chars": 7000},
    },
    {
        "name": "url_fetch",
        "arguments": {"url": "https://www.copyright.gov/circs/circ15a.pdf", "max_chars": 4000},
    },
    {
        "name": "url_fetch",
        "arguments": {"url": "https://www.gutenberg.org/", "max_chars": 4000},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "public domain characters dataset", "limit": 6, "sort": "stars"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "sherlock holmes public domain text", "limit": 6, "sort": "stars"},
    },
)

AI_TECH_SCOUT_TOOL_PLAN: tuple[dict[str, Any], ...] = (
    {
        "name": "github_repo_fetch",
        "arguments": {"repo": "modelcontextprotocol/servers"},
    },
    {
        "name": "github_repo_fetch",
        "arguments": {"repo": "langchain-ai/langgraph"},
    },
    {
        "name": "github_repo_fetch",
        "arguments": {"repo": "microsoft/autogen"},
    },
    {
        "name": "github_repo_fetch",
        "arguments": {"repo": "crewAIInc/crewAI"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "LLM agent sandbox tool call security", "limit": 8, "sort": "updated"},
    },
    {
        "name": "github_repo_search",
        "arguments": {"query": "deep research agent long term memory", "limit": 8, "sort": "updated"},
    },
    {
        "name": "hackernews_search",
        "arguments": {"query": "MCP agents tool use", "limit": 6},
    },
    {
        "name": "arxiv_search",
        "arguments": {"query": "all:LLM agent tool use long term memory", "limit": 8},
    },
)

AGENT_RESEARCH_TOOL_PLANS: dict[str, tuple[dict[str, Any], ...]] = {
    "similar_project_scout": COMPETITOR_SCOUT_TOOL_PLAN,
    "young_ux_scout": YOUNG_UX_TOOL_PLAN,
    "persona_scout": PERSONA_SCOUT_TOOL_PLAN,
    "ai_tech_scout": AI_TECH_SCOUT_TOOL_PLAN,
}

CORE_FOUR_AGENT_IDS: tuple[str, ...] = (
    "similar_project_scout",
    "young_ux_scout",
    "persona_scout",
    "ai_tech_scout",
)


AGENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


class ProAgentStore:
    def __init__(
        self,
        db_path: str | Path = "runs/pro_agents/pro_agents.db",
        *,
        seed_agents: tuple[ProAgent, ...] = PRO_AGENTS,
    ) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        self._seed_agents(seed_agents)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS pro_agent_roles (
                        agent_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        title TEXT NOT NULL,
                        mission TEXT NOT NULL,
                        seed_memory TEXT NOT NULL,
                        default_tool_hints TEXT NOT NULL,
                        active INTEGER NOT NULL DEFAULT 1,
                        sort_order INTEGER NOT NULL DEFAULT 1000,
                        created_at INTEGER NOT NULL,
                        updated_at INTEGER NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS pro_agent_messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        agent_id TEXT NOT NULL,
                        role TEXT NOT NULL,
                        content TEXT NOT NULL,
                        created_at INTEGER NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS pro_agent_memory (
                        agent_id TEXT PRIMARY KEY,
                        memory TEXT NOT NULL,
                        updated_at INTEGER NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS pro_agent_artifacts (
                        artifact_id TEXT PRIMARY KEY,
                        agent_id TEXT NOT NULL,
                        title TEXT NOT NULL,
                        content TEXT NOT NULL,
                        created_at INTEGER NOT NULL
                    )
                    """
                )

    def _seed_agents(self, agents: tuple[ProAgent, ...]) -> None:
        now = int(time.time())
        with closing(self._connect()) as conn:
            with conn:
                for index, agent in enumerate(agents):
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO pro_agent_roles(
                            agent_id,
                            name,
                            title,
                            mission,
                            seed_memory,
                            default_tool_hints,
                            active,
                            sort_order,
                            created_at,
                            updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
                        """,
                        (
                            agent.agent_id,
                            agent.name,
                            agent.title,
                            agent.mission,
                            agent.seed_memory,
                            json.dumps(agent.default_tool_hints, ensure_ascii=False),
                            index,
                            now,
                            now,
                        ),
                    )

    def list_agents(self) -> list[ProAgent]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT agent_id, name, title, mission, seed_memory, default_tool_hints
                FROM pro_agent_roles
                WHERE active = 1
                ORDER BY sort_order ASC, created_at ASC, agent_id ASC
                """
            ).fetchall()
        return [_agent_from_row(row) for row in rows]

    def get_agent(self, agent_id: str) -> ProAgent | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                """
                SELECT agent_id, name, title, mission, seed_memory, default_tool_hints
                FROM pro_agent_roles
                WHERE agent_id = ? AND active = 1
                """,
                (agent_id,),
            ).fetchone()
        return _agent_from_row(row) if row else None

    def register_agent(self, agent: ProAgent, *, sort_order: int = 1000) -> None:
        now = int(time.time())
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO pro_agent_roles(
                        agent_id,
                        name,
                        title,
                        mission,
                        seed_memory,
                        default_tool_hints,
                        active,
                        sort_order,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
                    ON CONFLICT(agent_id) DO UPDATE SET
                        name = excluded.name,
                        title = excluded.title,
                        mission = excluded.mission,
                        seed_memory = excluded.seed_memory,
                        default_tool_hints = excluded.default_tool_hints,
                        active = 1,
                        sort_order = excluded.sort_order,
                        updated_at = excluded.updated_at
                    """,
                    (
                        agent.agent_id,
                        agent.name,
                        agent.title,
                        agent.mission,
                        agent.seed_memory,
                        json.dumps(agent.default_tool_hints, ensure_ascii=False),
                        sort_order,
                        now,
                        now,
                    ),
                )

    def delete_agent(self, agent_id: str) -> bool:
        with closing(self._connect()) as conn:
            with conn:
                cursor = conn.execute(
                    """
                    UPDATE pro_agent_roles
                    SET active = 0, updated_at = ?
                    WHERE agent_id = ? AND active = 1
                    """,
                    (int(time.time()), agent_id),
                )
                deleted = cursor.rowcount > 0
                conn.execute("DELETE FROM pro_agent_messages WHERE agent_id = ?", (agent_id,))
                conn.execute("DELETE FROM pro_agent_memory WHERE agent_id = ?", (agent_id,))
                conn.execute("DELETE FROM pro_agent_artifacts WHERE agent_id = ?", (agent_id,))
        return deleted

    def clear_memory(self, agent_id: str, *, include_messages: bool = True) -> bool:
        with closing(self._connect()) as conn:
            with conn:
                exists = conn.execute(
                    "SELECT 1 FROM pro_agent_roles WHERE agent_id = ? AND active = 1",
                    (agent_id,),
                ).fetchone()
                if not exists:
                    return False
                conn.execute("DELETE FROM pro_agent_memory WHERE agent_id = ?", (agent_id,))
                if include_messages:
                    conn.execute("DELETE FROM pro_agent_messages WHERE agent_id = ?", (agent_id,))
        return True

    def append_message(self, agent_id: str, role: str, content: str) -> None:
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    "INSERT INTO pro_agent_messages(agent_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                    (agent_id, role, content, int(time.time())),
                )

    def list_messages(self, agent_id: str, limit: int = 40) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT role, content, created_at
                FROM pro_agent_messages
                WHERE agent_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (agent_id, limit),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def list_conversations(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                """
                SELECT
                    r.agent_id,
                    r.name,
                    r.title,
                    COUNT(m.id) AS message_count,
                    MAX(m.created_at) AS last_message_at
                FROM pro_agent_roles r
                LEFT JOIN pro_agent_messages m ON m.agent_id = r.agent_id
                WHERE r.active = 1
                GROUP BY r.agent_id, r.name, r.title
                ORDER BY COALESCE(MAX(m.created_at), 0) DESC, r.sort_order ASC, r.agent_id ASC
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def get_memory(self, agent: ProAgent) -> str:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT memory FROM pro_agent_memory WHERE agent_id = ?",
                (agent.agent_id,),
            ).fetchone()
        return str(row["memory"]) if row else agent.seed_memory

    def update_memory(self, agent_id: str, memory: str) -> None:
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO pro_agent_memory(agent_id, memory, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(agent_id) DO UPDATE SET memory = excluded.memory, updated_at = excluded.updated_at
                    """,
                    (agent_id, memory[-5000:], int(time.time())),
                )

    def save_artifact(self, agent_id: str, title: str, content: str) -> str:
        artifact_id = f"{agent_id}-{int(time.time() * 1000)}"
        with closing(self._connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO pro_agent_artifacts(artifact_id, agent_id, title, content, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (artifact_id, agent_id, title, content, int(time.time())),
                )
        return artifact_id

    def list_artifacts(
        self,
        *,
        agent_id: str | None = None,
        limit: int = 40,
    ) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 200))
        with closing(self._connect()) as conn:
            if agent_id:
                rows = conn.execute(
                    """
                    SELECT artifact_id, agent_id, title, content, created_at
                    FROM pro_agent_artifacts
                    WHERE agent_id = ?
                    ORDER BY created_at DESC, artifact_id DESC
                    LIMIT ?
                    """,
                    (agent_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT artifact_id, agent_id, title, content, created_at
                    FROM pro_agent_artifacts
                    ORDER BY created_at DESC, artifact_id DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
        artifacts = []
        for row in rows:
            item = dict(row)
            content = str(item.pop("content"))
            item["excerpt"] = content[:500]
            item["content_chars"] = len(content)
            artifacts.append(item)
        return artifacts

    def list_artifacts_since(
        self,
        *,
        since_ts: int,
        agent_id: str | None = None,
        limit: int = 80,
    ) -> list[dict[str, Any]]:
        limit = max(1, min(limit, 300))
        with closing(self._connect()) as conn:
            if agent_id:
                rows = conn.execute(
                    """
                    SELECT artifact_id, agent_id, title, content, created_at
                    FROM pro_agent_artifacts
                    WHERE created_at >= ? AND agent_id = ?
                    ORDER BY created_at DESC, artifact_id DESC
                    LIMIT ?
                    """,
                    (since_ts, agent_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT artifact_id, agent_id, title, content, created_at
                    FROM pro_agent_artifacts
                    WHERE created_at >= ?
                    ORDER BY created_at DESC, artifact_id DESC
                    LIMIT ?
                    """,
                    (since_ts, limit),
                ).fetchall()
        artifacts = []
        for row in rows:
            item = dict(row)
            content = str(item.pop("content"))
            item["excerpt"] = content[:500]
            item["content_chars"] = len(content)
            artifacts.append(item)
        return artifacts

    def get_artifact(self, artifact_id: str) -> dict[str, Any] | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                """
                SELECT artifact_id, agent_id, title, content, created_at
                FROM pro_agent_artifacts
                WHERE artifact_id = ?
                """,
                (artifact_id,),
            ).fetchone()
        return dict(row) if row else None


def _agent_from_row(row: sqlite3.Row) -> ProAgent:
    raw_hints = row["default_tool_hints"]
    try:
        hints = json.loads(raw_hints)
    except (TypeError, json.JSONDecodeError):
        hints = []
    return ProAgent(
        agent_id=str(row["agent_id"]),
        name=str(row["name"]),
        title=str(row["title"]),
        mission=str(row["mission"]),
        seed_memory=str(row["seed_memory"]),
        default_tool_hints=[str(item) for item in hints if isinstance(item, str)],
    )


def _validate_agent_id(agent_id: str) -> str:
    clean = agent_id.strip()
    if not AGENT_ID_PATTERN.fullmatch(clean):
        raise ValueError("agent_id must be 1-64 characters: letters, numbers, _ or -, starting with a letter/number")
    return clean


def _top_repo_names(tool_results: list[dict[str, Any]], *, limit: int = 5) -> list[str]:
    candidates = _extract_repo_candidates(tool_results)
    names: list[str] = []
    for item in candidates:
        name = str(item.get("name") or "")
        if name and name not in names:
            names.append(name)
        if len(names) >= limit:
            break
    return names


def _extract_repo_candidates(tool_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_name: dict[str, dict[str, Any]] = {}
    for item in tool_results:
        result = item.get("result", {})
        if not result.get("ok"):
            continue
        repos = []
        if result.get("tool") == "github_repo_search":
            repos = list(result.get("results", []))
        elif result.get("tool") == "github_repo_fetch":
            repos = [result.get("result", {})]
        for repo in repos:
            name = str(repo.get("name") or "")
            if not name:
                continue
            existing = by_name.get(name)
            if existing is None or int(repo.get("stars") or 0) > int(existing.get("stars") or 0):
                by_name[name] = dict(repo)
    return sorted(
        by_name.values(),
        key=lambda repo: (int(repo.get("stars") or 0), str(repo.get("updated_at") or "")),
        reverse=True,
    )


def _extract_site_candidates(tool_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sites: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in tool_results:
        result = item.get("result", {})
        if result.get("tool") != "url_fetch" or not result.get("ok"):
            continue
        url = str(result.get("url") or "")
        if not url or url in seen:
            continue
        seen.add(url)
        sites.append(
            {
                "url": url,
                "content_type": result.get("content_type"),
                "excerpt": result.get("excerpt"),
            }
        )
    return sites


def _extract_forum_candidates(tool_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in tool_results:
        result = item.get("result", {})
        if result.get("tool") != "hackernews_search" or not result.get("ok"):
            continue
        for hit in result.get("results", []):
            url = str(hit.get("url") or hit.get("hn_url") or "")
            if not url or url in seen:
                continue
            seen.add(url)
            items.append(dict(hit))
    return sorted(items, key=lambda hit: int(hit.get("points") or 0), reverse=True)


def _extract_arxiv_candidates(tool_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in tool_results:
        result = item.get("result", {})
        if result.get("tool") != "arxiv_search" or not result.get("ok"):
            continue
        for paper in result.get("results", []):
            url = str(paper.get("url") or "")
            if not url or url in seen:
                continue
            seen.add(url)
            items.append(dict(paper))
    return sorted(items, key=lambda paper: str(paper.get("published") or ""), reverse=True)


def _artifact_title_from_reply(reply: str) -> str:
    for line in reply.splitlines():
        clean = line.strip().lstrip("#").strip()
        if clean:
            return clean[:80]
    return "DeepSeek Pro 回复文档"


class ProAgentService:
    def __init__(
        self,
        *,
        repo_root: str | Path = ".",
        db_path: str | Path = "runs/pro_agents/pro_agents.db",
        client: DeepSeekClient | None = None,
        tools: ExternalToolRegistry | None = None,
        load_env: bool = True,
        enable_deepseek: bool = True,
    ) -> None:
        self.repo_root = Path(repo_root)
        if load_env:
            load_local_env(self.repo_root)
        self.store = ProAgentStore(db_path)
        self.tools = tools or ExternalToolRegistry()
        self.agents: dict[str, ProAgent] = {}
        self._refresh_agents()
        config = (
            DeepSeekConfig.from_env(
                model_env="DEEPSEEK_PRO_MODEL",
                default_model="deepseek-v4-pro",
            )
            if enable_deepseek
            else None
        )
        self.client = client or (DeepSeekClient(config) if config else None)
        self.model = config.model if config else "deepseek-v4-pro"

    def _refresh_agents(self) -> None:
        self.agents = {agent.agent_id: agent for agent in self.store.list_agents()}

    def list_agents(self) -> list[dict[str, Any]]:
        self._refresh_agents()
        return [
            {
                "agent_id": agent.agent_id,
                "name": agent.name,
                "title": agent.title,
                "mission": agent.mission,
                "memory": self.store.get_memory(agent),
                "tool_hints": agent.default_tool_hints,
            }
            for agent in self.agents.values()
        ]

    def create_agent(
        self,
        *,
        agent_id: str,
        name: str,
        title: str,
        mission: str,
        seed_memory: str = "",
        default_tool_hints: list[str] | None = None,
    ) -> dict[str, Any]:
        try:
            normalized_id = _validate_agent_id(agent_id)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        agent = ProAgent(
            agent_id=normalized_id,
            name=name.strip() or normalized_id,
            title=title.strip() or "长期 DeepSeek Pro",
            mission=mission.strip(),
            seed_memory=seed_memory.strip(),
            default_tool_hints=list(default_tool_hints or []),
        )
        if not agent.mission:
            return {"ok": False, "error": "mission is required"}
        self.store.register_agent(agent)
        self._refresh_agents()
        return {"ok": True, "agent": self._agent_summary(agent)}

    def delete_agent(self, agent_id: str) -> dict[str, Any]:
        deleted = self.store.delete_agent(agent_id)
        self._refresh_agents()
        if not deleted:
            return {"ok": False, "error": f"unknown pro agent: {agent_id}"}
        return {"ok": True, "agent_id": agent_id, "deleted": True}

    def clear_memory(self, agent_id: str, *, include_messages: bool = True) -> dict[str, Any]:
        cleared = self.store.clear_memory(agent_id, include_messages=include_messages)
        if not cleared:
            return {"ok": False, "error": f"unknown pro agent: {agent_id}"}
        self._refresh_agents()
        agent = self._agent(agent_id)
        return {
            "ok": True,
            "agent_id": agent_id,
            "memory": self.store.get_memory(agent),
            "messages": self.store.list_messages(agent_id),
            "cleared_messages": include_messages,
        }

    def list_conversations(self) -> list[dict[str, Any]]:
        return self.store.list_conversations()

    def list_artifacts(self, *, agent_id: str | None = None, limit: int = 40) -> list[dict[str, Any]]:
        self._refresh_agents()
        if agent_id and agent_id not in self.agents:
            return []
        return self.store.list_artifacts(agent_id=agent_id, limit=limit)

    def list_today_artifacts(self, *, agent_id: str | None = None, limit: int = 80) -> list[dict[str, Any]]:
        self._refresh_agents()
        if agent_id and agent_id not in self.agents:
            return []
        now = time.localtime()
        start = time.mktime((now.tm_year, now.tm_mon, now.tm_mday, 0, 0, 0, now.tm_wday, now.tm_yday, now.tm_isdst))
        return self.store.list_artifacts_since(agent_id=agent_id, since_ts=int(start), limit=limit)

    def get_artifact(self, artifact_id: str) -> dict[str, Any] | None:
        return self.store.get_artifact(artifact_id)

    def chat(self, agent_id: str, message: str) -> dict[str, Any]:
        try:
            agent = self._agent(agent_id)
        except KeyError:
            return {"ok": False, "error": f"unknown pro agent: {agent_id}"}
        clean = message.strip()
        if not clean:
            return {"ok": False, "error": "message is required"}
        self.store.append_message(agent.agent_id, "user", clean)
        try:
            reply = self._generate_reply(agent, clean)
            ok = True
        except Exception as exc:
            reply = f"DeepSeek Pro 调用失败：{exc}"
            ok = False
        self.store.append_message(agent.agent_id, "assistant", reply)
        artifact_id = self._maybe_save_reply_artifact(agent, reply)
        self._refresh_memory(agent)
        return {
            "ok": ok,
            "agent_id": agent.agent_id,
            "agent_name": agent.name,
            "model": self.model,
            "reply": reply,
            "artifact_id": artifact_id,
            "memory": self.store.get_memory(agent),
            "messages": self.store.list_messages(agent.agent_id),
        }

    def chat_many(self, requests: dict[str, str], max_workers: int = 4) -> dict[str, Any]:
        self._refresh_agents()
        clean_requests = {
            agent_id: message.strip()
            for agent_id, message in requests.items()
            if agent_id in self.agents and message.strip()
        }
        if not clean_requests:
            return {"ok": False, "error": "no valid agent requests", "results": {}}
        worker_count = max(1, min(max_workers, len(clean_requests)))
        results: dict[str, Any] = {}
        with ThreadPoolExecutor(max_workers=worker_count) as pool:
            futures = {
                pool.submit(self.chat, agent_id, message): agent_id
                for agent_id, message in clean_requests.items()
            }
            for future in as_completed(futures):
                agent_id = futures[future]
                try:
                    results[agent_id] = future.result()
                except Exception as exc:
                    results[agent_id] = {"ok": False, "agent_id": agent_id, "error": str(exc)}
        return {"ok": all(item.get("ok") for item in results.values()), "results": results}

    def dispatch_chat(
        self,
        *,
        agent_ids: list[str],
        message: str,
        max_workers: int = 4,
    ) -> dict[str, Any]:
        self._refresh_agents()
        clean_message = message.strip()
        if not clean_message:
            return {"ok": False, "error": "message is required", "events": []}
        selected = [agent_id for agent_id in agent_ids if agent_id in self.agents]
        if not selected:
            return {"ok": False, "error": "at least one valid agent_id is required", "events": []}

        if len(selected) == 1:
            result = self.chat(selected[0], clean_message)
            results = {selected[0]: result}
        else:
            result = self.chat_many(
                {agent_id: clean_message for agent_id in selected},
                max_workers=max_workers,
            )
            results = dict(result.get("results", {}))

        calls = []
        events: list[dict[str, Any]] = [
            {
                "kind": "user",
                "role": "user",
                "content": clean_message,
            },
            {
                "kind": "deepseek_call",
                "role": "system",
                "content": f"本轮调用 {len(selected)} 个 DeepSeek Pro",
                "agent_ids": selected,
            },
        ]
        for agent_id in selected:
            agent = self.agents[agent_id]
            item = dict(results.get(agent_id, {}))
            calls.append(
                {
                    "agent_id": agent_id,
                    "agent_name": agent.name,
                    "title": agent.title,
                    "ok": bool(item.get("ok")),
                    "model": item.get("model", self.model),
                    "artifact_id": item.get("artifact_id"),
                    "error": item.get("error"),
                }
            )
            events.append(
                {
                    "kind": "agent_reply",
                    "role": "assistant",
                    "agent_id": agent_id,
                    "agent_name": agent.name,
                    "title": agent.title,
                    "ok": bool(item.get("ok")),
                    "model": item.get("model", self.model),
                    "artifact_id": item.get("artifact_id"),
                    "content": item.get("reply") or item.get("error") or "",
                }
            )
        return {
            "ok": all(call["ok"] for call in calls),
            "mode": "single" if len(selected) == 1 else "multi",
            "agent_ids": selected,
            "calls": calls,
            "events": events,
            "results": results,
        }

    def run_competitor_scout_workflow(self, *, max_workers: int = 8) -> dict[str, Any]:
        agent = self._agent("similar_project_scout")
        start_message = (
            "自动竞品研究闭环启动：请在宿主工具返回后，基于真实数据输出名单、详细报告，"
            "再交给 Codex 评估哪些采用、哪些弃用。"
        )
        self.store.append_message(agent.agent_id, "user", start_message)
        tool_results = self._run_competitor_tools(max_workers=max_workers)
        report = self._generate_competitor_report(agent, tool_results)
        self.store.append_message(agent.agent_id, "assistant", report)
        codex_evaluation = self._codex_evaluate_competitor_report(tool_results, report)
        artifact_content = (
            "# 竞品侦察自动研究闭环\n\n"
            "## Pro 详细报告\n\n"
            f"{report}\n\n"
            "## Codex 采用/弃用评估\n\n"
            f"{codex_evaluation['markdown']}\n"
        )
        artifact_id = self.store.save_artifact(
            agent.agent_id,
            "竞品侦察自动研究闭环",
            artifact_content,
        )
        self._refresh_memory(agent)
        return {
            "ok": True,
            "workflow": "competitor_scout",
            "agent_id": agent.agent_id,
            "agent_name": agent.name,
            "artifact_id": artifact_id,
            "tool_results": tool_results,
            "report": report,
            "codex_evaluation": codex_evaluation,
            "messages": self.store.list_messages(agent.agent_id),
        }

    def run_self_upgrade_scout_workflow(self, *, max_workers: int = 8) -> dict[str, Any]:
        agent = self._agent("architecture_self_upgrade_scout")
        start_message = (
            "架构自我升级调研闭环启动：请基于宿主从 GitHub/Hacker News 拉回的真实资料，"
            "提出能完善当前控制层脚本和功能的升级建议。"
        )
        self.store.append_message(agent.agent_id, "user", start_message)
        tool_results = self._run_self_upgrade_tools(max_workers=max_workers)
        report = self._generate_self_upgrade_report(agent, tool_results)
        self.store.append_message(agent.agent_id, "assistant", report)
        codex_evaluation = self._codex_evaluate_self_upgrade_report(tool_results, report)
        artifact_content = (
            "# 架构自我升级调研闭环\n\n"
            "## DeepSeek Pro 升级报告\n\n"
            f"{report}\n\n"
            "## Codex 采用/暂缓/弃用评估\n\n"
            f"{codex_evaluation['markdown']}\n"
        )
        artifact_id = self.store.save_artifact(
            agent.agent_id,
            "架构自我升级调研闭环",
            artifact_content,
        )
        self._refresh_memory(agent)
        return {
            "ok": True,
            "workflow": "self_upgrade_scout",
            "agent_id": agent.agent_id,
            "agent_name": agent.name,
            "artifact_id": artifact_id,
            "tool_results": tool_results,
            "report": report,
            "codex_evaluation": codex_evaluation,
            "messages": self.store.list_messages(agent.agent_id),
        }

    def run_ai_breakthrough_scout_workflow(self, *, max_workers: int = 8) -> dict[str, Any]:
        agent = self._agent("ai_breakthrough_scout")
        start_message = (
            "AI 技术突破每日调研启动：请基于宿主从 arXiv、GitHub、Hacker News 拉回的真实资料，"
            "生成一份面向学习的中文详细解读文档。"
        )
        self.store.append_message(agent.agent_id, "user", start_message)
        tool_results = self._run_ai_breakthrough_tools(max_workers=max_workers)
        report = self._generate_ai_breakthrough_report(agent, tool_results)
        self.store.append_message(agent.agent_id, "assistant", report)
        codex_evaluation = self._codex_evaluate_ai_breakthrough_report(tool_results, report)
        artifact_content = (
            "# AI 技术突破每日学习文档\n\n"
            "## DeepSeek Pro 详细解读\n\n"
            f"{report}\n\n"
            "## Codex 学习价值评估\n\n"
            f"{codex_evaluation['markdown']}\n"
        )
        artifact_id = self.store.save_artifact(
            agent.agent_id,
            "AI 技术突破每日学习文档",
            artifact_content,
        )
        self._refresh_memory(agent)
        return {
            "ok": True,
            "workflow": "ai_breakthrough_scout",
            "agent_id": agent.agent_id,
            "agent_name": agent.name,
            "artifact_id": artifact_id,
            "tool_results": tool_results,
            "report": report,
            "codex_evaluation": codex_evaluation,
            "messages": self.store.list_messages(agent.agent_id),
        }

    def run_agent_tool_eval_workflow(
        self,
        agent_id: str,
        *,
        max_workers: int = 8,
    ) -> dict[str, Any]:
        if agent_id == "similar_project_scout":
            return self.run_competitor_scout_workflow(max_workers=max_workers)
        agent = self._agent(agent_id)
        tool_plan = AGENT_RESEARCH_TOOL_PLANS.get(agent_id)
        if not tool_plan:
            return {"ok": False, "error": f"no tool plan configured for {agent_id}"}
        start_message = (
            "自动工具评估闭环启动：宿主会先执行为你配置的工具计划；"
            "你只能基于真实工具返回生成详细报告；随后 Codex 会生成详细评估，等待用户最终审批。"
        )
        self.store.append_message(agent.agent_id, "user", start_message)
        tool_results = self._run_agent_research_tools(agent_id, max_workers=max_workers)
        report = self._generate_agent_research_report(agent, tool_results)
        self.store.append_message(agent.agent_id, "assistant", report)
        codex_evaluation = self._codex_evaluate_agent_research_report(agent, tool_results, report)
        artifact_content = (
            f"# {agent.name} 自动工具评估闭环\n\n"
            "## 工具计划\n\n"
            f"```json\n{json.dumps(list(tool_plan), ensure_ascii=False, indent=2)}\n```\n\n"
            "## Pro 详细报告\n\n"
            f"{report}\n\n"
            "## Codex 详细评估\n\n"
            f"{codex_evaluation['markdown']}\n"
        )
        artifact_id = self.store.save_artifact(
            agent.agent_id,
            f"{agent.name} 自动工具评估闭环",
            artifact_content,
        )
        self._refresh_memory(agent)
        return {
            "ok": True,
            "workflow": "agent_tool_eval",
            "agent_id": agent.agent_id,
            "agent_name": agent.name,
            "artifact_id": artifact_id,
            "tool_plan": list(tool_plan),
            "tool_results": tool_results,
            "report": report,
            "codex_evaluation": codex_evaluation,
            "messages": self.store.list_messages(agent.agent_id),
        }

    def run_core_four_tool_eval_workflow(self, *, max_workers: int = 8) -> dict[str, Any]:
        results: dict[str, Any] = {}
        worker_count = max(1, min(len(CORE_FOUR_AGENT_IDS), max_workers))
        with ThreadPoolExecutor(max_workers=worker_count) as pool:
            futures = {
                pool.submit(
                    self.run_agent_tool_eval_workflow,
                    agent_id,
                    max_workers=max_workers,
                ): agent_id
                for agent_id in CORE_FOUR_AGENT_IDS
            }
            for future in as_completed(futures):
                agent_id = futures[future]
                try:
                    results[agent_id] = future.result()
                except Exception as exc:
                    results[agent_id] = {"ok": False, "error": str(exc)}
        codex_summary = self._codex_evaluate_core_four_results(results)
        artifact_content = (
            "# 四个核心 Pro 自动工具评估总报告\n\n"
            "## Codex 总评估\n\n"
            f"{codex_summary['markdown']}\n\n"
            "## 分角色结果索引\n\n"
            + "\n".join(
                f"- `{agent_id}`：{item.get('artifact_id') or item.get('error')}"
                for agent_id, item in results.items()
            )
            + "\n"
        )
        artifact_id = self.store.save_artifact(
            "ai_tech_scout",
            "四个核心 Pro 自动工具评估总报告",
            artifact_content,
        )
        return {
            "ok": all(item.get("ok") for item in results.values()),
            "workflow": "core_four_tool_eval",
            "artifact_id": artifact_id,
            "results": results,
            "codex_evaluation": codex_summary,
        }

    def _run_competitor_tools(self, *, max_workers: int = 8) -> list[dict[str, Any]]:
        primary_results = self._run_tool_requests(
            list(COMPETITOR_SCOUT_TOOL_PLAN),
            max_workers=max_workers,
        )
        repo_names = _top_repo_names(primary_results, limit=5)
        readme_requests = [
            {
                "name": "github_readme_fetch",
                "arguments": {"repo": repo_name, "max_chars": 5000},
            }
            for repo_name in repo_names
        ]
        readme_results = self._run_tool_requests(readme_requests, max_workers=max_workers)
        return primary_results + readme_results

    def _run_self_upgrade_tools(self, *, max_workers: int = 8) -> list[dict[str, Any]]:
        primary_results = self._run_tool_requests(
            list(SELF_UPGRADE_TOOL_PLAN),
            max_workers=max_workers,
        )
        repo_names = _top_repo_names(primary_results, limit=6)
        readme_requests = [
            {
                "name": "github_readme_fetch",
                "arguments": {"repo": repo_name, "max_chars": 6000},
            }
            for repo_name in repo_names
        ]
        readme_results = self._run_tool_requests(readme_requests, max_workers=max_workers)
        return primary_results + readme_results

    def _run_ai_breakthrough_tools(self, *, max_workers: int = 8) -> list[dict[str, Any]]:
        arxiv_requests = [
            item for item in AI_BREAKTHROUGH_TOOL_PLAN if item["name"] == "arxiv_search"
        ]
        other_requests = [
            item for item in AI_BREAKTHROUGH_TOOL_PLAN if item["name"] != "arxiv_search"
        ]
        results: list[dict[str, Any]] = []
        for index, request in enumerate(arxiv_requests):
            if index:
                time.sleep(3)
            try:
                result = self.tools.run(request["name"], dict(request.get("arguments", {})))
            except Exception as exc:
                result = {"ok": False, "error": str(exc)}
            results.append({"request": request, "result": result})
        results.extend(self._run_tool_requests(other_requests, max_workers=max_workers))
        return results

    def _run_agent_research_tools(
        self,
        agent_id: str,
        *,
        max_workers: int = 8,
    ) -> list[dict[str, Any]]:
        primary_results = self._run_tool_requests(
            list(AGENT_RESEARCH_TOOL_PLANS.get(agent_id, ())),
            max_workers=max_workers,
        )
        repo_names = _top_repo_names(primary_results, limit=4)
        readme_requests = [
            {
                "name": "github_readme_fetch",
                "arguments": {"repo": repo_name, "max_chars": 6000},
            }
            for repo_name in repo_names
        ]
        return primary_results + self._run_tool_requests(readme_requests, max_workers=max_workers)

    def _run_tool_requests(
        self,
        requests: list[dict[str, Any]],
        *,
        max_workers: int = 8,
    ) -> list[dict[str, Any]]:
        if not requests:
            return []
        results: list[dict[str, Any]] = []
        worker_count = max(1, min(max_workers, len(requests)))
        with ThreadPoolExecutor(max_workers=worker_count) as pool:
            futures = {
                pool.submit(self.tools.run, item["name"], dict(item.get("arguments", {}))): item
                for item in requests
            }
            for future in as_completed(futures):
                request = futures[future]
                try:
                    result = future.result()
                except Exception as exc:
                    result = {"ok": False, "error": str(exc)}
                results.append(
                    {
                        "request": request,
                        "result": result,
                    }
                )
        return results

    def _generate_agent_research_report(
        self,
        agent: ProAgent,
        tool_results: list[dict[str, Any]],
    ) -> str:
        payload = {
            "agent": agent.__dict__,
            "workflow": "agent_tool_eval",
            "requirements": [
                "只基于宿主工具返回，不要编造未返回的事实、星数、日期、版权结论或产品能力。",
                "先列出本轮拿到的工具证据，再输出详细报告。",
                "报告必须包含：可采用点、不可采用点、数据缺口、建议交给 Codex 评估的事项。",
                "结尾必须给出 handoff 摘要，便于 Codex 做采用/暂缓/弃用评估。",
            ],
            "tool_results": tool_results,
        }
        if self.client is None:
            return _fallback_agent_research_report(agent, tool_results)
        system = (
            f"你是 {agent.name}。宿主已经把你需要的工具结果取回。"
            "请基于真实工具返回生成中文详细研究报告。"
            "不得把经验判断写成事实；没有证据时写数据缺口。"
        )
        return self.client.chat(system=system, user=json.dumps(payload, ensure_ascii=False)).strip()

    def _codex_evaluate_agent_research_report(
        self,
        agent: ProAgent,
        tool_results: list[dict[str, Any]],
        report: str,
    ) -> dict[str, Any]:
        if agent.agent_id == "young_ux_scout":
            return _codex_eval_young_ux(tool_results, report)
        if agent.agent_id == "persona_scout":
            return _codex_eval_persona(tool_results, report)
        if agent.agent_id == "ai_tech_scout":
            return _codex_eval_ai_tech(tool_results, report)
        return _codex_eval_generic(agent, tool_results, report)

    def _codex_evaluate_core_four_results(self, results: dict[str, Any]) -> dict[str, Any]:
        lines = [
            "### Codex 四角色总评估",
            "",
            "| 角色 | 状态 | 采纳建议 | 需要用户审批 |",
            "|---|---|---|---|",
        ]
        approval_items: list[str] = []
        for agent_id in CORE_FOUR_AGENT_IDS:
            item = results.get(agent_id, {})
            evaluation = item.get("codex_evaluation", {})
            status = "完成" if item.get("ok") else "失败"
            summary = evaluation.get("short_recommendation") or "查看分角色评估"
            approvals = evaluation.get("approval_items") or []
            if approvals:
                approval_items.extend(str(entry) for entry in approvals)
            lines.append(
                f"| `{agent_id}` | {status} | {summary} | {len(approvals)} 项 |"
            )
        lines.extend(
            [
                "",
                "#### 建议你最终审批的事项",
                "",
            ]
        )
        if approval_items:
            for index, item in enumerate(approval_items, start=1):
                lines.append(f"{index}. {item}")
        else:
            lines.append("暂无明确审批项。")
        lines.extend(
            [
                "",
                "#### Codex 总结",
                "",
                "- 任何 Pro 的输出都不能直接进入实现，必须经过本评估报告和用户审批。",
                "- 工具证据不足的建议只进入候选池，不进入第一轮实现。",
                "- 已有工具闭环可复用到后续新增 Pro。",
            ]
        )
        return {
            "ok": True,
            "approval_required": True,
            "approval_items": approval_items,
            "markdown": "\n".join(lines),
        }

    def _generate_competitor_report(
        self,
        agent: ProAgent,
        tool_results: list[dict[str, Any]],
    ) -> str:
        payload = {
            "workflow": "competitor_scout",
            "requirements": [
                "基于真实工具返回，不要再使用预估星数或预估更新时间。",
                "返回一个候选项目名单，包含项目名、链接、stars、最近更新时间、相似度、证据来源。",
                "输出详细报告：架构做法、可学习优点、不适合照搬点、数据缺口。",
                "最后给出可交付 Codex 的 handoff 摘要。",
            ],
            "tool_results": tool_results,
        }
        if self.client is None:
            return _fallback_competitor_report(tool_results)
        system = (
            f"你是 {agent.name}。你刚刚要求宿主执行竞品侦察工具。"
            "现在宿主已经返回真实工具数据。请基于数据生成中文精简但具体的竞品名单和详细报告。"
            "不能编造未返回的星数、更新时间或事实；不确定的地方标记为数据缺口。"
            "最后输出给 Codex 的 handoff 摘要。"
        )
        return self.client.chat(system=system, user=json.dumps(payload, ensure_ascii=False)).strip()

    def _generate_self_upgrade_report(
        self,
        agent: ProAgent,
        tool_results: list[dict[str, Any]],
    ) -> str:
        payload = {
            "workflow": "self_upgrade_scout",
            "current_architecture": {
                "long_lived_layer": "ProAgentService + SQLite roles/messages/memory/artifacts",
                "short_lived_layer": "ExecutorPool with deepseek_flash and deepseek_pro_1/2/3",
                "tool_boundary": "DeepSeek asks; host executes tools; Codex evaluates before implementation",
            },
            "requirements": [
                "基于真实工具返回，不要编造项目数据。",
                "找出可提升当前脚本的功能：artifact 浏览、对话可见性、长期记忆、任务队列、审批、安全、测试、自我升级闭环。",
                "每条建议必须包含来源证据、当前架构落点、实现优先级、风险和建议的下一步小改动。",
                "最后输出给 Codex 的 handoff 摘要。",
            ],
            "tool_results": tool_results,
        }
        if self.client is None:
            return _fallback_self_upgrade_report(tool_results)
        system = (
            f"你是 {agent.name}。你正在帮助 Muti-agent-Architecture 做自我升级调研。"
            "宿主已返回 GitHub/Hacker News 等真实工具数据。请生成中文升级报告，"
            "重点落到当前仓库可以改的脚本、工作台、工具层、状态层和测试层。"
            "不能编造未返回的事实；不确定处标为数据缺口。"
        )
        return self.client.chat(system=system, user=json.dumps(payload, ensure_ascii=False)).strip()

    def _generate_ai_breakthrough_report(
        self,
        agent: ProAgent,
        tool_results: list[dict[str, Any]],
    ) -> str:
        payload = {
            "workflow": "ai_breakthrough_scout",
            "requirements": [
                "基于真实工具返回，不要编造论文、星数、时间或结论。",
                "区分 arXiv 预印本、GitHub 项目、Hacker News 社区讨论和已验证产品能力。",
                "输出中文学习文档：今日重点、每项突破的技术原理、为什么重要、风险/数据缺口、适合我学习的路线。",
                "最后给出 3-5 个建议我今天深入阅读或实践的方向。",
            ],
            "tool_results": tool_results,
        }
        if self.client is None:
            return _fallback_ai_breakthrough_report(tool_results)
        system = (
            f"你是 {agent.name}。你每天为用户整理 AI 技术突破学习文档。"
            "宿主已经返回 arXiv、GitHub、Hacker News 的真实资料。"
            "请生成中文、结构化、适合学习的详细解读。不能把社区热度当作已验证突破；"
            "不能编造未返回的事实。"
        )
        return self.client.chat(system=system, user=json.dumps(payload, ensure_ascii=False)).strip()

    def _codex_evaluate_competitor_report(
        self,
        tool_results: list[dict[str, Any]],
        report: str,
    ) -> dict[str, Any]:
        candidates = _extract_repo_candidates(tool_results)
        decisions = []
        for candidate in candidates[:8]:
            text = (
                f"{candidate.get('name', '')} "
                f"{candidate.get('description', '')} "
                f"{candidate.get('homepage', '')}"
            ).lower()
            name = str(candidate.get("name") or "").lower()
            stars = int(candidate.get("stars") or 0)
            if name == "maojindao55/botgroup.chat":
                decision = "采用"
                rationale = "核心竞品，真实星数和更新时间较强；重点学习调度器、群聊消息流、角色配置和移动端入口。"
            elif name == "agnaistic/agnai":
                decision = "采用"
                rationale = "成熟角色聊天项目；重点学习角色卡、Provider 适配、PWA、Guest 模式和长期记忆/传说书设计。"
            elif name == "maojindao55/botgroup.chat-server":
                decision = "部分采用"
                rationale = "适合学习 Docker 化、Go 后端、Redis/认证等部署层做法；业务逻辑需先读代码验证。"
            elif stars < 10:
                decision = "暂缓"
                rationale = "相似度可能有用，但星数和成熟度偏低，先作为灵感池，不进入第一轮架构采用。"
            elif any(token in text for token in ("agnai", "character", "roleplay", "chat")):
                decision = "采用/借鉴"
                rationale = "与角色卡、场景聊天、前端群聊体验高度相关，可学习其信息架构和角色持久化做法。"
            elif any(token in text for token in ("multi-agent", "agent", "orchestrator")):
                decision = "部分采用"
                rationale = "与多 Agent 调度相关，但需要先验证是否适合当前控制层的长期 Pro/工具回填架构。"
            else:
                decision = "暂缓"
                rationale = "目前证据不足，先保留在候选池，等待更明确的 README 或官网数据。"
            decisions.append(
                {
                    "project": candidate.get("name"),
                    "url": candidate.get("url"),
                    "stars": candidate.get("stars"),
                    "updated_at": candidate.get("updated_at"),
                    "decision": decision,
                    "rationale": rationale,
                }
            )
        for site in _extract_site_candidates(tool_results):
            url = str(site.get("url") or "")
            excerpt = str(site.get("excerpt") or "").lower()
            if "botgroup" in url or "机器人群聊" in excerpt or "group" in excerpt:
                decisions.append(
                    {
                        "project": "Botgroup.chat",
                        "url": url,
                        "stars": None,
                        "updated_at": "官网抓取，未知",
                        "decision": "部分采用",
                        "rationale": "可学习群聊入口、机器人群聊定位和前端配置化部署；后端闭源，不能照搬实现。",
                    }
                )
            elif "agnai" in url or "ai chat" in excerpt:
                decisions.append(
                    {
                        "project": "Agnai.chat",
                        "url": url,
                        "stars": None,
                        "updated_at": "官网抓取，未知",
                        "decision": "采用/借鉴",
                        "rationale": "可学习角色聊天、PWA、Provider 适配和用户会话体验；具体实现需以开源仓库/README 再验证。",
                    }
                )
        rejected_patterns = [
            {
                "item": "直接复制竞品代码或视觉设计",
                "decision": "弃用",
                "rationale": "会带来许可证、版权和产品同质化风险；只抽象架构模式和交互原则。",
            },
            {
                "item": "直接复用 AGPL 项目源码",
                "decision": "弃用",
                "rationale": "例如 agnai 为 AGPL-3.0，源码复用会影响后续闭源/比赛交付边界；只学习架构与数据结构思想。",
            },
            {
                "item": "强绑定 Telegram/单平台机器人的实现",
                "decision": "弃用/后置",
                "rationale": "当前目标是控制层和通用群聊平台，平台耦合会降低可迁移性。",
            },
            {
                "item": "让 Pro Agent 假装已联网",
                "decision": "弃用",
                "rationale": "必须坚持工具返回事实、Pro 总结、Codex 评估、用户审批的闭环。",
            },
        ]
        markdown_lines = [
            "### Codex 评估结论",
            "",
            "#### 建议采用或部分采用",
            "",
            "| 项目 | stars | 更新时间 | 结论 | 理由 |",
            "|---|---:|---|---|---|",
        ]
        for item in decisions:
            markdown_lines.append(
                f"| [{item['project']}]({item['url']}) | {item.get('stars') or '未知'} | "
                f"{item.get('updated_at') or '未知'} | {item['decision']} | {item['rationale']} |"
            )
        markdown_lines.extend(
            [
                "",
                "#### 建议弃用或后置",
                "",
                "| 项目/做法 | 结论 | 理由 |",
                "|---|---|---|",
            ]
        )
        for item in rejected_patterns:
            markdown_lines.append(f"| {item['item']} | {item['decision']} | {item['rationale']} |")
        markdown_lines.extend(
            [
                "",
                "#### 需要你审批的决策",
                "",
                "1. 是否把排名最高的角色群聊/角色卡方案纳入当前产品架构参考。",
                "2. 是否把 README 抓取和报告生成流程作为其他 Pro 研究员的通用能力。",
                "3. 是否继续扩展 Devpost、Reddit、Hacker News 等外部资料源。",
            ]
        )
        return {
            "ok": True,
            "approval_required": True,
            "decisions": decisions,
            "rejected": rejected_patterns,
            "markdown": "\n".join(markdown_lines),
            "source_report_chars": len(report),
        }

    def _codex_evaluate_self_upgrade_report(
        self,
        tool_results: list[dict[str, Any]],
        report: str,
    ) -> dict[str, Any]:
        repo_candidates = _extract_repo_candidates(tool_results)
        forum_candidates = _extract_forum_candidates(tool_results)
        decisions = []
        for candidate in repo_candidates[:10]:
            name = str(candidate.get("name") or "")
            lowered = f"{name} {candidate.get('description', '')}".lower()
            if name == "langchain-ai/langgraph":
                decision = "采用"
                rationale = "用作生产化 LangGraph checkpoint/fan-out/fan-in 参考，但当前标准库 runner 继续保留。"
                next_step = "新增 docs/architecture_upgrade_backlog.md 中的 LangGraph 持久化迁移条目。"
            elif name == "lastmile-ai/mcp-agent":
                decision = "采用/借鉴"
                rationale = "与 MCP 工具层、tool server 编排高度相关，可学习工具发现、执行链和安全边界。"
                next_step = "为 ExternalToolRegistry 增加工具调用审计和来源记录。"
            elif name == "crewAIInc/crewAI":
                decision = "部分采用"
                rationale = "可学习角色/任务/crew 配置思路，但不直接引入重框架，避免控制层复杂化。"
                next_step = "把 ProAgent role 配置从代码种子扩展到 JSON/YAML profile。"
            elif name == "microsoft/autogen":
                decision = "部分采用"
                rationale = "可参考多 Agent 对话与 human-in-the-loop 模式；不照搬其运行时。"
                next_step = "为工作台增加对话/文档可见性和审批动作入口。"
            elif any(token in lowered for token in ("mcp", "tool", "agent")):
                decision = "候选"
                rationale = "与工具层或 Agent 编排相关，需要阅读 README 后判断是否轻量可迁移。"
                next_step = "进入下一轮 README 精读与最小功能映射。"
            elif any(token in lowered for token in ("memory", "workflow", "queue")):
                decision = "候选"
                rationale = "可能改善长期记忆、工作流或队列，但需要验证成熟度和维护状态。"
                next_step = "记录为 backlog，等当前 artifact/对话可视化完成后再评估。"
            else:
                decision = "暂缓"
                rationale = "当前证据不足，暂不进入实现。"
                next_step = "保留链接，不做代码改动。"
            decisions.append(
                {
                    "project": candidate.get("name"),
                    "url": candidate.get("url"),
                    "stars": candidate.get("stars"),
                    "updated_at": candidate.get("updated_at"),
                    "decision": decision,
                    "rationale": rationale,
                    "next_step": next_step,
                }
            )
        forum_items = []
        for item in forum_candidates[:5]:
            forum_items.append(
                {
                    "title": item.get("title"),
                    "url": item.get("url"),
                    "points": item.get("points"),
                    "decision": "参考",
                    "rationale": "社区讨论只作为趋势和痛点信号，不作为代码实现依据。",
                }
            )
        rejected_patterns = [
            {
                "item": "让 DeepSeek Pro 自动修改本仓库代码",
                "decision": "弃用",
                "rationale": "必须保持 Pro 研究、Codex 实现、用户审批三段式边界。",
            },
            {
                "item": "一次性引入多个大型 Agent 框架",
                "decision": "弃用",
                "rationale": "会破坏当前轻量标准库骨架；应优先吸收模式，再逐步替换实现。",
            },
            {
                "item": "未审计的外部脚本自动执行",
                "decision": "弃用",
                "rationale": "自我升级只能生成建议和本地补丁，不能自动运行远端脚本。",
            },
        ]
        markdown_lines = [
            "### Codex 自我升级评估",
            "",
            "#### 建议进入升级候选池",
            "",
            "| 项目 | stars | 更新时间 | 结论 | 下一步 | 理由 |",
            "|---|---:|---|---|---|---|",
        ]
        for item in decisions:
            markdown_lines.append(
                f"| [{item['project']}]({item['url']}) | {item.get('stars') or '未知'} | "
                f"{item.get('updated_at') or '未知'} | {item['decision']} | {item['next_step']} | {item['rationale']} |"
            )
        markdown_lines.extend(
            [
                "",
                "#### 程序员社区信号",
                "",
                "| 讨论 | points | 结论 | 理由 |",
                "|---|---:|---|---|",
            ]
        )
        for item in forum_items:
            markdown_lines.append(
                f"| [{item['title']}]({item['url']}) | {item.get('points') or '未知'} | "
                f"{item['decision']} | {item['rationale']} |"
            )
        markdown_lines.extend(
            [
                "",
                "#### 明确弃用",
                "",
                "| 做法 | 结论 | 理由 |",
                "|---|---|---|",
            ]
        )
        for item in rejected_patterns:
            markdown_lines.append(f"| {item['item']} | {item['decision']} | {item['rationale']} |")
        markdown_lines.extend(
            [
                "",
                "#### 下一轮建议",
                "",
                "1. 先把 Pro Agent artifact 和对话可见性做成稳定工作台能力。",
                "2. 再为自我升级报告生成 backlog 文档和审批状态。",
                "3. 最后评估 LangGraph checkpoint、MCP 工具审计、角色 profile 化三条生产化路线。",
            ]
        )
        return {
            "ok": True,
            "approval_required": True,
            "decisions": decisions,
            "forum_items": forum_items,
            "rejected": rejected_patterns,
            "markdown": "\n".join(markdown_lines),
            "source_report_chars": len(report),
        }

    def _codex_evaluate_ai_breakthrough_report(
        self,
        tool_results: list[dict[str, Any]],
        report: str,
    ) -> dict[str, Any]:
        papers = _extract_arxiv_candidates(tool_results)
        repos = _extract_repo_candidates(tool_results)
        forums = _extract_forum_candidates(tool_results)
        markdown_lines = [
            "### Codex 学习价值评估",
            "",
            "#### 今日优先学习",
            "",
            "| 类型 | 名称 | 来源 | 建议 | 理由 |",
            "|---|---|---|---|---|",
        ]
        for paper in papers[:6]:
            title = paper.get("title")
            markdown_lines.append(
                f"| 论文 | [{title}]({paper.get('url')}) | arXiv {paper.get('published') or '未知'} | 精读摘要/方法 | "
                "预印本适合跟踪方向，但需要等待复现和同行验证。 |"
            )
        for repo in repos[:4]:
            markdown_lines.append(
                f"| 开源项目 | [{repo.get('name')}]({repo.get('url')}) | GitHub {repo.get('stars') or '未知'} stars | 读 README/跑 demo | "
                "可观察工程实现和社区活跃度，但不要直接复用未审计代码。 |"
            )
        for item in forums[:3]:
            markdown_lines.append(
                f"| 社区讨论 | [{item.get('title')}]({item.get('url')}) | Hacker News {item.get('points') or '未知'} points | 看讨论分歧 | "
                "社区热度只作为趋势信号。 |"
            )
        markdown_lines.extend(
            [
                "",
                "#### 审核建议",
                "",
                "1. 标记真正值得精读的论文或项目。",
                "2. 把可落地的工程实践转给架构自我升级 Pro 进入 Codex 评估。",
                "3. 对未验证突破保持观察，不进入实现计划。",
            ]
        )
        return {
            "ok": True,
            "approval_required": True,
            "papers": papers,
            "repos": repos[:8],
            "forum_items": forums[:8],
            "markdown": "\n".join(markdown_lines),
            "source_report_chars": len(report),
        }

    def manual_seed(self) -> str:
        self._refresh_agents()
        return json.dumps(
            {
                "agents": [agent.__dict__ for agent in self.agents.values()],
                "tools": self.tools.describe(),
                "rules": {
                    "deepseek_does_not_browse_by_itself": True,
                    "host_runs_tools": True,
                    "secrets_never_enter_prompt": True,
                    "codex_evaluates_before_implementation": True,
                },
            },
            ensure_ascii=False,
            indent=2,
        )

    def write_tool_manual(self, output_path: str | Path = "docs/deepseek_pro_tool_manual.md") -> Path:
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        seed = self.manual_seed()
        if self.client is None:
            content = _fallback_manual(seed)
            output.write_text(content, encoding="utf-8")
            self.store.save_artifact("ai_tech_scout", "DeepSeek Pro 工具说明", content)
            return output
        system = (
            "你是 Muti-agent-Architecture 的 DeepSeek Pro 工具文档员。"
            "请写一份中文维护文档，解释长期 Pro Agent 如何请求外部工具、Codex/宿主如何执行工具、"
            "如何保存会话记忆、如何控制密钥/额度/引用/版权风险。不要包含任何真实 API key。"
        )
        content = self.client.chat(system=system, user=seed)
        rendered = content.strip() + "\n"
        output.write_text(rendered, encoding="utf-8")
        self.store.save_artifact("ai_tech_scout", "DeepSeek Pro 工具说明", rendered)
        return output

    def _agent(self, agent_id: str) -> ProAgent:
        self._refresh_agents()
        if agent_id not in self.agents:
            raise KeyError(f"unknown pro agent: {agent_id}")
        return self.agents[agent_id]

    def _agent_summary(self, agent: ProAgent) -> dict[str, Any]:
        return {
            "agent_id": agent.agent_id,
            "name": agent.name,
            "title": agent.title,
            "mission": agent.mission,
            "memory": self.store.get_memory(agent),
            "tool_hints": agent.default_tool_hints,
        }

    def _maybe_save_reply_artifact(self, agent: ProAgent, reply: str) -> str | None:
        clean = reply.strip()
        if len(clean) < 1200 and not clean.startswith("#"):
            return None
        title = _artifact_title_from_reply(clean)
        return self.store.save_artifact(agent.agent_id, title, clean)

    def _generate_reply(self, agent: ProAgent, message: str) -> str:
        if self.client is None:
            return (
                f"我是 {agent.name}，当前 DeepSeek key 未配置或不可用。\n"
                f"长期任务：{agent.mission}\n"
                f"你的消息：{message}\n"
                "如需外部资料，请让 Codex/宿主调用工具层后把观察结果回填给我。"
            )
        history = self.store.list_messages(agent.agent_id, limit=16)
        payload = {
            "current_message": message,
            "long_term_memory": self.store.get_memory(agent),
            "recent_history": history,
            "available_tools": self.tools.describe(),
        }
        system = (
            f"你是长期存在的 DeepSeek Pro 研究员：{agent.name}。\n"
            f"头衔：{agent.title}\n"
            f"长期任务：{agent.mission}\n"
            "你不是一次性聊天 bot，而是 Codex 多智能体控制层的一名长期同事。\n"
            "如果需要联网或 GitHub 搜索，不要假装已经搜索；请明确提出工具调用请求和参数。\n"
            "输出要具体、可执行，并说明哪些结论可交给 Codex 评估。"
        )
        return self.client.chat(system=system, user=json.dumps(payload, ensure_ascii=False)).strip()

    def _refresh_memory(self, agent: ProAgent) -> None:
        current = self.store.get_memory(agent)
        history = self.store.list_messages(agent.agent_id, limit=6)
        additions = []
        for item in history[-4:]:
            speaker = "用户" if item["role"] == "user" else agent.name
            additions.append(f"{speaker}: {item['content'][:260]}")
        if additions:
            self.store.update_memory(agent.agent_id, current + "\n\n最近对话摘要：\n" + "\n".join(additions))


def _fallback_manual(seed: str) -> str:
    return f"""# DeepSeek Pro 工具说明

> 当前未配置 DeepSeek，本文档由 fallback 生成。配置 `DEEPSEEK_API_KEY` 后可运行：
>
> `python -m orchestrator.pro_agent_cli manual`

## 工具层原则

DeepSeek Pro 不直接联网。长期 Pro Agent 只能提出工具调用请求；Codex/宿主执行工具，把结果回填给 Agent。

## Seed

```json
{seed}
```
"""


def _fallback_competitor_report(tool_results: list[dict[str, Any]]) -> str:
    candidates = _extract_repo_candidates(tool_results)
    lines = [
        "# 竞品侦察报告",
        "",
        "> 当前 DeepSeek Pro 不可用，以下报告由宿主基于工具返回生成。",
        "",
        "| 项目 | stars | 更新时间 | 链接 |",
        "|---|---:|---|---|",
    ]
    for item in candidates[:10]:
        lines.append(
            f"| {item.get('name')} | {item.get('stars') or '未知'} | "
            f"{item.get('updated_at') or '未知'} | {item.get('url') or ''} |"
        )
    if not candidates:
        lines.append("| 暂无有效 GitHub 搜索结果 | 未知 | 未知 |  |")
    lines.extend(
        [
            "",
            "## 初步可学习做法",
            "",
            "- 学习角色卡、场景配置、群聊消息流和持久化记录等通用产品结构。",
            "- 学习多 Agent 调度中的上下文隔离、工具回填和最终评估流程。",
            "",
            "## 不适合照搬",
            "",
            "- 不直接复制代码、视觉设计或特定平台绑定实现。",
            "- 不使用未由工具返回的数据替代真实星数和更新时间。",
        ]
    )
    return "\n".join(lines)


def _fallback_self_upgrade_report(tool_results: list[dict[str, Any]]) -> str:
    candidates = _extract_repo_candidates(tool_results)
    forum_items = _extract_forum_candidates(tool_results)
    lines = [
        "# 架构自我升级调研报告",
        "",
        "> 当前 DeepSeek Pro 不可用，以下报告由宿主基于工具返回生成。",
        "",
        "## GitHub 候选项目",
        "",
        "| 项目 | stars | 更新时间 | 链接 |",
        "|---|---:|---|---|",
    ]
    for item in candidates[:12]:
        lines.append(
            f"| {item.get('name')} | {item.get('stars') or '未知'} | "
            f"{item.get('updated_at') or '未知'} | {item.get('url') or ''} |"
        )
    if not candidates:
        lines.append("| 暂无有效 GitHub 搜索结果 | 未知 | 未知 |  |")
    lines.extend(
        [
            "",
            "## 程序员社区信号",
            "",
            "| 讨论 | points | 链接 |",
            "|---|---:|---|",
        ]
    )
    for item in forum_items[:8]:
        lines.append(
            f"| {item.get('title')} | {item.get('points') or '未知'} | "
            f"{item.get('url') or item.get('hn_url') or ''} |"
        )
    if not forum_items:
        lines.append("| 暂无有效 Hacker News 搜索结果 | 未知 |  |")
    lines.extend(
        [
            "",
            "## 建议优先升级点",
            "",
            "- 把长期 Pro 的 artifact 和对话记录做成可浏览、可复制、可审查的工作台能力。",
            "- 为每次自我升级调研保存报告、来源、Codex 评估和审批状态。",
            "- 增强工具层审计：记录每次外部工具调用参数、来源 URL、返回时间和截断策略。",
            "- 逐步评估 LangGraph checkpoint、MCP agent 工具编排、角色 profile 化，不一次性重构运行时。",
            "",
            "## 不适合自动执行",
            "",
            "- 不自动运行外部仓库脚本。",
            "- 不让 DeepSeek Pro 直接修改代码。",
            "- 不跳过 Codex 评估和用户审批。",
        ]
    )
    return "\n".join(lines)


def _fallback_ai_breakthrough_report(tool_results: list[dict[str, Any]]) -> str:
    papers = _extract_arxiv_candidates(tool_results)
    repos = _extract_repo_candidates(tool_results)
    forums = _extract_forum_candidates(tool_results)
    lines = [
        "# AI 技术突破每日学习文档",
        "",
        "> 当前 DeepSeek Pro 不可用，以下文档由宿主基于工具返回生成。",
        "",
        "## 今日论文线索",
        "",
        "| 论文 | 发布时间 | 分类 | 链接 |",
        "|---|---|---|---|",
    ]
    for paper in papers[:10]:
        lines.append(
            f"| {paper.get('title')} | {paper.get('published') or '未知'} | "
            f"{', '.join(paper.get('categories') or [])} | {paper.get('url') or ''} |"
        )
    if not papers:
        lines.append("| 暂无有效 arXiv 结果 | 未知 |  |  |")
    lines.extend(
        [
            "",
            "## 今日开源/工程线索",
            "",
            "| 项目 | stars | 更新时间 | 链接 |",
            "|---|---:|---|---|",
        ]
    )
    for repo in repos[:8]:
        lines.append(
            f"| {repo.get('name')} | {repo.get('stars') or '未知'} | "
            f"{repo.get('updated_at') or '未知'} | {repo.get('url') or ''} |"
        )
    if not repos:
        lines.append("| 暂无有效 GitHub 结果 | 未知 | 未知 |  |")
    lines.extend(
        [
            "",
            "## 今日社区讨论",
            "",
            "| 讨论 | points | 链接 |",
            "|---|---:|---|",
        ]
    )
    for item in forums[:8]:
        lines.append(
            f"| {item.get('title')} | {item.get('points') or '未知'} | "
            f"{item.get('url') or item.get('hn_url') or ''} |"
        )
    if not forums:
        lines.append("| 暂无有效 Hacker News 结果 | 未知 |  |")
    lines.extend(
        [
            "",
            "## 学习建议",
            "",
            "- 先精读论文摘要、方法和实验限制，不把预印本当作已验证突破。",
            "- 对高活跃开源项目先读 README、issue 和 license，再决定是否实践。",
            "- 把可迁移到本控制层的工程实践交给架构自我升级 Pro 做 Codex 评估。",
        ]
    )
    return "\n".join(lines)


def _fallback_agent_research_report(agent: ProAgent, tool_results: list[dict[str, Any]]) -> str:
    repos = _extract_repo_candidates(tool_results)
    sites = _extract_site_candidates(tool_results)
    forums = _extract_forum_candidates(tool_results)
    papers = _extract_arxiv_candidates(tool_results)
    lines = [
        f"# {agent.name} 工具回填研究报告",
        "",
        "> 当前 DeepSeek Pro 不可用，以下报告由宿主基于工具返回生成。",
        "",
        "## 工具证据概览",
        "",
        f"- GitHub 仓库候选：{len(repos)}",
        f"- 网页抓取结果：{len(sites)}",
        f"- Hacker News 讨论：{len(forums)}",
        f"- arXiv 论文：{len(papers)}",
        "",
        "## 候选证据",
        "",
        "| 类型 | 名称/标题 | 指标 | 链接 |",
        "|---|---|---:|---|",
    ]
    for repo in repos[:8]:
        lines.append(f"| GitHub | {repo.get('name')} | {repo.get('stars') or '未知'} | {repo.get('url') or ''} |")
    for site in sites[:5]:
        lines.append(f"| Web | {site.get('url')} | - | {site.get('url')} |")
    for paper in papers[:5]:
        lines.append(f"| arXiv | {paper.get('title')} | - | {paper.get('url') or ''} |")
    for item in forums[:5]:
        lines.append(f"| HN | {item.get('title')} | {item.get('points') or '未知'} | {item.get('url') or item.get('hn_url') or ''} |")
    lines.extend(
        [
            "",
            "## 初步结论",
            "",
            "- 这些证据已经可以进入 Codex 评估，但不能直接实施。",
            "- 证据不足或来源不权威的建议只能进入候选池。",
            "- 需要用户审批后，Codex 才能把其中的建议转成具体实现任务。",
        ]
    )
    return "\n".join(lines)


def _codex_eval_generic(agent: ProAgent, tool_results: list[dict[str, Any]], report: str) -> dict[str, Any]:
    markdown = (
        f"### Codex 对 {agent.name} 的详细评估\n\n"
        "#### 结论\n\n"
        "- 该报告已完成工具回填，可以作为候选输入。\n"
        "- 由于没有专用评估规则，暂不建议直接采用具体实现。\n\n"
        "#### 审批项\n\n"
        "1. 是否为该角色补充专用 Codex 评估规则。\n"
        "2. 是否把本轮报告加入长期候选池。\n"
    )
    return {
        "ok": True,
        "approval_required": True,
        "short_recommendation": "暂缓，先补专用评估规则",
        "approval_items": [
            f"是否为 {agent.name} 增加专用评估规则。",
        ],
        "markdown": markdown,
        "source_report_chars": len(report),
    }


def _codex_eval_young_ux(tool_results: list[dict[str, Any]], report: str) -> dict[str, Any]:
    repos = _extract_repo_candidates(tool_results)
    sites = _extract_site_candidates(tool_results)
    markdown_lines = [
        "### Codex 对年轻化体验 Pro 的详细评估",
        "",
        "#### 建议采用",
        "",
        "| 方向 | 结论 | 理由 |",
        "|---|---|---|",
        "| 一级角色/群聊入口 | 采用 | 能直接降低上手成本，且与群聊产品核心一致。 |",
        "| 状态反馈 | 采用 | 在线、生成中、未读、工具执行中等状态能增强临场感。 |",
        "| 空状态和骨架屏 | 采用 | 实现成本低，能改善首次体验。 |",
        "| 核心动作两步内完成 | 采用 | 可作为 UI 验收指标。 |",
        "",
        "#### 部分采用",
        "",
        "| 方向 | 结论 | 理由 |",
        "|---|---|---|",
        "| 角色切换中枢 | 部分采用 | 先做清晰标签/列表，暂不做复杂环形转盘。 |",
        "| 微交互动画 | 部分采用 | 先加发送、加载、成功反馈，不做粒子和重动效。 |",
        "",
        "#### 暂缓或弃用",
        "",
        "| 方向 | 结论 | 理由 |",
        "|---|---|---|",
        "| 重玻璃拟态/霓虹主题 | 暂缓 | 容易喧宾夺主，且可能影响可读性。 |",
        "| 复杂瀑布流 | 暂缓 | 当前核心是群聊和角色调度，不是内容社区。 |",
        "",
        "#### 工具证据",
        "",
        f"- GitHub UI 候选：{len(repos)} 个。",
        f"- Web 设计资料：{len(sites)} 个。",
        "",
        "#### 需要你审批",
        "",
        "1. 是否批准第一版只采用低成本入口、状态反馈和空状态。",
        "2. 是否暂缓复杂动效与内容流。",
    ]
    return {
        "ok": True,
        "approval_required": True,
        "short_recommendation": "部分采用：先做低成本入口和反馈",
        "approval_items": [
            "批准年轻化 UI 第一版只采用低成本入口、状态反馈和空状态。",
            "确认复杂动效、环形转盘和瀑布流暂缓。",
        ],
        "repos": repos[:8],
        "sites": sites[:8],
        "markdown": "\n".join(markdown_lines),
        "source_report_chars": len(report),
    }


def _codex_eval_persona(tool_results: list[dict[str, Any]], report: str) -> dict[str, Any]:
    sites = _extract_site_candidates(tool_results)
    repos = _extract_repo_candidates(tool_results)
    markdown_lines = [
        "### Codex 对人设雷达 Pro 的详细评估",
        "",
        "#### 建议采用",
        "",
        "| 人设方向 | 结论 | 理由 |",
        "|---|---|---|",
        "| 公共领域/古典文学原型 | 采用 | 可学习资料丰富，版权风险相对低。 |",
        "| 受启发的虚构角色 | 采用 | 避免直接模仿真人或现代 IP。 |",
        "| 侦探型、哲学诘问型、古典军师型、讽刺评论型 | 采用 | 适合转成稳定角色卡和场景模板。 |",
        "",
        "#### 限制条件",
        "",
        "| 对象 | 结论 | 理由 |",
        "|---|---|---|",
        "| 鲁迅风格 | 仅可做虚构评论员 | 不使用姓名、肖像、生平和可识别真人身份。 |",
        "| 福尔摩斯 | 只基于公版与通用推理风格 | 不模仿现代影视改编。 |",
        "| 爱丽丝/疯帽子/德古拉 | 避免现代影视视觉元素 | 原作公版不等于所有改编元素可用。 |",
        "",
        "#### 弃用",
        "",
        "- 直接使用真人姓名/肖像做商业角色。",
        "- 直接复刻现代影视、游戏、动漫 IP 的外观或台词。",
        "- 使用不明授权角色数据集。",
        "",
        "#### 工具证据",
        "",
        f"- 版权/公共领域网页证据：{len(sites)} 个。",
        f"- GitHub/文本资料候选：{len(repos)} 个。",
        "",
        "#### 需要你审批",
        "",
        "1. 是否批准第一批角色只使用公共领域/古典原型。",
        "2. 是否批准真实人物只做“受风格启发”的虚构角色。",
    ]
    return {
        "ok": True,
        "approval_required": True,
        "short_recommendation": "部分采用：公共领域优先，真人严格虚构化",
        "approval_items": [
            "批准第一批角色模板只使用公共领域/古典原型。",
            "确认真实人物只做受风格启发的虚构角色，不使用姓名或肖像。",
        ],
        "sites": sites[:8],
        "repos": repos[:8],
        "markdown": "\n".join(markdown_lines),
        "source_report_chars": len(report),
    }


def _codex_eval_ai_tech(tool_results: list[dict[str, Any]], report: str) -> dict[str, Any]:
    repos = _extract_repo_candidates(tool_results)
    forums = _extract_forum_candidates(tool_results)
    papers = _extract_arxiv_candidates(tool_results)
    markdown_lines = [
        "### Codex 对 AI 技术哨兵 Pro 的详细评估",
        "",
        "#### 建议采用",
        "",
        "| 方向 | 结论 | 理由 |",
        "|---|---|---|",
        "| 工具层审计 | 采用 | 当前长期 Pro 架构已经依赖工具回填，需要记录参数、来源、时间和截断策略。 |",
        "| Artifact-first 输出 | 采用 | 所有研究结果必须保存为 artifact，便于用户审批和后续追踪。 |",
        "| MCP/tool registry 思路 | 部分采用 | 可学习协议边界，但先保留当前标准库工具注册表。 |",
        "",
        "#### 部分采用或暂缓",
        "",
        "| 方向 | 结论 | 理由 |",
        "|---|---|---|",
        "| LangGraph checkpoint | 部分采用 | 适合未来生产化，但当前轻量 runner 不急于替换。 |",
        "| AutoGen/CrewAI | 暂缓 | 可参考多 Agent 对话模式，不直接引入重框架。 |",
        "| Deep research 自动循环 | 暂缓 | 需要先完善预算、停止条件和引用审计。 |",
        "",
        "#### 弃用",
        "",
        "- 未经审批让外部 Agent 自动改代码。",
        "- 未经审计运行远端脚本。",
        "- 把社区热度当作已经验证的技术结论。",
        "",
        "#### 工具证据",
        "",
        f"- GitHub 候选：{len(repos)} 个。",
        f"- Hacker News 讨论：{len(forums)} 个。",
        f"- arXiv 论文：{len(papers)} 个。",
        "",
        "#### 需要你审批",
        "",
        "1. 是否批准下一步实现工具调用审计表。",
        "2. 是否批准 artifact-first 作为所有 Pro 工作流的强制输出。",
        "3. 是否把 LangGraph checkpoint 和 MCP 适配放入后续路线图。",
    ]
    return {
        "ok": True,
        "approval_required": True,
        "short_recommendation": "采用工具审计和 artifact-first，暂缓重框架",
        "approval_items": [
            "批准实现工具调用审计表。",
            "批准 artifact-first 作为所有 Pro 工作流强制输出。",
            "确认 LangGraph checkpoint 和 MCP 适配进入后续路线图而非立即重构。",
        ],
        "repos": repos[:10],
        "forum_items": forums[:8],
        "papers": papers[:8],
        "markdown": "\n".join(markdown_lines),
        "source_report_chars": len(report),
    }
