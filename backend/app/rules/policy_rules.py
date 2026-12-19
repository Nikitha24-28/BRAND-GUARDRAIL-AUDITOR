"""Ad copy policy guardrail rules (POL-001 through POL-005)."""

import re

from app.rules.base import AuditContext, Finding, Rule
from app.rules.registry import register_rule

SUPERLATIVE_CLAIMS = (
    "best",
    "number 1",
    "guaranteed",
    "risk-free",
    "100 percent",
    "cure",
)


@register_rule
class POL001HeadlineLengthRule(Rule):
    """Detects headlines exceeding HEADLINE_MAX characters."""

    id = "POL-001"
    name = "Headline Too Long"
    category = "policy"
    default_severity = "high"
    description = "Ad headline exceeds the maximum allowed character length."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None:
            return []
        max_len = context.settings.HEADLINE_MAX
        findings: list[Finding] = []
        for idx, headline in enumerate(context.ad.headlines):
            if len(headline) > max_len:
                findings.append(
                    Finding(
                        rule_id=self.id,
                        category=self.category,
                        severity=self.default_severity,
                        message=f"headline[{idx}] is {len(headline)} chars (max {max_len}).",
                        evidence=f"headline[{idx}]: '{headline}'",
                        suggested_fix=f"Shorten headline[{idx}] to {max_len} characters or fewer.",
                        ad_id=context.ad_id,
                        search_term_id=context.search_term_id,
                    )
                )
        return findings


@register_rule
class POL002DescriptionLengthRule(Rule):
    """Detects descriptions exceeding DESCRIPTION_MAX characters."""

    id = "POL-002"
    name = "Description Too Long"
    category = "policy"
    default_severity = "high"
    description = "Ad description exceeds the maximum allowed character length."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None:
            return []
        max_len = context.settings.DESCRIPTION_MAX
        findings: list[Finding] = []
        for idx, desc in enumerate(context.ad.descriptions):
            if len(desc) > max_len:
                findings.append(
                    Finding(
                        rule_id=self.id,
                        category=self.category,
                        severity=self.default_severity,
                        message=f"description[{idx}] is {len(desc)} chars (max {max_len}).",
                        evidence=f"description[{idx}]: '{desc}'",
                        suggested_fix=f"Shorten description[{idx}] to {max_len} characters or fewer.",
                        ad_id=context.ad_id,
                        search_term_id=context.search_term_id,
                    )
                )
        return findings


@register_rule
class POL003UnsupportedSuperlativeRule(Rule):
    """Detects superlative or absolute claims not supported by the landing page."""

    id = "POL-003"
    name = "Unsupported Superlative Claim"
    category = "policy"
    default_severity = "medium"
    description = "Ad copy makes a superlative or absolute claim absent from the landing page."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None or context.page_snapshot is None or not context.page_snapshot.text_full:
            return []
        page_lower = context.page_snapshot.text_full.lower()
        findings: list[Finding] = []
        texts = [(f"headline[{i}]", h) for i, h in enumerate(context.ad.headlines)] + [
            (f"description[{i}]", d) for i, d in enumerate(context.ad.descriptions)
        ]
        for label, text in texts:
            for claim in SUPERLATIVE_CLAIMS:
                if re.search(rf"\b{re.escape(claim)}\b", text, re.IGNORECASE):
                    if not re.search(rf"\b{re.escape(claim)}\b", page_lower, re.IGNORECASE):
                        findings.append(
                            Finding(
                                rule_id=self.id,
                                category=self.category,
                                severity=self.default_severity,
                                message=f"Unsupported claim '{claim}' in {label}.",
                                evidence=f"{label}: '{text}'",
                                suggested_fix=f"Remove '{claim}' or substantiate it on the landing page.",
                                ad_id=context.ad_id,
                                search_term_id=context.search_term_id,
                            )
                        )
        return findings


@register_rule
class POL004ExcessiveCapsOrExclamationRule(Rule):
    """Detects excessive ALL CAPS words or multiple/repeated exclamation marks."""

    id = "POL-004"
    name = "Excessive Caps or Exclamation"
    category = "policy"
    default_severity = "low"
    description = "Ad copy uses ALL CAPS words (4+ letters) or excessive exclamation marks."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None:
            return []
        brand_upper = {b.upper() for b in context.config.brand_terms}
        findings: list[Finding] = []
        texts = [(f"headline[{i}]", h) for i, h in enumerate(context.ad.headlines)] + [
            (f"description[{i}]", d) for i, d in enumerate(context.ad.descriptions)
        ]
        for label, text in texts:
            caps_words = [
                w for w in re.findall(r"\b[A-Z]{4,}\b", text) if w not in brand_upper
            ]
            has_multi_excl = "!!" in text or text.count("!") > 1
            if caps_words or has_multi_excl:
                findings.append(
                    Finding(
                        rule_id=self.id,
                        category=self.category,
                        severity=self.default_severity,
                        message=f"Excessive capitalization or exclamation marks in {label}.",
                        evidence=f"{label}: '{text}'",
                        suggested_fix="Use standard title/sentence case and at most one exclamation mark.",
                        ad_id=context.ad_id,
                        search_term_id=context.search_term_id,
                    )
                )
        return findings


@register_rule
class POL005DuplicateHeadlinesRule(Rule):
    """Detects duplicate or near-duplicate headlines within an ad."""

    id = "POL-005"
    name = "Duplicate Headlines"
    category = "policy"
    default_severity = "low"
    description = "Ad contains duplicate or near-duplicate headlines."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        if context.ad is None:
            return []
        seen: dict[str, int] = {}
        findings: list[Finding] = []
        for idx, headline in enumerate(context.ad.headlines):
            normalized = re.sub(r"[^\w\s]", "", headline.lower()).strip()
            normalized = " ".join(normalized.split())
            if normalized in seen:
                prev_idx = seen[normalized]
                findings.append(
                    Finding(
                        rule_id=self.id,
                        category=self.category,
                        severity=self.default_severity,
                        message=f"headline[{idx}] duplicates headline[{prev_idx}].",
                        evidence=f"headline[{prev_idx}]: '{context.ad.headlines[prev_idx]}' | headline[{idx}]: '{headline}'",
                        suggested_fix=f"Rewrite headline[{idx}] to provide unique value.",
                        ad_id=context.ad_id,
                        search_term_id=context.search_term_id,
                    )
                )
            else:
                seen[normalized] = idx
        return findings
