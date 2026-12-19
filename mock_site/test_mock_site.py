"""Tests for tricky routes on the StrideLab mock site."""

import time

from fastapi.testclient import TestClient

from mock_site.app import app

client = TestClient(app)


def test_old_collection_returns_404() -> None:
    """/old-collection returns HTTP 404."""
    response = client.get("/old-collection")
    assert response.status_code == 404


def test_promo_redirect_chain() -> None:
    """/promo redirects 302 -> /promo-2 -> /sale."""
    response = client.get("/promo", follow_redirects=True)
    assert response.status_code == 200
    assert [r.status_code for r in response.history] == [302, 302]
    assert response.url.path == "/sale"


def test_soft_404_returns_200_with_not_found_body() -> None:
    """/soft-404 returns HTTP 200 with not-found messaging in the body."""
    response = client.get("/soft-404")
    assert response.status_code == 200
    assert "Page not found" in response.text
    assert "no longer available" in response.text


def test_noindex_page_contains_meta_robots_noindex() -> None:
    """/noindex-page includes a meta robots noindex tag."""
    response = client.get("/noindex-page")
    assert response.status_code == 200
    assert 'name="robots"' in response.text
    assert "noindex" in response.text


def test_slow_page_waits_four_seconds() -> None:
    """/slow waits ~4 seconds before responding."""
    start = time.monotonic()
    response = client.get("/slow")
    elapsed = time.monotonic() - start
    assert response.status_code == 200
    assert elapsed >= 3.8
