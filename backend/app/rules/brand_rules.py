"""Brand safety and search-term guardrail rules (BRAND-001 through BRAND-004)."""

import re

from rapidfuzz.distance import Levenshtein

from app.rules.base import AuditContext, Finding, Rule
from app.rules.registry import register_rule


def _iter_ad_texts(context: AuditContext) -> list[tuple[str, str]]:
    """Return (label, text) pairs for all headlines and descriptions."""
    if context.ad is None:
        return []
    items: list[tuple[str, str]] = []
    for idx, h in enumerate(context.ad.headlines):
        items.append((f"headline[{idx}]", h))
    for idx, d in enumerate(context.ad.descriptions):
        items.append((f"description[{idx}]", d))
    return items


@register_rule
class BRAND001CompetitorTermRule(Rule):
    """Detects competitor terms in ad headlines or descriptions."""

    id = "BRAND-001"
    name = "Competitor Term in Ad Copy"
    category = "brand"
    default_severity = "high"
    description = "A competitor term appears in an ad headline or description."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None or not context.config.competitor_terms:
            return []
        findings: list[Finding] = []
        for label, text in _iter_ad_texts(context):
            for term in context.config.competitor_terms:
                pattern = re.compile(rf"\b{re.escape(term)}\b", re.IGNORECASE)
                if pattern.search(text):
                    findings.append(
                        Finding(
                            rule_id=self.id,
                            category=self.category,
                            severity=self.default_severity,
                            message=f"Competitor term '{term}' found in {label}.",
                            evidence=f"{label}: '{text}'",
                            suggested_fix=f"Remove '{term}' from {label} and highlight your own brand.",
                            ad_id=context.ad_id,
                            search_term_id=context.search_term_id,
                        )
                    )
        return findings


@register_rule
class BRAND002BannedPhraseRule(Rule):
    """Detects banned phrases in ad headlines or descriptions."""

    id = "BRAND-002"
    name = "Banned Phrase in Ad Copy"
    category = "brand"
    default_severity = "high"
    description = "A banned phrase appears in an ad headline or description."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None or not context.config.banned_phrases:
            return []
        findings: list[Finding] = []
        for label, text in _iter_ad_texts(context):
            lowered = text.lower()
            for phrase in context.config.banned_phrases:
                if phrase.lower() in lowered:
                    findings.append(
                        Finding(
                            rule_id=self.id,
                            category=self.category,
                            severity=self.default_severity,
                            message=f"Banned phrase '{phrase}' found in {label}.",
                            evidence=f"{label}: '{text}'",
                            suggested_fix=f"Remove '{phrase}' from {label} to comply with brand policy.",
                            ad_id=context.ad_id,
                            search_term_id=context.search_term_id,
                        )
                    )
        return findings


@register_rule
class BRAND003MisspelledBrandRule(Rule):
    """Detects likely misspellings of brand terms using edit distance."""

    id = "BRAND-003"
    name = "Misspelled Brand Term"
    category = "brand"
    default_severity = "medium"
    description = "Ad copy contains a word within small edit distance of a brand term."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None or not context.config.brand_terms:
            return []
        single_word_brands = [
            b.lower() for b in context.config.brand_terms if " " not in b.strip() and len(b.strip()) >= 4
        ]
        if not single_word_brands:
            return []

        findings: list[Finding] = []
        for label, text in _iter_ad_texts(context):
            words = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+", text)
            for word in words:
                w_low = word.lower()
                if w_low in single_word_brands:
                    continue
                for brand in single_word_brands:
                    dist = Levenshtein.distance(w_low, brand)
                    if 1 <= dist <= 2 and abs(len(w_low) - len(brand)) <= 2:
                        findings.append(
                            Finding(
                                rule_id=self.id,
                                category=self.category,
                                severity=self.default_severity,
                                message=f"Possible misspelled brand '{word}' in {label} (expected '{brand}').",
                                evidence=f"{label}: '{text}' (token '{word}')",
                                suggested_fix=f"Replace '{word}' with the exact brand spelling.",
                                ad_id=context.ad_id,
                                search_term_id=context.search_term_id,
                            )
                        )
                        break
        return findings


@register_rule
class BRAND004SearchTermCompetitorRule(Rule):
    """Detects competitor terms in matched search terms."""

    id = "BRAND-004"
    name = "Competitor Term in Search Term"
    category = "brand"
    default_severity = "high"
    description = "Matched search term contains a competitor term."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.search_term is None or not context.config.competitor_terms:
            return []
        term_text = context.search_term.term
        for comp in context.config.competitor_terms:
            pattern = re.compile(rf"\b{re.escape(comp)}\b", re.IGNORECASE)
            if pattern.search(term_text):
                return [
                    Finding(
                        rule_id=self.id,
                        category=self.category,
                        severity=self.default_severity,
                        message=f"Matched search term contains competitor '{comp}'.",
                        evidence=f"Search term: '{term_text}'",
                        suggested_fix=f"Add '{comp}' as a negative keyword if competitor bidding is unintended.",
                        ad_id=context.ad_id,
                        search_term_id=context.search_term_id,
                    )
                ]
        return []
