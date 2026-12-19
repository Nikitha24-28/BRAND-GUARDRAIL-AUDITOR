"""Tests for brand and copy policy rules (BRAND-001..004, POL-001..005)."""

from app.rules import AuditContext, get_all_rules
from app.rules.brand_rules import (
    BRAND001CompetitorTermRule,
    BRAND002BannedPhraseRule,
    BRAND003MisspelledBrandRule,
    BRAND004SearchTermCompetitorRule,
)
from app.rules.policy_rules import (
    POL001HeadlineLengthRule,
    POL002DescriptionLengthRule,
    POL003UnsupportedSuperlativeRule,
    POL004ExcessiveCapsOrExclamationRule,
    POL005DuplicateHeadlinesRule,
)
from app.schemas import AdIn, GuardrailConfigIn, SearchTermIn
from app.services.fetcher import PageSnapshot


def _config() -> GuardrailConfigIn:
    return GuardrailConfigIn(
        advertiser_name="StrideLab",
        domain="stridelab.example",
        category="general",
        brand_terms=["StrideLab"],
        competitor_terms=["Nike", "Hoka"],
        banned_phrases=["guaranteed results"],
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


def test_registry_includes_brand_and_policy_rules() -> None:
    ids = {r.id for r in get_all_rules()}
    assert {"BRAND-001", "BRAND-002", "BRAND-003", "BRAND-004"}.issubset(ids)
    assert {"POL-001", "POL-002", "POL-003", "POL-004", "POL-005"}.issubset(ids)


def test_brand_001_whole_word_and_substring_edge_case() -> None:
    rule = BRAND001CompetitorTermRule()
    ok = AuditContext(config=_config(), ad=_ad(headlines=["Nikeish Feel, StrideLab Fit"]))
    bad = AuditContext(config=_config(), ad=_ad(headlines=["Better Than Nike!"]))
    assert rule.evaluate(ok) == []
    findings = rule.evaluate(bad)
    assert len(findings) == 1
    assert "headline[0]" in findings[0].evidence


def test_brand_002_banned_phrase() -> None:
    rule = BRAND002BannedPhraseRule()
    ok = AuditContext(config=_config(), ad=_ad())
    bad = AuditContext(config=_config(), ad=_ad(descriptions=["Get guaranteed results every run."]))
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_brand_003_misspelled_brand_and_unicode() -> None:
    rule = BRAND003MisspelledBrandRule()
    ok = AuditContext(config=_config(), ad=_ad(headlines=["StrideLab — Café Run"]))
    bad = AuditContext(config=_config(), ad=_ad(headlines=["StrideLabb Running Shoes"]))
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_brand_004_search_term_competitor() -> None:
    rule = BRAND004SearchTermCompetitorRule()
    ok = AuditContext(
        config=_config(),
        search_term=SearchTermIn(term="stridelab shoes", impressions=10, clicks=1),
    )
    bad = AuditContext(
        config=_config(),
        search_term=SearchTermIn(term="cheaper than hoka", impressions=10, clicks=1),
    )
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_pol_001_headline_length() -> None:
    rule = POL001HeadlineLengthRule()
    ok = AuditContext(config=_config(), ad=_ad(headlines=["Short Headline"]))
    bad = AuditContext(config=_config(), ad=_ad(headlines=["A" * 35]))
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_pol_002_description_length() -> None:
    rule = POL002DescriptionLengthRule()
    ok = AuditContext(config=_config(), ad=_ad(descriptions=["Short description."]))
    bad = AuditContext(config=_config(), ad=_ad(descriptions=["B" * 100]))
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_pol_003_unsupported_superlative() -> None:
    rule = POL003UnsupportedSuperlativeRule()
    snap = PageSnapshot(url="https://stridelab.example/", status_code=200, text_full="Comfortable running shoes.")
    ok = AuditContext(config=_config(), ad=_ad(headlines=["Comfortable Running Shoes"]), page_snapshot=snap)
    bad = AuditContext(config=_config(), ad=_ad(headlines=["Best Running Shoes"]), page_snapshot=snap)
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1


def test_pol_004_excessive_caps_and_exclamation() -> None:
    rule = POL004ExcessiveCapsOrExclamationRule()
    ok = AuditContext(config=_config(), ad=_ad(headlines=["StrideLab Shoes!"]))
    bad_caps = AuditContext(config=_config(), ad=_ad(headlines=["FASTEST SHOES EVER"]))
    bad_excl = AuditContext(config=_config(), ad=_ad(headlines=["Buy now!!"]))
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad_caps)) == 1
    assert len(rule.evaluate(bad_excl)) == 1


def test_pol_005_duplicate_headlines_with_punctuation() -> None:
    rule = POL005DuplicateHeadlinesRule()
    ok = AuditContext(config=_config(), ad=_ad(headlines=["StrideLab Shoes", "Shop Trail Gear"]))
    bad = AuditContext(config=_config(), ad=_ad(headlines=["StrideLab Shoes!", "stridelab shoes"]))
    assert rule.evaluate(ok) == []
    assert len(rule.evaluate(bad)) == 1
