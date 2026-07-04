"""Academic literature search tools using free public APIs.

Provides access to PubMed, arXiv, and CrossRef without API keys.
Follows the nature-academic-search skill's strategy: free APIs first,
HTML scraping as fallback.

Pubmed: NCBI E-utilities API (free, no key needed for low-rate)
arXiv: Official API (free, no key needed)
CrossRef: REST API (free, polite pool)
"""
from __future__ import annotations

import json
import logging
import re
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import quote

import aiohttp

from . import BaseTool, RiskInfo, ToolResult

logger = logging.getLogger(__name__)

TIMEOUT = 15
UA = "MatGen/1.0 (Academic Search; mailto:user@example.com)"

# ─── Free Academic Search APIs ───

PUBMED_SEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
PUBMED_FETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
PUBMED_SUMMARY = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"

ARXIV_SEARCH = "https://export.arxiv.org/api/query"
CROSSREF_SEARCH = "https://api.crossref.org/works"
OPENALEX_SEARCH = "https://api.openalex.org/works"
WIKIPEDIA_SEARCH = "https://en.wikipedia.org/w/api.php"


async def _fetch_json(url: str, params: dict | None = None, headers: dict | None = None) -> dict | None:
    """Simple HTTP GET with JSON response."""
    try:
        hdrs = {"User-Agent": UA, **(headers or {})}
        timeout = aiohttp.ClientTimeout(total=TIMEOUT)
        async with aiohttp.ClientSession(timeout=timeout) as sess:
            async with sess.get(url, params=params, headers=hdrs) as resp:
                if resp.status != 200:
                    logger.warning("HTTP %d from %s", resp.status, url)
                    return None
                return await resp.json()
    except Exception as exc:
        logger.warning("Request to %s failed: %s", url, exc)
        return None


async def _fetch_text(url: str, params: dict | None = None, headers: dict | None = None) -> str | None:
    """Simple HTTP GET returning text."""
    try:
        hdrs = {"User-Agent": UA, **(headers or {})}
        timeout = aiohttp.ClientTimeout(total=TIMEOUT)
        async with aiohttp.ClientSession(timeout=timeout) as sess:
            async with sess.get(url, params=params, headers=hdrs) as resp:
                if resp.status != 200:
                    logger.warning("HTTP %d from %s", resp.status, url)
                    return None
                return await resp.text()
    except Exception as exc:
        logger.warning("Request to %s failed: %s", url, exc)
        return None


def _safe_text(el: ET.Element | None, tag: str) -> str:
    if el is None:
        return ""
    found = el.find(tag)
    return (found.text or "").strip() if found is not None else ""


def _arxiv_author_text(el: ET.Element) -> str:
    """Extract author name from arXiv XML entry."""
    name = _safe_text(el, "{http://www.w3.org/2005/Atom}name")
    return name


class SearchAcademicLiteratureTool(BaseTool):
    name = "search_academic_literature"
    description = (
        "Search academic literature across PubMed, arXiv, and CrossRef. "
        "Returns paper title, authors, journal, year, DOI, and abstract snippet. "
        "Best for research paper discovery and computational parameter extraction."
    )
    schema_ = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query (supports PubMed/arXiv syntax)"},
            "source": {
                "type": "string",
                "enum": ["auto", "pubmed", "arxiv", "crossref"],
                "default": "auto",
                "description": "Preferred source. 'auto' tries all and returns best results.",
            },
            "max_results": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
            "year_from": {"type": "integer", "description": "Earliest publication year"},
            "year_to": {"type": "integer", "description": "Latest publication year"},
        },
        "required": ["query"],
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo("safe", False, f'Search academic literature: {params.get("query", "")}')

    async def execute(self, params: dict) -> ToolResult:
        query = params.get("query", "").strip()
        if not query:
            raise ValueError("query is required")
        max_results = min(max(params.get("max_results", 5), 1), 20)
        source = params.get("source", "auto")
        year_from = params.get("year_from")
        year_to = params.get("year_to")

        all_results: list[dict] = []
        sources_tried: list[str] = []

        if source in ("auto", "pubmed"):
            sources_tried.append("pubmed")
            try:
                results = await self._search_pubmed(query, max_results, year_from, year_to)
                all_results.extend(results)
            except Exception as exc:
                logger.warning("PubMed search failed: %s", exc)

        if source in ("auto", "arxiv") and (source == "arxiv" or len(all_results) < max_results):
            sources_tried.append("arxiv")
            try:
                results = await self._search_arxiv(query, max_results, year_from, year_to)
                all_results.extend(results)
            except Exception as exc:
                logger.warning("arXiv search failed: %s", exc)

        if source in ("auto", "crossref") and (source == "crossref" or len(all_results) < max_results):
            sources_tried.append("crossref")
            try:
                results = await self._search_crossref(query, max_results, year_from, year_to)
                all_results.extend(results)
            except Exception as exc:
                logger.warning("CrossRef search failed: %s", exc)

        # OpenAlex — 最推荐的材料科学学术搜索，完全免费，无需 API Key
        if source == "auto" or len(all_results) < max_results:
            sources_tried.append("openalex")
            try:
                results = await self._search_openalex(query, max_results, year_from, year_to)
                all_results.extend(results)
            except Exception as exc:
                logger.warning("OpenAlex search failed: %s", exc)

        # Wikipedia — 百科查询，完全免费，无需 API Key
        if source == "auto" or len(all_results) < max_results:
            sources_tried.append("wikipedia")
            try:
                results = await self._search_wikipedia(query, max_results)
                all_results.extend(results)
            except Exception as exc:
                logger.warning("Wikipedia search failed: %s", exc)

        # Deduplicate by title similarity
        seen_titles: set[str] = set()
        deduped: list[dict] = []
        for r in all_results:
            key = (r.get("title") or "").lower().strip()[:60]
            if key and key not in seen_titles:
                seen_titles.add(key)
                deduped.append(r)
            if len(deduped) >= max_results:
                break

        if not deduped:
            raise RuntimeError(
                f"No results from any source ({', '.join(sources_tried)}). "
                "Try a different query or use web_search for broader results."
            )

        return ToolResult(data={
            "query": query,
            "sources": sources_tried,
            "count": len(deduped),
            "results": deduped,
        })

    async def _search_pubmed(self, query: str, max_results: int,
                              year_from: int | None, year_to: int | None) -> list[dict]:
        """Search PubMed via NCBI E-utilities."""
        # Step 1: search for PMIDs
        search_params = {
            "db": "pubmed",
            "term": query,
            "retmax": str(max_results),
            "retmode": "json",
            "sort": "relevance",
        }
        if year_from:
            search_params["mindate"] = str(year_from)
            search_params["datetype"] = "pdat"
        if year_to:
            search_params["maxdate"] = str(year_to)

        data = await _fetch_json(PUBMED_SEARCH, search_params)
        if not data:
            return []

        id_list = (data.get("esearchresult") or {}).get("idlist") or []
        if not id_list:
            return []

        # Step 2: fetch summaries
        fetch_params = {
            "db": "pubmed",
            "id": ",".join(id_list[:max_results]),
            "retmode": "xml",
        }
        xml_text = await _fetch_text(PUBMED_FETCH, fetch_params)
        if not xml_text:
            return []

        results: list[dict] = []
        try:
            root = ET.fromstring(xml_text)
            for article in root.findall(".//PubmedArticle")[:max_results]:
                medline = article.find(".//MedlineCitation")
                if medline is None:
                    continue
                article_info = medline.find(".//Article")
                if article_info is None:
                    continue

                title = _safe_text(article_info, "ArticleTitle")
                if not title:
                    continue

                # Authors
                authors = []
                for au in article_info.findall(".//Author"):
                    last = _safe_text(au, "LastName")
                    fore = _safe_text(au, "ForeName")
                    if last or fore:
                        authors.append(f"{fore} {last}".strip())
                authors_str = ", ".join(authors[:5])
                if len(authors) > 5:
                    authors_str += " et al."

                # Journal
                journal = _safe_text(article_info.find("Journal"), "Title")
                # Year
                year_el = article_info.find(".//Journal/JournalIssue/PubDate/Year")
                year = year_el.text if year_el is not None else ""

                # DOI
                doi = ""
                for eid in article.findall(".//ArticleIdList/ArticleId"):
                    if eid.get("IdType") == "doi":
                        doi = eid.text or ""
                        break

                # Abstract
                abstract_parts = []
                for ab in article_info.findall(".//AbstractText"):
                    label = ab.get("Label", "")
                    text = ab.text or ""
                    parts_text = "".join(ab.itertext())
                    if label:
                        abstract_parts.append(f"{label}: {parts_text}")
                    else:
                        abstract_parts.append(parts_text)
                abstract = " ".join(abstract_parts)[:500]

                # PMID
                pmid = medline.findtext("PMID", "")

                results.append({
                    "title": title,
                    "authors": authors_str,
                    "journal": journal,
                    "year": year,
                    "doi": doi,
                    "pmid": pmid,
                    "abstract": abstract,
                    "source": "pubmed",
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
                })
        except Exception as exc:
            logger.warning("PubMed XML parse failed: %s", exc)

        return results

    async def _search_arxiv(self, query: str, max_results: int,
                             year_from: int | None, year_to: int | None) -> list[dict]:
        """Search arXiv via official API."""
        # arXiv API expects a specific query format
        # Use 'all' prefix for general search
        arxiv_query = f"all:{quote(query)}"
        params = {
            "search_query": arxiv_query,
            "max_results": str(max_results),
            "sortBy": "relevance",
            "sortOrder": "descending",
        }

        xml_text = await _fetch_text(ARXIV_SEARCH, params)
        if not xml_text:
            return []

        ns = {"atom": "http://www.w3.org/2005/Atom",
              "arxiv": "http://arxiv.org/schemas/atom"}
        results: list[dict] = []
        try:
            root = ET.fromstring(xml_text)
            for entry in root.findall("atom:entry", ns)[:max_results]:
                title = _safe_text(entry, "atom:title")
                if not title:
                    continue
                title = re.sub(r"\s+", " ", title).strip()

                authors = []
                for au in entry.findall("atom:author", ns):
                    name = _safe_text(au, "atom:name")
                    if name:
                        authors.append(name)
                authors_str = ", ".join(authors[:5])
                if len(authors) > 5:
                    authors_str += " et al."

                published = _safe_text(entry, "atom:published")
                year = published[:4] if published else ""

                summary = _safe_text(entry, "atom:summary")
                summary = re.sub(r"\s+", " ", summary).strip()[:500]

                link = ""
                for lnk in entry.findall("atom:link", ns):
                    if lnk.get("title") == "doi":
                        link = lnk.get("href", "")
                        break
                if not link:
                    for lnk in entry.findall("atom:link", ns):
                        if lnk.get("rel") == "alternate":
                            link = lnk.get("href", "")
                            break

                doi = ""
                for lnk in entry.findall("atom:link", ns):
                    if lnk.get("title") == "doi":
                        doi = lnk.get("href", "").replace("https://doi.org/", "")
                        break

                # arXiv ID
                arxiv_id = _safe_text(entry, "atom:id").split("/")[-1] if _safe_text(entry, "atom:id") else ""

                results.append({
                    "title": title,
                    "authors": authors_str,
                    "journal": "arXiv",
                    "year": year,
                    "doi": doi,
                    "arxiv_id": arxiv_id,
                    "abstract": summary,
                    "source": "arxiv",
                    "url": link or f"https://arxiv.org/abs/{arxiv_id}",
                })
        except Exception as exc:
            logger.warning("arXiv XML parse failed: %s", exc)

        return results

    async def _search_crossref(self, query: str, max_results: int,
                                year_from: int | None, year_to: int | None) -> list[dict]:
        """Search CrossRef REST API."""
        params = {
            "query": query,
            "rows": str(max_results),
            "sort": "relevance",
            "order": "desc",
        }
        if year_from:
            params["filter"] = f"from-pub-date:{year_from}"
        if year_to:
            existing = params.get("filter", "")
            params["filter"] = f"{existing},until-pub-date:{year_to}" if existing else f"until-pub-date:{year_to}"

        data = await _fetch_json(CROSSREF_SEARCH, params)
        if not data:
            return []

        items = (data.get("message") or {}).get("items") or []
        results: list[dict] = []
        for item in items[:max_results]:
            title_list = item.get("title") or []
            title = title_list[0] if title_list else ""
            if not title:
                continue

            authors = []
            for au in (item.get("author") or [])[:5]:
                given = au.get("given", "")
                family = au.get("family", "")
                if given or family:
                    authors.append(f"{given} {family}".strip())
            authors_str = ", ".join(authors) if authors else ""
            if len(item.get("author") or []) > 5:
                authors_str += " et al."

            year = ""
            if item.get("published-print"):
                parts = item["published-print"].get("date-parts", [[]])
                if parts[0]:
                    year = str(parts[0][0])
            elif item.get("published-online"):
                parts = item["published-online"].get("date-parts", [[]])
                if parts[0]:
                    year = str(parts[0][0])

            journal = item.get("container-title", [""])[0] if item.get("container-title") else ""
            doi = item.get("DOI", "")
            abstract = (item.get("abstract") or "")[:500]
            abstract = re.sub(r"<[^>]+>", "", abstract)

            results.append({
                "title": title,
                "authors": authors_str,
                "journal": journal,
                "year": year,
                "doi": doi,
                "abstract": abstract,
                "source": "crossref",
                "url": f"https://doi.org/{doi}" if doi else "",
            })

        return results


    async def _search_openalex(self, query: str, max_results: int,
                                 year_from: int | None, year_to: int | None) -> list[dict]:
        """Search OpenAlex — 完全免费的学术开放目录，覆盖 2.5 亿+论文，无 API Key 需求。
        推荐作为材料科学文献搜索的首选源。"""
        params = {
            "search": query,
            "per_page": str(min(max_results, 50)),
            "sort": "relevance:desc",
        }
        if year_from:
            params["filter"] = f"from_publication_date:{year_from}-01-01"
        if year_to:
            existing = params.get("filter", "")
            yr_filter = f"to_publication_date:{year_to}-12-31"
            params["filter"] = f"{existing},{yr_filter}" if existing else yr_filter

        data = await _fetch_json(OPENALEX_SEARCH, params)
        if not data:
            return []
        results: list[dict] = []
        for item in (data.get("results") or [])[:max_results]:
            title = item.get("title", "")
            if not title:
                continue
            authors = []
            for au in (item.get("authorships") or [])[:5]:
                name = (au.get("author") or {}).get("display_name", "")
                if name:
                    authors.append(name)
            authors_str = ", ".join(authors) if authors else ""
            if len(item.get("authorships") or []) > 5:
                authors_str += " et al."
            year = ""
            if item.get("publication_date"):
                year = item["publication_date"][:4]
            doi = item.get("doi", "").replace("https://doi.org/", "")
            primary_location = item.get("primary_location") or {}
            source_obj = primary_location.get("source") or {}
            journal = source_obj.get("display_name", "") or ""
            abstract = item.get("abstract_inverted_index") or {}
            # OpenAlex stores abstracts as inverted index, reconstruct
            if abstract:
                word_positions = {}
                for word, positions in abstract.items():
                    for pos in positions:
                        word_positions[pos] = word
                abstract_text = " ".join(word_positions[i] for i in sorted(word_positions))[:500]
            else:
                abstract_text = ""
            cited_by = item.get("cited_by_count", 0)
            results.append({
                "title": title,
                "authors": authors_str,
                "journal": journal,
                "year": year,
                "doi": doi,
                "abstract": abstract_text,
                "cited_by": cited_by,
                "source": "openalex",
                "url": item.get("id", "").replace("https://api.openalex.org/", "https://openalex.org/") if item.get("id") else "",
            })
        return results

    async def _search_wikipedia(self, query: str, max_results: int) -> list[dict]:
        """Search Wikipedia — 免费百科查询，无需 API Key。
        适合快速了解概念和背景知识。"""
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json",
            "srlimit": str(min(max_results, 10)),
        }
        data = await _fetch_json(WIKIPEDIA_SEARCH, params)
        if not data:
            return []
        results: list[dict] = []
        for item in (data.get("query") or {}).get("search") or []:
            title = item.get("title", "")
            snippet = item.get("snippet", "")
            snippet = snippet.replace('<span class="searchmatch">', '').replace('</span>', '')
            page_id = item.get("pageid", "")
            results.append({
                "title": title,
                "url": f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}" if title else "",
                "snippet": snippet[:500] if snippet else "",
                "source": "wikipedia",
            })
        return results

class FetchLiteratureMetadataTool(BaseTool):
    name = "fetch_literature_metadata"
    description = (
        "Fetch detailed metadata for a specific paper by DOI, PMID, or arXiv ID. "
        "Returns full abstract, authors, references, and citation info."
    )
    schema_ = {
        "type": "object",
        "properties": {
            "doi": {"type": "string", "description": "DOI identifier (e.g., 10.1038/s41586-023-00000-0)"},
            "pmid": {"type": "string", "description": "PubMed ID"},
            "arxiv_id": {"type": "string", "description": "arXiv ID (e.g., 2301.00000)"},
        },
    }

    def risk_assessment(self, params: dict) -> RiskInfo:
        return RiskInfo("safe", False, "Fetch paper metadata")

    async def execute(self, params: dict) -> ToolResult:
        doi = params.get("doi", "").strip()
        pmid = params.get("pmid", "").strip()
        arxiv_id = params.get("arxivId") or params.get("arxiv_id", "").strip()

        data: dict | None = None
        source = ""

        if doi:
            url = f"https://api.crossref.org/works/{quote(doi)}"
            # Try CrossRef first (no API key needed)
            raw = await _fetch_json(url)
            if raw and raw.get("status") == "ok":
                item = raw.get("message", {})
                title_list = item.get("title") or []
                authors = []
                for au in (item.get("author") or [])[:10]:
                    given = au.get("given", "")
                    family = au.get("family", "")
                    if given or family:
                        authors.append(f"{given} {family}".strip())
                year = ""
                if item.get("published-print"):
                    parts = item["published-print"].get("date-parts", [[]])
                    if parts[0]:
                        year = str(parts[0][0])
                elif item.get("published-online"):
                    parts = item["published-online"].get("date-parts", [[]])
                    if parts[0]:
                        year = str(parts[0][0])

                abstract = (item.get("abstract") or "")[:1000]
                abstract = re.sub(r"<[^>]+>", "", abstract)
                journal = item.get("container-title", [""])[0] if item.get("container-title") else ""
                references = []
                for ref in (item.get("reference") or [])[:30]:
                    references.append({
                        "doi": ref.get("DOI", ""),
                        "title": ref.get("article-title", ""),
                        "year": ref.get("year", ""),
                        "author": ref.get("author", ""),
                    })

                data = {
                    "title": title_list[0] if title_list else "",
                    "authors": authors,
                    "journal": journal,
                    "year": year,
                    "doi": doi,
                    "abstract": abstract,
                    "references": references,
                    "referenceCount": item.get("reference-count", 0),
                    "citationCount": item.get("is-referenced-by-count", 0),
                    "source": "crossref",
                }
                source = "crossref"

        if not data and pmid:
            xml_text = await _fetch_text(PUBMED_FETCH, {"db": "pubmed", "id": pmid, "retmode": "xml"})
            if xml_text:
                try:
                    root = ET.fromstring(xml_text)
                    article = root.find(".//PubmedArticle")
                    if article is not None:
                        medline = article.find(".//MedlineCitation")
                        article_info = medline.find(".//Article") if medline is not None else None
                        if article_info is not None:
                            title = _safe_text(article_info, "ArticleTitle")
                            authors = []
                            for au in article_info.findall(".//Author"):
                                last = _safe_text(au, "LastName")
                                fore = _safe_text(au, "ForeName")
                                if last or fore:
                                    authors.append(f"{fore} {last}".strip())
                            journal = _safe_text(article_info.find("Journal"), "Title")
                            year_el = article_info.find(".//Journal/JournalIssue/PubDate/Year")
                            year = year_el.text if year_el is not None else ""
                            doi = ""
                            for eid in article.findall(".//ArticleIdList/ArticleId"):
                                if eid.get("IdType") == "doi":
                                    doi = eid.text or ""
                                    break
                            abstract_parts = []
                            for ab in article_info.findall(".//AbstractText"):
                                parts_text = "".join(ab.itertext())
                                abstract_parts.append(parts_text)
                            abstract = " ".join(abstract_parts)[:1000]
                            data = {
                                "title": title,
                                "authors": authors,
                                "journal": journal,
                                "year": year,
                                "doi": doi,
                                "pmid": pmid,
                                "abstract": abstract,
                                "source": "pubmed",
                            }
                            source = "pubmed"
                except Exception as exc:
                    logger.warning("PubMed fetch failed: %s", exc)

        if not data:
            raise RuntimeError(
                "Could not fetch metadata. Provide a DOI, PubMed ID, or arXiv ID."
            )

        return ToolResult(data=data)
