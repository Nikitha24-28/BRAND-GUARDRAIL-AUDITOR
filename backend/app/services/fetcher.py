"""Async landing page fetcher with manual redirect tracking and HTML extraction."""

import asyncio
import ipaddress
import time
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from pydantic import BaseModel, Field

from app.core.settings import settings


class RedirectHop(BaseModel):
    """Single redirect hop recorded during page fetching."""

    url: str
    status: int


class PageSnapshot(BaseModel):
    """Result of fetching and parsing a landing page URL."""

    url: str
    final_url: str | None = None
    status_code: int | None = None
    redirect_chain: list[RedirectHop] = Field(default_factory=list)
    title: str | None = None
    h1: str | None = None
    text_excerpt: str | None = None
    text_full: str | None = None
    noindex: bool = False
    load_ms: int | None = None
    error: str | None = None


class PageFetcher:
    """Async HTTP page fetcher with caching, concurrency limits, and HTML parsing."""

    USER_AGENT = "GuardrailAuditorBot/0.1"
    TIMEOUT_SECONDS = 8.0
    MAX_REDIRECTS = 5
    MAX_CONCURRENCY = 5
    EXCERPT_LENGTH = 500

    def __init__(
        self,
        transport: httpx.AsyncBaseTransport | None = None,
        allow_private_hosts: bool | None = None,
    ) -> None:
        self._transport = transport
        self._allow_private_hosts = (
            settings.ALLOW_PRIVATE_HOSTS if allow_private_hosts is None else allow_private_hosts
        )
        self._semaphore = asyncio.Semaphore(self.MAX_CONCURRENCY)
        self._cache: dict[str, PageSnapshot] = {}
        self._in_flight: dict[str, asyncio.Task[PageSnapshot]] = {}

    @staticmethod
    def _is_private_host(hostname: str | None) -> bool:
        if not hostname:
            return True
        low = hostname.lower()
        if low in {"localhost", "localhost.localdomain"}:
            return True
        try:
            ip = ipaddress.ip_address(low)
            return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
        except ValueError:
            return False

    async def fetch(self, url: str) -> PageSnapshot:
        """Fetch a single URL, returning a cached PageSnapshot if already fetched."""
        if url in self._cache:
            return self._cache[url]

        if url in self._in_flight:
            return await self._in_flight[url]

        task = asyncio.create_task(self._fetch_with_semaphore(url))
        self._in_flight[url] = task
        try:
            snapshot = await task
            self._cache[url] = snapshot
            return snapshot
        finally:
            self._in_flight.pop(url, None)

    async def fetch_many(self, urls: list[str]) -> dict[str, PageSnapshot]:
        """Fetch multiple unique URLs concurrently and return a URL-to-snapshot map."""
        unique_urls = list(dict.fromkeys(urls))
        results = await asyncio.gather(*(self.fetch(u) for u in unique_urls))
        return dict(zip(unique_urls, results, strict=True))

    async def _fetch_with_semaphore(self, url: str) -> PageSnapshot:
        async with self._semaphore:
            return await self._fetch_uncached(url)

    async def _fetch_uncached(self, url: str) -> PageSnapshot:
        parsed = urlparse(url)
        if parsed.scheme.lower() not in {"http", "https"}:
            return PageSnapshot(
                url=url,
                error=f"Unsupported URL scheme: {parsed.scheme or 'none'}",
            )
        if not self._allow_private_hosts and self._is_private_host(parsed.hostname):
            return PageSnapshot(
                url=url,
                error=f"Refused private or loopback host: {parsed.hostname}",
            )

        start = time.monotonic()
        redirect_chain: list[RedirectHop] = []
        visited: set[str] = {url}
        current_url = url

        try:
            async with httpx.AsyncClient(
                timeout=self.TIMEOUT_SECONDS,
                follow_redirects=False,
                headers={"User-Agent": self.USER_AGENT},
                transport=self._transport,
            ) as client:
                response: httpx.Response | None = None
                for _ in range(self.MAX_REDIRECTS + 1):
                    response = await client.get(current_url)
                    if response.status_code in {301, 302, 303, 307, 308}:
                        location = response.headers.get("location")
                        if not location:
                            break
                        redirect_chain.append(
                            RedirectHop(url=current_url, status=response.status_code)
                        )
                        next_url = urljoin(current_url, location)
                        if next_url in visited:
                            return PageSnapshot(
                                url=url,
                                final_url=next_url,
                                status_code=response.status_code,
                                redirect_chain=redirect_chain,
                                load_ms=int((time.monotonic() - start) * 1000),
                                error=f"Redirect loop detected at {next_url}",
                            )
                        if len(redirect_chain) > self.MAX_REDIRECTS:
                            return PageSnapshot(
                                url=url,
                                final_url=next_url,
                                status_code=response.status_code,
                                redirect_chain=redirect_chain,
                                load_ms=int((time.monotonic() - start) * 1000),
                                error=f"Exceeded maximum redirects ({self.MAX_REDIRECTS})",
                            )
                        visited.add(next_url)
                        current_url = next_url
                        continue
                    break

                assert response is not None
                load_ms = int((time.monotonic() - start) * 1000)
                return self._build_snapshot(
                    original_url=url,
                    final_url=current_url,
                    response=response,
                    redirect_chain=redirect_chain,
                    load_ms=load_ms,
                )
        except httpx.TimeoutException:
            return PageSnapshot(
                url=url,
                final_url=current_url,
                redirect_chain=redirect_chain,
                load_ms=int((time.monotonic() - start) * 1000),
                error=f"Request timed out after {self.TIMEOUT_SECONDS}s",
            )
        except httpx.HTTPError as exc:
            return PageSnapshot(
                url=url,
                final_url=current_url,
                redirect_chain=redirect_chain,
                load_ms=int((time.monotonic() - start) * 1000),
                error=f"HTTP error: {exc}",
            )

    def _build_snapshot(
        self,
        original_url: str,
        final_url: str,
        response: httpx.Response,
        redirect_chain: list[RedirectHop],
        load_ms: int,
    ) -> PageSnapshot:
        x_robots = response.headers.get("x-robots-tag", "").lower()
        noindex = "noindex" in x_robots

        content_type = response.headers.get("content-type", "").lower()
        if "html" not in content_type:
            return PageSnapshot(
                url=original_url,
                final_url=final_url,
                status_code=response.status_code,
                redirect_chain=redirect_chain,
                noindex=noindex,
                load_ms=load_ms,
            )

        soup = BeautifulSoup(response.text, "html.parser")
        robots_meta = soup.find("meta", attrs={"name": lambda v: v and v.lower() == "robots"})
        if robots_meta and "noindex" in str(robots_meta.get("content", "")).lower():
            noindex = True

        title = soup.title.get_text(strip=True) if soup.title else None
        h1_tag = soup.find("h1")
        h1 = h1_tag.get_text(strip=True) if h1_tag else None

        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()

        text_full = " ".join(soup.get_text(separator=" ").split())
        text_excerpt = text_full[: self.EXCERPT_LENGTH] if text_full else None

        return PageSnapshot(
            url=original_url,
            final_url=final_url,
            status_code=response.status_code,
            redirect_chain=redirect_chain,
            title=title,
            h1=h1,
            text_excerpt=text_excerpt,
            text_full=text_full,
            noindex=noindex,
            load_ms=load_ms,
        )
