import socket
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx

from module_article import article_to_vo
from module_source.src.service.feed_service import (
    FeedError,
    _require_public_host,
    fetch_feed,
    normalize_url,
    parse_feed,
)

DEMO = Path(__file__).parents[2].joinpath("module_digest/demo.xml").read_bytes()
CONFIG = {
    "SIGHT_PROVIDER": "deepseek",
    "SIGHT_MODEL": "deepseek-flash",
    "DEEPSEEK_API_KEY": "test-not-a-real-key",
    "DASHSCOPE_API_KEY": "",
}
ATOM = b"""<?xml version="1.0"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>Atom</title>
<entry><title>Article</title><id>urn:1</id><link href="https://example.com/one#top"/>
<updated>2026-11-12T00:00:00Z</updated>
<summary type="html">&lt;p&gt;Hello &amp;amp; world&lt;/p&gt;</summary></entry>
<entry><title>Duplicate</title><link href="https://example.com/one"/></entry>
<entry><title>Unsafe</title><link href="javascript:alert(1)"/></entry></feed>"""


class ParserTests(unittest.TestCase):
    def test_rss_and_limit(self):
        name, articles = parse_feed(DEMO, "https://example.com/", 2)
        self.assertIn("示例", name)
        self.assertEqual(len(articles), 2)
        self.assertEqual(article_to_vo(articles[0])["summary_kind"], "feed")

    def test_atom_sanitizing_dates_and_deduplication(self):
        name, articles = parse_feed(ATOM, "https://example.com/feed", 20)
        self.assertEqual(name, "Atom")
        self.assertEqual(len(articles), 1)
        self.assertEqual(articles[0].feed_summary, "Hello & world")
        self.assertEqual(articles[0].url, "https://example.com/one")
        self.assertEqual(articles[0].published_at.isoformat(), "2026-11-12T00:00:00+00:00")

    def test_invalid_feed_and_entities(self):
        for content in [b"<html>not a feed</html>", b"<!DOCTYPE rss><rss/>", b"<rss>"]:
            with self.subTest(content=content), self.assertRaises(FeedError):
                parse_feed(content, "https://example.com/", 10)

    def test_url_validation(self):
        for url in [
            "file:///etc/passwd",
            "javascript:alert(1)",
            "https://x:invalid/",
            "https://user:pass@example.com/",
            "https://x:5000/",
            "https://x/\n",
        ]:
            with self.subTest(url=url), self.assertRaises(FeedError):
                normalize_url(url)


class FetchTests(unittest.IsolatedAsyncioTestCase):
    async def test_private_and_proxy_dns(self):
        for url, ip, allowed in [
            ("http://localhost/", "127.0.0.1", False),
            ("http://example.com/", "10.0.0.1", False),
            ("http://example.com/", "198.18.0.20", True),
            ("http://198.18.0.20/", "198.18.0.20", False),
            ("https://example.com/", "93.184.215.14", True),
        ]:
            addresses = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443))]
            with (
                self.subTest(url=url, ip=ip),
                patch(
                    "module_source.src.service.feed_service.socket.getaddrinfo",
                    return_value=addresses,
                ),
            ):
                if allowed:
                    await _require_public_host(url)
                else:
                    with self.assertRaises(FeedError):
                        await _require_public_host(url)

    async def test_fetch_redirect_and_public_host_check(self):
        def handler(request):
            if request.url.path == "/":
                return httpx.Response(302, headers={"location": "/feed"})
            return httpx.Response(200, content=DEMO)

        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        with (
            patch("module_source.src.service.feed_service.httpx.AsyncClient", return_value=client),
            patch(
                "module_source.src.service.feed_service._require_public_host",
                new_callable=AsyncMock,
            ) as check,
        ):
            _, articles = await fetch_feed("https://example.com/", 2)
        self.assertEqual(len(articles), 2)
        self.assertEqual(check.await_count, 2)

    async def test_fetch_size_limit(self):
        client = httpx.AsyncClient(
            transport=httpx.MockTransport(lambda request: httpx.Response(200, content=b"x" * 1025))
        )
        with (
            patch("module_source.src.service.feed_service.httpx.AsyncClient", return_value=client),
            patch(
                "module_source.src.service.feed_service._require_public_host",
                new_callable=AsyncMock,
            ),
            patch("module_source.src.service.feed_service.MAX_FEED_BYTES", 1024),
        ):
            with self.assertRaisesRegex(FeedError, "2 MB"):
                await fetch_feed("https://example.com/", 1)
