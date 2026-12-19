"""Tests for landing-page grounding rules (GRD-001 through GRD-005)."""

from app.rules import AuditContext, get_all_rules
from app.rules.grounding_rules import (
    GRD001UngroundedNumbersRule,
    GRD002UngroundedOffersRule,
    GRD003MissingDisclaimerRule,
    GRD004AdPageMismatchRule,
    GRD005SearchTermPageMismatchRule,
)
from app.schemas import AdIn, GuardrailConfigIn, SearchTermIn
from app.services.fetcher import PageSnapshot


def _config(category: str = "general") -> GuardrailConfigIn:
    return GuardrailConfigIn(
        advertiser_name="StrideLab",
        domain="stridelab.example",
        category=category,  # type: ignore[arg-type]
        required_disclaimers={"finance": "Terms and conditions apply"},
    )


def _ad(headlines: list[str] | None = None, descriptions: list[str] | None = None) -> AdIn:
    return AdIn(
        campaign="Core",
        ad_group="Main",
        headlines=headlines or ["StrideLab Running Shoes"],
        descriptions=descriptions or ["Lightweight shoes for daily training."],
        final_url="https://stridelab.example/",
        source="original",
    )


def test_registry_includes_grounding_rules() -> None:
    ids = {r.id for r in get_all_rules()}
    assert {f"GRD-00{i}" for i in range(1, 6)}.issubset(ids)


def test_grd_001_formatting_variants_and_no_numbers() -> None:
    rule = GRD001UngroundedNumbersRule()
    snap = PageSnapshot(
        url="https://stridelab.example/sale",
        status_code=200,
        text_full="Save 20 percent on shoes priced at 59.99.",
    )
    ok_variant = AuditContext(
        config=_config(),
        ad=_ad(headlines=["20% Off Shoes"], descriptions=["Now only $59.99 today."]),
        page_snapshot=snap,
    )
    ok_no_numbers = AuditContext(config=_config(), ad=_ad(), page_snapshot=snap)
    bad_multiple = AuditContext(
        config=_config(),
        ad=_ad(headlines=["50% Off Shoes"], descriptions=["Now only $39.99 today."]),
        page_snapshot=snap,
    )
    empty_page = AuditContext(
        config=_config(),
        ad=_ad(headlines=["50% Off Shoes"]),
        page_snapshot=PageSnapshot(url="https://stridelab.example/empty", status_code=200, text_full=""),
    )

    assert rule.evaluate(ok_variant) == []
    assert rule.evaluate(ok_no_numbers) == []
    assert len(rule.evaluate(bad_multiple)) == 2
    assert rule.evaluate(empty_page) == []


def test_grd_002_ungrounded_offers() -> None:
    rule = GRD002UngroundedOffersRule()
    snap = PageSnapshot(url="https://stridelab.example/", status_code=200, text_full="Road Racer $89.99.")
    ok = AuditContext(config=_config(), ad=_ad(), page_snapshot=snap)
    bad = AuditContext(config=_config(), ad=_ad(headlines=["Free Shipping Today"]), page_snapshot=snap)
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_grd_003_missing_disclaimer() -> None:
    rule = GRD003MissingDisclaimerRule()
    ok = AuditContext(
        config=_config("finance"),
        page_snapshot=PageSnapshot(
            url="https://stridelab.example/finance-ok",
            status_code=200,
            text_full="0% financing. Terms and conditions apply.",
        ),
    )
    bad = AuditContext(
        config=_config("finance"),
        page_snapshot=PageSnapshot(
            url="https://stridelab.example/finance",
            status_code=200,
            text_full="0% financing available.",
        ),
    )
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_grd_004_ad_page_mismatch() -> None:
    rule = GRD004AdPageMismatchRule()
    ok = AuditContext(
        config=_config(),
        ad=_ad(headlines=["StrideLab Running Shoes"]),
        page_snapshot=PageSnapshot(
            url="https://stridelab.example/",
            status_code=200,
            text_full="StrideLab running shoes for daily training.",
        ),
    )
    bad = AuditContext(
        config=_config(),
        ad=_ad(headlines=["StrideLab Running Shoes"]),
        page_snapshot=PageSnapshot(
            url="https://stridelab.example/pizza",
            status_code=200,
            text_full="Fresh pepperoni mozzarella oven baked.",
        ),
    )
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_grd_005_search_term_page_mismatch_post_only() -> None:
    rule = GRD005SearchTermPageMismatchRule()
    snap = PageSnapshot(
        url="https://stridelab.example/",
        status_code=200,
        text_full="StrideLab running shoes for daily training.",
    )
    term = SearchTermIn(term="free pizza near me", impressions=100, clicks=2)
    pre_ctx = AuditContext(config=_config(), search_term=term, page_snapshot=snap, mode="pre")
    post_ctx = AuditContext(config=_config(), search_term=term, page_snapshot=snap, mode="post")
    assert rule.evaluate(pre_ctx) == []
    assert len(rule.evaluate(post_ctx)) == 1
