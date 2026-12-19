"""Tests for URL guardrail rules (URL-001 through URL-008)."""

from app.core.settings import Settings
from app.rules import AuditContext, get_all_rules
from app.rules.url_rules import (
    URL001DeadPageRule,
    URL002RedirectChainRule,
    URL003AllowedDomainRule,
    URL004ExcludedUrlPatternRule,
    URL005HttpsRule,
    URL006NoindexRule,
    URL007Soft404Rule,
    URL008SlowPageRule,
)
from app.schemas import GuardrailConfigIn
from app.services.fetcher import PageSnapshot, RedirectHop


def _base_config() -> GuardrailConfigIn:
    return GuardrailConfigIn(
        advertiser_name="StrideLab",
        domain="stridelab.example",
        category="general",
        allowed_domains=["stridelab.example", "localhost:9000"],
        excluded_url_patterns=["/careers", "/admin"],
    )


def test_registry_discovers_all_url_rules() -> None:
    """get_all_rules returns all 8 URL rules."""
    rule_ids = {r.id for r in get_all_rules()}
    assert {f"URL-00{i}" for i in range(1, 9)}.issubset(rule_ids)


def test_url_001_dead_page() -> None:
    rule = URL001DeadPageRule()
    ok = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/", status_code=200),
    )
    bad = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/old", status_code=404),
    )
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_url_002_redirect_chain() -> None:
    rule = URL002RedirectChainRule()
    ok = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(
            url="https://stridelab.example/a",
            final_url="https://stridelab.example/b",
            status_code=200,
            redirect_chain=[RedirectHop(url="https://stridelab.example/a", status=302)],
        ),
    )
    bad = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(
            url="https://stridelab.example/a",
            final_url="https://stridelab.example/d",
            status_code=200,
            redirect_chain=[
                RedirectHop(url="https://stridelab.example/a", status=302),
                RedirectHop(url="https://stridelab.example/b", status=302),
                RedirectHop(url="https://stridelab.example/c", status=302),
            ],
        ),
    )
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_url_003_allowed_domain() -> None:
    rule = URL003AllowedDomainRule()
    ok = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/shoes", final_url="https://stridelab.example/shoes"),
    )
    bad = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://other.example/shoes", final_url="https://other.example/shoes"),
    )
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_url_004_excluded_url_pattern() -> None:
    rule = URL004ExcludedUrlPatternRule()
    ok = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/shoes", final_url="https://stridelab.example/shoes"),
    )
    bad = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/careers", final_url="https://stridelab.example/careers"),
    )
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_url_005_https_and_localhost_skip() -> None:
    rule = URL005HttpsRule()
    ok_https = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/", final_url="https://stridelab.example/"),
    )
    ok_localhost = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="http://localhost:9000/", final_url="http://localhost:9000/"),
    )
    bad_http = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="http://stridelab.example/", final_url="http://stridelab.example/"),
        settings=Settings(ALLOW_HTTP_LOCALHOST=True),
    )
    assert rule.evaluate(ok_https) == []
    assert rule.evaluate(ok_localhost) == []
    assert len(rule.evaluate(bad_http)) == 1


def test_url_006_noindex() -> None:
    rule = URL006NoindexRule()
    ok = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/", noindex=False),
    )
    bad = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/preview", noindex=True),
    )
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_url_007_soft_404() -> None:
    rule = URL007Soft404Rule()
    ok = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/", status_code=200, text_full="Shop running shoes."),
    )
    bad = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(
            url="https://stridelab.example/soft-404",
            status_code=200,
            text_full="Page not found and the item is no longer available.",
        ),
    )
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_url_008_slow_page() -> None:
    rule = URL008SlowPageRule()
    ok = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/", load_ms=250),
    )
    bad = AuditContext(
        config=_base_config(),
        page_snapshot=PageSnapshot(url="https://stridelab.example/slow", load_ms=4100),
    )
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1
