"""
WebSearchTool — 联网搜索工具

搜索策略（按优先级，自动选择第一个可用的）：
  1. Bing Search HTML 爬取（全球可用，无需 API Key）
  2. SearXNG 公共实例（无需 API Key）
  3. Brave Search API（需配置 BRAVE_SEARCH_API_KEY 环境变量）
  4. SerpAPI（需配置 SERPAPI_KEY 环境变量）

返回标题、URL、摘要列表供 LLM 参考。
"""
from __future__ import annotations

import asyncio
import html
import logging
import re
from typing import Any, Optional

import aiohttp
from bs4 import BeautifulSoup

from . import BaseTool, RiskInfo, ToolResult

logger = logging.getLogger(__name__)

# ─── 默认搜索结果条数 ───
DEFAULT_NUM_RESULTS = 5
# ─── 请求超时（秒）───
REQUEST_TIMEOUT = 8

# Brave Search API endpoint
BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"
# SerpAPI endpoint
SERPAPI_URL = "https://serpapi.com/search"

# 常用 User-Agent
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


class WebSearchTool(BaseTool):
    """
    联网搜索工具。LLM 可以调用此工具查询最新信息。

    搜索策略（按优先级）：
    1. Bing Search HTML 爬取（无需 API Key，国内/国际均可访问）
    2. SearXNG 公共实例（无需 API Key）
    3. Brave Search API（需 BRAVE_SEARCH_API_KEY）
    4. SerpAPI（需 SERPAPI_KEY）
    """

    name = "web_search"
    description = (
        "Search the web for up-to-date information. "
        "Use this tool when you need current information that may not be in your training data, "
        "such as latest research papers, recent events, software documentation, "
        "or any factual question that requires verification from the internet. "
        "Returns a list of search results with title, URL, and snippet."
    )
    schema_ = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query. Be specific and concise for better results.",
            },
            "num_results": {
                "type": "integer",
                "description": "Number of search results to return (default: 5, max: 10)",
                "default": DEFAULT_NUM_RESULTS,
                "minimum": 1,
                "maximum": 10,
            },
            "freshness": {
                "type": "string",
                "enum": ["day", "week", "month", "year", "any"],
                "default": "any",
                "description": (
                    "Time filter for search results: "
                    "'day' = past 24h, 'week' = past week, 'month' = past month, "
                    "'year' = past year, 'any' = no filter."
                ),
            },
        },
        "required": ["query"],
    }

    def risk_assessment(self, params: dict) -> "RiskInfo":
        return RiskInfo(
            risk_level="safe",
            requires_confirmation=False,
            description=f"Search the web for: {params.get('query', '?')}",
        )

    async def execute(self, params: dict) -> ToolResult:
        query = params.get("query", "").strip()
        if not query:
            raise ValueError("query is required for web_search")

        num_results = min(max(params.get("num_results", DEFAULT_NUM_RESULTS), 1), 10)
        freshness = params.get("freshness", "any")

        # ── API providers first (sequential, more reliable) ──
        brave_key = self._get_env_key("BRAVE_SEARCH_API_KEY")
        if brave_key:
            results = await self._search_brave(query, num_results, freshness, brave_key)
            if self._results_relevant(query, results):
                return ToolResult(data={
                    "query": query,
                    "num_results": len(results),
                    "results": results,
                    "source": "brave",
                })

        serpapi_key = self._get_env_key("SERPAPI_KEY")
        if serpapi_key:
            results = await self._search_serpapi(query, num_results, serpapi_key)
            if self._results_relevant(query, results):
                return ToolResult(data={
                    "query": query,
                    "num_results": len(results),
                    "results": results,
                    "source": "serpapi",
                })

        # ── HTML-scraping providers run concurrently for low latency ──
        _html_providers = [
            ("searxng", self._search_searxng(query, num_results)),
            ("duckduckgo", self._search_duckduckgo(query, num_results)),
            ("bing", self._search_bing(query, num_results)),
            ("baidu", self._search_baidu(query, num_results)),
        ]
        _html_providers.append(("github", self._search_github(query, num_results)))

        completed = await asyncio.gather(
            *[coro for _, coro in _html_providers],
            return_exceptions=True,
        )

        best_effort_results: tuple[str, list[dict]] | None = None
        for (source_name, _), result in zip(_html_providers, completed):
            if isinstance(result, Exception):
                logger.warning("[WebSearch] %s failed with exception: %s", source_name, result)
                continue
            if self._results_relevant(query, result):
                return ToolResult(data={
                    "query": query,
                    "num_results": len(result),
                    "results": result,
                    "source": source_name,
                })
            if result:
                best_effort_results = best_effort_results or (source_name, result)

        if best_effort_results:
            source, fallback_results = best_effort_results
            return ToolResult(data={
                "query": query,
                "num_results": len(fallback_results),
                "results": fallback_results,
                "source": source,
                "relevance_warning": "Results may be weakly related; verify before citing.",
            })

        # 全部失败
        raise RuntimeError(
            "All search providers failed. "
            "Configure one of: BRAVE_SEARCH_API_KEY, SERPAPI_KEY environment variable, "
            "or ensure network access to SearXNG/DuckDuckGo/Bing."
        )

    # ─── Bing Search HTML 爬取 ───

    async def _search_bing(self, query: str, num_results: int) -> list[dict]:
        """通过 Bing 搜索 HTML 页面爬取结果（无需 API Key，全球可用）。"""
        try:
            url = "https://www.bing.com/search"
            params = {"q": query, "count": str(num_results)}
            headers = {
                "User-Agent": UA,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
            }

            timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url, params=params, headers=headers) as resp:
                    if resp.status != 200:
                        logger.warning("[WebSearch] Bing returned status %d", resp.status)
                        return []
                    html_text = await resp.text(errors="replace")

            return self._parse_bing_html(html_text, num_results)

        except Exception as exc:
            logger.warning("[WebSearch] Bing search failed: %s", exc)
            return []

    def _parse_bing_html(self, html_text: str, num_results: int) -> list[dict]:
        """解析 Bing 搜索结果 HTML（使用 BeautifulSoup）。"""
        try:
            soup = BeautifulSoup(html_text, "lxml")
        except Exception:
            soup = BeautifulSoup(html_text, "html.parser")

        results: list[dict] = []

        # Bing 结果在 <li class="b_algo"> 中
        for item in soup.select("li.b_algo")[:num_results]:
            # 标题和 URL: <h2><a href="...">...</a></h2>
            h2 = item.select_one("h2 a")
            if not h2:
                continue
            raw_url = h2.get("href", "")
            title = h2.get_text(strip=True)
            if not title or not raw_url:
                continue

            # 摘要: <p> 或 <div class="b_caption">
            snippet_el = item.select_one(".b_caption p") or item.select_one("p")
            snippet = snippet_el.get_text(strip=True) if snippet_el else ""

            results.append({
                "title": title,
                "url": raw_url,
                "snippet": snippet[:400] if snippet else "",
            })

        return results

    # ─── SearXNG 公共实例 ───


    async def _search_baidu(self, query: str, num_results: int) -> list[dict]:
        """通过百度搜索 HTML 页面爬取结果（无需 API Key，中国可用）。
        
        百度没有公开的免费 Web Search API。可配置环境变量：
        BAIDU_SEARCH_API_KEY — 通过百度AI开放平台接入（需企业认证）。
        当前使用 HTML 爬取作为免 Key 方案。
        """
        try:
            url = "https://www.baidu.com/s"
            params = {"wd": query, "rn": str(num_results)}
            headers = {
                "User-Agent": UA,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
            timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url, params=params, headers=headers) as resp:
                    if resp.status != 200:
                        logger.warning("[WebSearch] Baidu returned status %d", resp.status)
                        return []
                    html_text = await resp.text(errors="replace")
            return self._parse_baidu_html(html_text, num_results)
        except Exception as exc:
            logger.warning("[WebSearch] Baidu search failed: %s", exc)
            return []
    
    def _parse_baidu_html(self, html_text: str, num_results: int) -> list[dict]:
        """解析百度搜索结果 HTML。"""
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_text, "lxml")
        except Exception:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_text, "html.parser")
        results: list[dict] = []
        for item in soup.select(".c-container, .result, .result-op")[:num_results]:
            h3 = item.select_one("h3.t a") or item.select_one("h3 a") or item.select_one("a")
            if not h3:
                continue
            title = h3.get_text(strip=True)
            raw_url = h3.get("href", "")
            if not title:
                continue
            snippet_el = item.select_one(".c-abstract") or item.select_one(".c-span-last")
            snippet = snippet_el.get_text(" ", strip=True) if snippet_el else ""
            results.append({
                "title": title,
                "url": raw_url if raw_url.startswith("http") else f"https://www.baidu.com/link?url={raw_url}",
                "snippet": snippet[:400] if snippet else "",
            })
        return results
    
    async def _search_searxng(self, query: str, num_results: int) -> list[dict]:
        """通过 SearXNG 公共实例搜索（无需 API Key，返回 JSON）。"""
        instances = [
            "https://searx.be",
            "https://search.bus-hit.me",
            "https://searx.tiekoetter.net",
        ]

        for base_url in instances:
            try:
                url = f"{base_url}/search"
                params = {
                    "q": query,
                    "format": "json",
                    "pageno": 1,
                }
                headers = {"User-Agent": UA, "Accept": "application/json"}

                timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    async with session.get(url, params=params, headers=headers) as resp:
                        if resp.status != 200:
                            continue
                        try:
                            data = await resp.json()
                        except Exception:
                            continue

                results: list[dict] = []
                for item in (data.get("results") or [])[:num_results]:
                    results.append({
                        "title": item.get("title", ""),
                        "url": item.get("url", ""),
                        "snippet": (item.get("content") or "")[:300],
                    })
                if results:
                    return results

            except Exception as exc:
                logger.warning("[WebSearch] SearXNG (%s) failed: %s", base_url, exc)
                continue

        return []

    async def _search_github(self, query: str, num_results: int) -> list[dict]:
        """Search GitHub repositories as a zero-key fallback for software/tool queries."""
        code_tokens = {'github', 'git', 'repo', 'repository', 'raspa', 'raspa3', 'vasp', 'pacmof', 'software', 'package'}
        if not any(token in query.lower() for token in code_tokens):
            return []
        try:
            url = "https://api.github.com/search/repositories"
            params = {"q": query.replace("GitHub", "").replace("github", "").strip() or query, "per_page": str(min(num_results, 10))}
            headers = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
            timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url, params=params, headers=headers) as resp:
                    if resp.status != 200:
                        logger.warning("[WebSearch] GitHub search returned status %d", resp.status)
                        return []
                    data = await resp.json()
            results = []
            for item in (data.get("items") or [])[:num_results]:
                results.append({
                    "title": item.get("full_name") or item.get("name") or "",
                    "url": item.get("html_url") or "",
                    "snippet": (item.get("description") or "")[:400],
                })
            return results
        except Exception as exc:
            logger.warning("[WebSearch] GitHub search failed: %s", exc)
            return []

    # ─── Brave Search API ───

    async def _search_duckduckgo(self, query: str, num_results: int) -> list[dict]:
        """Search DuckDuckGo HTML endpoint without an API key."""
        try:
            url = "https://duckduckgo.com/html/"
            params = {"q": query}
            headers = {
                "User-Agent": UA,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
            }
            timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(url, params=params, headers=headers) as resp:
                    if resp.status != 200:
                        logger.warning("[WebSearch] DuckDuckGo returned status %d", resp.status)
                        return []
                    html_text = await resp.text(errors="replace")
            soup = BeautifulSoup(html_text, "html.parser")
            results: list[dict] = []
            for item in soup.select(".result")[:num_results]:
                link = item.select_one(".result__a")
                if not link:
                    continue
                title = link.get_text(" ", strip=True)
                raw_url = link.get("href", "")
                snippet_el = item.select_one(".result__snippet")
                snippet = snippet_el.get_text(" ", strip=True) if snippet_el else ""
                if title and raw_url:
                    results.append({"title": title, "url": raw_url, "snippet": snippet[:400]})
            return results
        except Exception as exc:
            logger.warning("[WebSearch] DuckDuckGo search failed: %s", exc)
            return []

    async def _search_brave(
        self, query: str, num_results: int, freshness: str, api_key: str
    ) -> list[dict]:
        """通过 Brave Search API 搜索（需要 API Key）。"""
        try:
            headers = {
                "Accept": "application/json",
                "X-Subscription-Token": api_key,
            }
            params = {
                "q": query,
                "count": min(num_results, 10),
            }
            freshness_map = {"day": "pd", "week": "pw", "month": "pm", "year": "py"}
            if freshness in freshness_map:
                params["freshness"] = freshness_map[freshness]

            timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(BRAVE_SEARCH_URL, params=params, headers=headers) as resp:
                    if resp.status != 200:
                        logger.warning("[WebSearch] Brave Search returned status %d", resp.status)
                        return []
                    data = await resp.json()

            results: list[dict] = []
            for item in (data.get("web") or {}).get("results") or []:
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "snippet": (item.get("description") or "")[:300],
                })
            return results

        except Exception as exc:
            logger.warning("[WebSearch] Brave Search failed: %s", exc)
            return []

    # ─── SerpAPI ───

    async def _search_serpapi(self, query: str, num_results: int, api_key: str) -> list[dict]:
        """通过 SerpAPI 搜索（需要 API Key，每月 100 次免费）。"""
        try:
            params = {
                "q": query,
                "api_key": api_key,
                "num": str(num_results),
            }
            timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(SERPAPI_URL, params=params) as resp:
                    if resp.status != 200:
                        logger.warning("[WebSearch] SerpAPI returned status %d", resp.status)
                        return []
                    data = await resp.json()

            results: list[dict] = []
            for item in (data.get("organic_results") or [])[:num_results]:
                results.append({
                    "title": item.get("title", ""),
                    "url": item.get("link", ""),
                    "snippet": (item.get("snippet") or "")[:300],
                })
            return results

        except Exception as exc:
            logger.warning("[WebSearch] SerpAPI failed: %s", exc)
            return []

    # ─── 辅助方法 ───

    @staticmethod
    def _get_env_key(key_name: str) -> Optional[str]:
        import os
        return os.getenv(key_name) or None

    @staticmethod
    def _strip_html(text: str) -> str:
        """移除 HTML 标签并解码实体。"""
        text = re.sub(r"<[^>]+>", "", text)
        text = html.unescape(text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    @staticmethod
    def _results_relevant(query: str, results: list[dict]) -> bool:
        if not results:
            return False
        tokens = [
            token.lower()
            for token in re.findall(r"[A-Za-z0-9][A-Za-z0-9_.+-]{2,}", query)
            if token.lower() not in {"the", "and", "with", "for", "from", "github", "search"}
        ]
        if not tokens:
            return True
        haystack = " ".join(
            f"{item.get('title', '')} {item.get('url', '')} {item.get('snippet', '')}"
            for item in results
        ).lower()
        return any(token in haystack for token in tokens)
