from __future__ import annotations

import asyncio
import os
import re
from dataclasses import dataclass
from html import unescape
from typing import AsyncGenerator

import httpx

from collectors.base import BaseCollector, StoreItem, load_config

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_ADDR_RE = re.compile(
    r"(서울|부산|대구|인천|광주|대전|울산|세종|경기|강원|충북|충남|전북|전남|경북|경남|제주)"
    r"[가-힣\s]{2,30}"
    r"[\d]+"
    r"[-\d]*"
)
_STORE_NAME_RE = re.compile(
    r"(?:매장|가게|카페|베이커리|디저트|맛집)[^가-힣]*['\"]?([가-힣A-Za-z0-9\s]{2,20})['\"]?"
)
_TITLE_NAME_RE = re.compile(r"['\"\[【]([가-힣A-Za-z0-9\s]{2,25})['\"\]】]")


@dataclass(slots=True)
class BlogPost:
    title: str
    link: str
    description: str
    postdate: str
    bloggername: str
    search_keyword: str


@dataclass(slots=True)
class BlogExtraction:
    store_name: str | None
    address: str | None
    source_url: str
    raw_title: str


class BlogCollector(BaseCollector):
    SOURCE_PLATFORM: str = "naver_blog"
    API_URL: str = "https://openapi.naver.com/v1/search/blog.json"
    MAX_DISPLAY: int = 100
    MAX_START: int = 1000
    BLOG_FETCH_DELAY: float = 1.0

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        *,
        rate_limit: float = 1.0,
        max_pages_per_query: int = 5,
        max_queries: int | None = None,
        max_posts: int | None = None,
    ) -> None:
        super().__init__(max_concurrent_requests=3)
        self._client_id = client_id
        self._client_secret = client_secret
        self._rate_limit = rate_limit
        self._max_pages = max_pages_per_query
        self._max_queries = max_queries
        self._max_posts = max_posts
        self._config = load_config()
        self._http: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._http is None or self._http.is_closed:
            self._http = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0, connect=10.0),
                headers={
                    "X-Naver-Client-Id": self._client_id,
                    "X-Naver-Client-Secret": self._client_secret,
                    "User-Agent": "ButterTtokFinder/2.0 (+https://butterttok.kr)",
                },
                follow_redirects=True,
            )
        return self._http

    async def close(self) -> None:
        if self._http and not self._http.is_closed:
            await self._http.aclose()

    async def _search_blogs(self, query: str) -> list[BlogPost]:
        client = await self._get_client()
        results: list[BlogPost] = []

        for page in range(self._max_pages):
            start = page * self.MAX_DISPLAY + 1
            if start > self.MAX_START:
                break

            params = {
                "query": query,
                "display": self.MAX_DISPLAY,
                "start": start,
                "sort": "date",
            }

            try:
                response = await self._rate_limited_request(
                    client,
                    "GET",
                    self.API_URL,
                    params=params,
                )
                payload = response.json()
            except Exception:
                break

            items = payload.get("items", [])
            if not items:
                break

            for item in items:
                results.append(
                    BlogPost(
                        title=self._strip_html(item.get("title", "")),
                        link=item.get("link", ""),
                        description=self._strip_html(item.get("description", "")),
                        postdate=item.get("postdate", ""),
                        bloggername=item.get("bloggername", ""),
                        search_keyword=query,
                    )
                )

            if len(items) < self.MAX_DISPLAY:
                break

            await asyncio.sleep(self._rate_limit)

        return results

    async def _fetch_blog_body(self, url: str) -> str | None:
        client = await self._get_client()
        try:
            resp = await client.get(url, timeout=15.0)
            if resp.status_code != 200:
                return None
            return resp.text
        except (httpx.ConnectError, httpx.ReadTimeout, httpx.TooManyRedirects):
            return None

    def _extract_from_blog(self, post: BlogPost, body: str | None) -> BlogExtraction:
        combined = f"{post.title} {post.description}"
        if body:
            combined = f"{combined} {body[:5000]}"

        address = self._extract_address(combined)
        store_name = self._extract_store_name(post.title, combined)

        return BlogExtraction(
            store_name=store_name,
            address=address,
            source_url=post.link,
            raw_title=post.title,
        )

    def _extract_address(self, text: str) -> str | None:
        match = _ADDR_RE.search(text)
        return match.group(0).strip() if match else None

    def _extract_store_name(self, title: str, body: str) -> str | None:
        for pattern in (_TITLE_NAME_RE, _STORE_NAME_RE):
            m = pattern.search(title)
            if m:
                name = m.group(1).strip()
                if 2 <= len(name) <= 25:
                    return name
        for pattern in (_TITLE_NAME_RE, _STORE_NAME_RE):
            m = pattern.search(body[:500])
            if m:
                name = m.group(1).strip()
                if 2 <= len(name) <= 25:
                    return name
        cleaned = re.sub(r"[|/·\-,]", " ", title)
        tokens = [t for t in cleaned.split() if len(t) >= 2]
        if tokens:
            candidate = tokens[0]
            if 2 <= len(candidate) <= 20 and re.match(r"^[가-힣A-Za-z0-9\s]+$", candidate):
                return candidate
        return None

    @staticmethod
    def _strip_html(text: str) -> str:
        return unescape(_HTML_TAG_RE.sub("", text)).strip()

    async def collect(self) -> AsyncGenerator[StoreItem, None]:
        queries: list[str] = self._config.get("search_queries", {}).get("blog", [])
        if not queries:
            return
        if self._max_queries is not None:
            queries = queries[: self._max_queries]

        all_posts: dict[str, BlogPost] = {}
        for query in queries:
            posts = await self._search_blogs(query)
            for post in posts:
                if post.link not in all_posts:
                    all_posts[post.link] = post
                if self._max_posts is not None and len(all_posts) >= self._max_posts:
                    break
            if self._max_posts is not None and len(all_posts) >= self._max_posts:
                break
            await asyncio.sleep(self._rate_limit)

        for index, post in enumerate(all_posts.values()):
            if self._max_posts is not None and index >= self._max_posts:
                break
            body = await self._fetch_blog_body(post.link)
            await asyncio.sleep(self.BLOG_FETCH_DELAY)

            extraction = self._extract_from_blog(post, body)
            if not extraction.address:
                continue

            yield StoreItem(
                store_name=extraction.store_name or extraction.raw_title[:30],
                address=extraction.address,
                road_address=None,
                latitude=None,
                longitude=None,
                phone=None,
                category="디저트",
                description=post.description or None,
                source_platform=self.SOURCE_PLATFORM,
                source_url=extraction.source_url,
                kakao_place_id=None,
                naver_place_id=None,
                region=None,
                data_source="blog_collector",
                search_keyword=post.search_keyword,
            )
