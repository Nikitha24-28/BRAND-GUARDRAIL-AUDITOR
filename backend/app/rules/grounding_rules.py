"""Landing-page grounding rules (GRD-001 through GRD-005).

Known false-positive risks of these heuristics:
- Numeric extraction (GRD-001) may flag benign numbers such as model years or
  step counts if they do not appear verbatim on the landing page, or miss
  numbers written in words (e.g., "twenty percent").
- Offer phrase matching (GRD-002) uses substring checks and may miss
  paraphrased offers (e.g., "complimentary delivery" vs "free shipping").
- Jaccard token overlap (GRD-004, GRD-005) does not account for synonyms or
  morphological variants, so semantically aligned pages with different wording
  can score below MIN_KEYWORD_OVERLAP.
"""

import re

from app.rules.base import AuditContext, Finding, Rule
from app.rules.registry import register_rule

STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
        "in", "is", "it", "of", "on", "or", "that", "the", "this", "to",
        "with", "your", "our", "you", "we",
    }
)


def _ad_text(context: AuditContext) -> str:
    if context.ad is None:
        return ""
    return " ".join([*context.ad.headlines, *context.ad.descriptions])


def _page_text(context: AuditContext) -> str:
    snap = context.page_snapshot
    if snap is None:
        return ""
    return " ".join(p for p in (snap.title, snap.h1, snap.text_full) if p)


def _extract_numeric_claims(text: str) -> list[str]:
    """Extract normalized numeric claims (prices, percentages, standalone numbers)."""
    claims: list[str] = []
    # Percentages: "20%" or "20 percent"
    for match in re.finditer(r"\b(\d+(?:\.\d+)?)\s*(?:%|\bpercent\b)", text, re.IGNORECASE):
        claims.append(f"{match.group(1)}%")
    # Prices: "$59.99" or "59.99"
    for match in re.finditer(r"\$(\d+(?:\.\d+)?)", text):
        claims.append(match.group(1))
    return list(dict.fromkeys(claims))


def _claim_in_page(claim: str, page_text: str) -> bool:
    if claim.endswith("%"):
        num = re.escape(claim[:-1])
        return bool(re.search(rf"\b{num}\s*(?:%|\bpercent\b)", page_text, re.IGNORECASE))
    num = re.escape(claim)
    return bool(re.search(rf"(?:\$|\b){num}\b", page_text))


def _meaningful_tokens(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return {t for t in tokens if len(t) > 1 and t not in STOPWORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


@register_rule
class GRD001UngroundedNumbersRule(Rule):
    """Detects numeric claims (prices, percentages) in ad copy missing from the landing page."""

    id = "GRD-001"
    name = "Ungrounded Numeric Claim"
    category = "grounding"
    default_severity = "critical"
    description = "Ad copy contains a price or percentage not found on the landing page."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None or context.page_snapshot is None:
            return []
        page = _page_text(context)
        if not page.strip():
            return []
        claims = _extract_numeric_claims(_ad_text(context))
        findings: list[Finding] = []
        for claim in claims:
            if not _claim_in_page(claim, page):
                findings.append(
                    Finding(
                        rule_id=self.id,
                        category=self.category,
                        severity=self.default_severity,
                        message=f"Numeric claim '{claim}' in ad copy is not on the landing page.",
                        evidence=f"Ad claimed '{claim}', but it was not found on {context.page_snapshot.url}.",
                        suggested_fix=f"Update the ad copy or landing page so '{claim}' matches.",
                        ad_id=context.ad_id,
                        search_term_id=context.search_term_id,
                    )
                )
        return findings


@register_rule
class GRD002UngroundedOffersRule(Rule):
    """Detects offer phrases in ad copy that do not appear on the landing page."""

    id = "GRD-002"
    name = "Ungrounded Offer Claim"
    category = "grounding"
    default_severity = "high"
    description = "Ad copy promotes an offer phrase absent from the landing page."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None or context.page_snapshot is None:
            return []
        page_lower = _page_text(context).lower()
        if not page_lower.strip():
            return []
        ad_lower = _ad_text(context).lower()
        matched_in_ad = [p for p in context.settings.OFFER_PHRASES if p.lower() in ad_lower]
        if not matched_in_ad:
            return []
        if any(p.lower() in page_lower for p in matched_in_ad):
            return []
        return [
            Finding(
                rule_id=self.id,
                category=self.category,
                severity=self.default_severity,
                message=f"Ad promotes offer(s) {matched_in_ad} not found on the landing page.",
                evidence=f"Ad offers: {', '.join(matched_in_ad)} | Page: {context.page_snapshot.url}",
                suggested_fix="Remove unsubstantiated offer phrases or add them to the landing page.",
                ad_id=context.ad_id,
                search_term_id=context.search_term_id,
            )
        ]


@register_rule
class GRD003MissingDisclaimerRule(Rule):
    """Detects missing required category disclaimers on the landing page."""

    id = "GRD-003"
    name = "Missing Required Disclaimer"
    category = "grounding"
    default_severity = "high"
    description = "Landing page is missing the required disclaimer for the advertiser category."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.page_snapshot is None:
            return []
        required = context.config.required_disclaimers.get(context.config.category)
        if not required:
            return []
        page_lower = _page_text(context).lower()
        if required.lower() not in page_lower:
            return [
                Finding(
                    rule_id=self.id,
                    category=self.category,
                    severity=self.default_severity,
                    message=f"Landing page is missing required '{context.config.category}' disclaimer.",
                    evidence=f"Expected '{required}' on {context.page_snapshot.url}.",
                    suggested_fix=f"Add '{required}' to the landing page.",
                    ad_id=context.ad_id,
                    search_term_id=context.search_term_id,
                )
            ]
        return []


@register_rule
class GRD004AdPageMismatchRule(Rule):
    """Detects low keyword overlap between ad copy and landing page."""

    id = "GRD-004"
    name = "Ad and Landing Page Mismatch"
    category = "grounding"
    default_severity = "medium"
    description = "Keyword overlap between ad copy and landing page is below threshold."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None or context.page_snapshot is None:
            return []
        page_tokens = _meaningful_tokens(_page_text(context))
        ad_tokens = _meaningful_tokens(_ad_text(context))
        if not page_tokens or not ad_tokens:
            return []
        overlap = _jaccard(ad_tokens, page_tokens)
        if overlap < context.settings.MIN_KEYWORD_OVERLAP:
            return [
                Finding(
                    rule_id=self.id,
                    category=self.category,
                    severity=self.default_severity,
                    message=f"Ad-to-page keyword overlap is {overlap:.2f} (min {context.settings.MIN_KEYWORD_OVERLAP}).",
                    evidence=f"Jaccard overlap={overlap:.2f} for {context.page_snapshot.url}",
                    suggested_fix="Align ad copy keywords with the landing page content.",
                    ad_id=context.ad_id,
                    search_term_id=context.search_term_id,
                )
            ]
        return []


@register_rule
class GRD005SearchTermPageMismatchRule(Rule):
    """Detects low keyword overlap between matched search term and landing page (post mode only)."""

    id = "GRD-005"
    name = "Search Term and Landing Page Mismatch"
    category = "grounding"
    default_severity = "medium"
    description = "Keyword overlap between matched search term and landing page is below threshold."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.mode != "post" or context.search_term is None or context.page_snapshot is None:
            return []
        page_tokens = _meaningful_tokens(_page_text(context))
        term_tokens = _meaningful_tokens(context.search_term.term)
        if not page_tokens or not term_tokens:
            return []
        overlap = _jaccard(term_tokens, page_tokens)
        if overlap < context.settings.MIN_KEYWORD_OVERLAP:
            return [
                Finding(
                    rule_id=self.id,
                    category=self.category,
                    severity=self.default_severity,
                    message=f"Search-term-to-page overlap is {overlap:.2f} (min {context.settings.MIN_KEYWORD_OVERLAP}).",
                    evidence=f"Term: '{context.search_term.term}' | Jaccard overlap={overlap:.2f}",
                    suggested_fix="Add the search term as a negative keyword or route it to a more relevant page.",
                    ad_id=context.ad_id,
                    search_term_id=context.search_term_id,
                )
            ]
        return []
