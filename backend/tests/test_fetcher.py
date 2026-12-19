"""Tests for async PageFetcher using httpx.MockTransport."""

import httpx
import pytest

from app.services.fetcher import PageFetcher


@pytest.mark.anyio
async def test_fetch_200_ok_extracts_html_and_caches() -> None:
    """200 OK HTML page extracts title, H1, visible text, and caches per URL."""
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        html = """
        <html>
          <head><title>StrideLab</title><style>.x{}</style></head>
          <body>
            <nav>Nav</nav>
            <h1>Trail Runner</h1>
            <p>Price $129.00</p>
            <script>console.log(1)</script>
            <footer>Footer</footer>
          </body>
        </html>
        """
        return httpx.Response(200, text=html, headers={"content-type": "text/html"})

    fetcher = PageFetcher(transport=httpx.MockTransport(handler))
    snap1 = await fetcher.fetch("https://stridelab.example/trail")
    snap2 = await fetcher.fetch("https://stridelab.example/trail")

    assert calls == 1
    assert snap1.status_code == 200
    assert snap1.title == "StrideLab"
    assert snap1.h1 == "Trail Runner"
    assert "Price $129.00" in (snap1.text_full or "")
    assert "Nav" not in (snap1.text_full or "")
    assert "Footer" not in (snap1.text_full or "")
    assert snap1 == snap2


@pytest.mark.anyio
async def test_fetch_404_and_500() -> None:
    """404 and 500 responses record status codes without raising."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/missing":
            return httpx.Response(404, text="<h1>Not Found</h1>", headers={"content-type": "text/html"})
        return httpx.Response(500, text="<h1>Server Error</h1>", headers={"content-type": "text/html"})

    fetcher = PageFetcher(transport=httpx.MockTransport(handler))
    s404 = await fetcher.fetch("https://stridelab.example/missing")
    s500 = await fetcher.fetch("https://stridelab.example/error")

    assert s404.status_code == 404
    assert s404.error is None
    assert s500.status_code == 500
    assert s500.error is None


@pytest.mark.anyio
async def test_fetch_redirect_chain_of_3() -> None:
    """Follows 3 redirects and records the full redirect chain."""

    def handler(request: httpx.Request) -> httpx.Response:
        routes = {
            "/r1": httpx.Response(302, headers={"location": "/r2"}),
            "/r2": httpx.Response(302, headers={"location": "/r3"}),
            "/r3": httpx.Response(301, headers={"location": "/final"}),
            "/final": httpx.Response(200, text="<h1>Final</h1>", headers={"content-type": "text/html"}),
        }
        return routes[request.url.path]

    fetcher = PageFetcher(transport=httpx.MockTransport(handler))
    snap = await fetcher.fetch("https://stridelab.example/r1")

    assert snap.status_code == 200
    assert snap.final_url == "https://stridelab.example/final"
    assert len(snap.redirect_chain) == 3
    assert [hop.status for hop in snap.redirect_chain] == [302, 302, 301]


@pytest.mark.anyio
async def test_fetch_redirect_loop_records_error() -> None:
    """Redirect loop is detected and recorded in error."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/a":
            return httpx.Response(302, headers={"location": "/b"})
        return httpx.Response(302, headers={"location": "/a"})

    fetcher = PageFetcher(transport=httpx.MockTransport(handler))
    snap = await fetcher.fetch("https://stridelab.example/a")

    assert snap.error is not None
    assert "loop" in snap.error.lower()


@pytest.mark.anyio
async def test_fetch_timeout_records_error() -> None:
    """Timeout exception is caught and stored in error."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    fetcher = PageFetcher(transport=httpx.MockTransport(handler))
    snap = await fetcher.fetch("https://stridelab.example/slow")

    assert snap.error is not None
    assert "timed out" in snap.error.lower()


@pytest.mark.anyio
async def test_fetch_noindex_meta_and_header() -> None:
    """Detects noindex from meta robots tag and X-Robots-Tag header."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/meta":
            return httpx.Response(
                200,
                text='<html><head><meta name="robots" content="noindex"></head><body><h1>Hi</h1></body></html>',
                headers={"content-type": "text/html"},
            )
        return httpx.Response(
            200,
            text="<html><body><h1>Header</h1></body></html>",
            headers={"content-type": "text/html", "x-robots-tag": "noindex, nofollow"},
        )

    fetcher = PageFetcher(transport=httpx.MockTransport(handler))
    s_meta = await fetcher.fetch("https://stridelab.example/meta")
    s_hdr = await fetcher.fetch("https://stridelab.example/hdr")

    assert s_meta.noindex is True
    assert s_hdr.noindex is True


@pytest.mark.anyio
async def test_fetch_non_html_and_invalid_scheme() -> None:
    """Non-HTML content skips HTML parsing; non-http(s) schemes are refused."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=b'{"ok": true}',
            headers={"content-type": "application/json"},
        )

    fetcher = PageFetcher(transport=httpx.MockTransport(handler))
    s_json = await fetcher.fetch("https://stridelab.example/data.json")
    s_ftp = await fetcher.fetch("ftp://stridelab.example/file")

    assert s_json.status_code == 200
    assert s_json.title is None
    assert s_json.text_full is None
    assert s_ftp.error is not None
    assert "scheme" in s_ftp.error.lower()


@pytest.mark.anyio
async def test_fetch_refuses_private_hosts_when_disabled() -> None:
    """Private IP and localhost targets are refused when allow_private_hosts=False."""
    fetcher = PageFetcher(allow_private_hosts=False)
    s_local = await fetcher.fetch("http://localhost:9000/")
    s_ip = await fetcher.fetch("http://127.0.0.1:9000/")
    s_priv = await fetcher.fetch("http://10.0.0.1/admin")

    assert s_local.error is not None and "private" in s_local.error.lower()
    assert s_ip.error is not None and "private" in s_ip.error.lower()
    assert s_priv.error is not None and "private" in s_priv.error.lower()
