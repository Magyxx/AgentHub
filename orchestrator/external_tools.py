from __future__ import annotations

import json
import base64
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ToolSpec:
    name: str
    purpose: str
    inputs: dict[str, str]
    output: str
    limits: list[str]


class ExternalToolRegistry:
    """Host-owned external tools for long-lived Pro agents.

    DeepSeek Pro agents do not browse by themselves. They request tools,
    Codex/the host executes them, and observations are fed back into chats.
    """

    def __init__(self) -> None:
        self.specs = [
            ToolSpec(
                name="github_repo_search",
                purpose="Search public GitHub repositories by keyword.",
                inputs={
                    "query": "Search terms",
                    "limit": "1-10",
                    "sort": "stars, updated, best-match",
                    "order": "desc or asc",
                },
                output="Repository list with name, url, stars, language, description, updated_at, pushed_at, homepage, license.",
                limits=["Public GitHub only.", "No private repo access.", "Subject to rate limits."],
            ),
            ToolSpec(
                name="github_repo_fetch",
                purpose="Fetch metadata for one public GitHub repository.",
                inputs={"repo": "owner/name or GitHub repository URL"},
                output="Repository metadata including name, url, stars, language, description, updated_at, pushed_at, homepage, license.",
                limits=["Public GitHub only.", "No private repo access.", "Subject to rate limits."],
            ),
            ToolSpec(
                name="github_readme_fetch",
                purpose="Fetch the README of a public GitHub repository.",
                inputs={"repo": "owner/name or GitHub repository URL", "max_chars": "Character budget"},
                output="README excerpt, source URL, and repository name.",
                limits=["Public GitHub only.", "README text is truncated.", "Respect copyright limits."],
            ),
            ToolSpec(
                name="url_fetch",
                purpose="Fetch a public HTTP/HTTPS page excerpt for later summarization.",
                inputs={"url": "Public URL", "max_chars": "Character budget"},
                output="Text excerpt, content type, and source URL.",
                limits=["No login/cookie support.", "Skips binary content.", "Respect copyright limits."],
            ),
            ToolSpec(
                name="hackernews_search",
                purpose="Search Hacker News stories through the public Algolia API.",
                inputs={
                    "query": "Search terms",
                    "limit": "1-10",
                },
                output="Story list with title, url, points, author, created_at, and comment count.",
                limits=["Public Hacker News only.", "No login/cookie support.", "Subject to Algolia rate limits."],
            ),
            ToolSpec(
                name="arxiv_search",
                purpose="Search recent arXiv papers for AI research updates.",
                inputs={
                    "query": "arXiv search query, e.g. cat:cs.AI OR cat:cs.CL",
                    "limit": "1-20",
                },
                output="Recent paper list with title, url, authors, published date, categories, and abstract excerpt.",
                limits=["Public arXiv only.", "Abstracts are truncated.", "Not peer-review validation."],
            ),
            ToolSpec(
                name="codex_evaluation_handoff",
                purpose="Package a Pro Agent recommendation for Codex evaluation.",
                inputs={"agent_id": "Pro agent id", "brief": "Recommendation brief"},
                output="Structured handoff object; does not modify files.",
                limits=["Codex must approve implementation.", "No direct source edits."],
            ),
        ]

    def describe(self) -> list[dict[str, Any]]:
        return [
            {
                "name": spec.name,
                "purpose": spec.purpose,
                "inputs": spec.inputs,
                "output": spec.output,
                "limits": spec.limits,
            }
            for spec in self.specs
        ]

    def run(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name == "github_repo_search":
            return self.github_repo_search(
                query=str(arguments.get("query", "")),
                limit=int(arguments.get("limit", 5)),
                sort=str(arguments.get("sort", "stars")),
                order=str(arguments.get("order", "desc")),
            )
        if name == "github_repo_fetch":
            return self.github_repo_fetch(repo=str(arguments.get("repo", "")))
        if name == "github_readme_fetch":
            return self.github_readme_fetch(
                repo=str(arguments.get("repo", "")),
                max_chars=int(arguments.get("max_chars", 6000)),
            )
        if name == "url_fetch":
            return self.url_fetch(
                url=str(arguments.get("url", "")),
                max_chars=int(arguments.get("max_chars", 6000)),
            )
        if name == "hackernews_search":
            return self.hackernews_search(
                query=str(arguments.get("query", "")),
                limit=int(arguments.get("limit", 5)),
            )
        if name == "arxiv_search":
            return self.arxiv_search(
                query=str(arguments.get("query", "cat:cs.AI OR cat:cs.CL OR cat:cs.LG")),
                limit=int(arguments.get("limit", 10)),
            )
        if name == "codex_evaluation_handoff":
            return self.codex_evaluation_handoff(
                agent_id=str(arguments.get("agent_id", "")),
                brief=str(arguments.get("brief", "")),
            )
        return {"ok": False, "error": f"unknown tool: {name}"}

    def github_repo_search(
        self,
        *,
        query: str,
        limit: int = 5,
        sort: str = "stars",
        order: str = "desc",
    ) -> dict[str, Any]:
        if not query.strip():
            return {"ok": False, "error": "query is required"}
        limit = max(1, min(limit, 10))
        sort = sort if sort in {"stars", "forks", "help-wanted-issues", "updated", "best-match"} else "stars"
        order = order if order in {"asc", "desc"} else "desc"
        params = {"q": query, "order": order, "per_page": str(limit)}
        if sort != "best-match":
            params["sort"] = sort
        url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
            params
        )
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "MutiAgentArchitecture"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            return {"ok": False, "error": str(exc)}

        results = []
        for item in body.get("items", [])[:limit]:
            results.append(_repo_summary(item))
        return {
            "ok": True,
            "tool": "github_repo_search",
            "query": query,
            "sort": sort,
            "order": order,
            "results": results,
        }

    def github_repo_fetch(self, *, repo: str) -> dict[str, Any]:
        repo_name = _normalize_github_repo(repo)
        if not repo_name:
            return {"ok": False, "error": "repo must be owner/name or a GitHub repository URL"}
        url = f"https://api.github.com/repos/{repo_name}"
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "MutiAgentArchitecture"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            return {"ok": False, "error": str(exc), "repo": repo_name}
        return {"ok": True, "tool": "github_repo_fetch", "repo": repo_name, "result": _repo_summary(body)}

    def github_readme_fetch(self, *, repo: str, max_chars: int = 6000) -> dict[str, Any]:
        repo_name = _normalize_github_repo(repo)
        if not repo_name:
            return {"ok": False, "error": "repo must be owner/name or a GitHub repository URL"}
        max_chars = max(1000, min(max_chars, 20000))
        url = f"https://api.github.com/repos/{repo_name}/readme"
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "MutiAgentArchitecture"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            return {"ok": False, "error": str(exc), "repo": repo_name}
        content = body.get("content", "")
        encoding = body.get("encoding", "")
        if encoding == "base64":
            text = base64.b64decode(content).decode("utf-8", errors="replace")
        else:
            text = str(content)
        return {
            "ok": True,
            "tool": "github_readme_fetch",
            "repo": repo_name,
            "url": body.get("html_url") or f"https://github.com/{repo_name}",
            "excerpt": text[:max_chars],
        }

    def url_fetch(self, *, url: str, max_chars: int = 6000) -> dict[str, Any]:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            return {"ok": False, "error": "only http/https urls are allowed"}
        max_chars = max(1000, min(max_chars, 20000))
        request = urllib.request.Request(url, headers={"User-Agent": "MutiAgentArchitecture"})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                content_type = response.headers.get("content-type", "")
                if not any(token in content_type for token in ("text", "json", "html")):
                    return {"ok": False, "error": f"unsupported content type: {content_type}"}
                text = response.read(max_chars * 2).decode("utf-8", errors="replace")
        except urllib.error.URLError as exc:
            return {"ok": False, "error": str(exc)}
        return {
            "ok": True,
            "tool": "url_fetch",
            "url": url,
            "content_type": content_type,
            "excerpt": text[:max_chars],
        }

    def hackernews_search(self, *, query: str, limit: int = 5) -> dict[str, Any]:
        if not query.strip():
            return {"ok": False, "error": "query is required"}
        limit = max(1, min(limit, 10))
        url = "https://hn.algolia.com/api/v1/search?" + urllib.parse.urlencode(
            {
                "query": query,
                "tags": "story",
                "hitsPerPage": str(limit),
            }
        )
        request = urllib.request.Request(url, headers={"User-Agent": "MutiAgentArchitecture"})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            return {"ok": False, "error": str(exc)}

        results = []
        for item in body.get("hits", [])[:limit]:
            results.append(
                {
                    "title": item.get("title"),
                    "url": item.get("url") or f"https://news.ycombinator.com/item?id={item.get('objectID')}",
                    "hn_url": f"https://news.ycombinator.com/item?id={item.get('objectID')}",
                    "points": item.get("points"),
                    "comments": item.get("num_comments"),
                    "author": item.get("author"),
                    "created_at": item.get("created_at"),
                }
            )
        return {
            "ok": True,
            "tool": "hackernews_search",
            "query": query,
            "results": results,
        }

    def arxiv_search(self, *, query: str, limit: int = 10) -> dict[str, Any]:
        if not query.strip():
            return {"ok": False, "error": "query is required"}
        limit = max(1, min(limit, 20))
        url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
            {
                "search_query": query,
                "start": "0",
                "max_results": str(limit),
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            }
        )
        request = urllib.request.Request(url, headers={"User-Agent": "MutiAgentArchitecture"})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                raw = response.read().decode("utf-8", errors="replace")
        except urllib.error.URLError as exc:
            return {"ok": False, "error": str(exc)}

        namespace = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
        try:
            root = ET.fromstring(raw)
        except ET.ParseError as exc:
            return {"ok": False, "error": f"arXiv parse failed: {exc}"}

        results = []
        for entry in root.findall("atom:entry", namespace):
            title = " ".join((entry.findtext("atom:title", default="", namespaces=namespace) or "").split())
            summary = " ".join((entry.findtext("atom:summary", default="", namespaces=namespace) or "").split())
            authors = [
                author.findtext("atom:name", default="", namespaces=namespace)
                for author in entry.findall("atom:author", namespace)
            ]
            categories = [
                category.attrib.get("term")
                for category in entry.findall("atom:category", namespace)
                if category.attrib.get("term")
            ]
            results.append(
                {
                    "title": title,
                    "url": entry.findtext("atom:id", default="", namespaces=namespace),
                    "published": entry.findtext("atom:published", default="", namespaces=namespace),
                    "updated": entry.findtext("atom:updated", default="", namespaces=namespace),
                    "authors": [author for author in authors if author],
                    "categories": categories,
                    "abstract": summary[:1800],
                }
            )
        return {
            "ok": True,
            "tool": "arxiv_search",
            "query": query,
            "results": results[:limit],
        }

    def codex_evaluation_handoff(self, *, agent_id: str, brief: str) -> dict[str, Any]:
        if not agent_id or not brief.strip():
            return {"ok": False, "error": "agent_id and brief are required"}
        return {
            "ok": True,
            "tool": "codex_evaluation_handoff",
            "agent_id": agent_id,
            "brief": brief,
            "status": "ready_for_codex_evaluation",
            "note": "This tool packages recommendations only; Codex decides implementation.",
        }


def _normalize_github_repo(value: str) -> str:
    clean = value.strip().removesuffix(".git")
    if not clean:
        return ""
    parsed = urllib.parse.urlparse(clean)
    if parsed.netloc.endswith("github.com"):
        parts = [part for part in parsed.path.strip("/").split("/") if part]
        if len(parts) >= 2:
            return f"{parts[0]}/{parts[1].removesuffix('.git')}"
    if "/" in clean and " " not in clean and "://" not in clean:
        owner, name, *_ = clean.strip("/").split("/")
        return f"{owner}/{name.removesuffix('.git')}"
    return ""


def _repo_summary(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": item.get("full_name"),
        "url": item.get("html_url"),
        "stars": item.get("stargazers_count"),
        "forks": item.get("forks_count"),
        "open_issues": item.get("open_issues_count"),
        "language": item.get("language"),
        "description": item.get("description"),
        "homepage": item.get("homepage"),
        "license": (item.get("license") or {}).get("spdx_id"),
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at"),
        "pushed_at": item.get("pushed_at"),
    }
