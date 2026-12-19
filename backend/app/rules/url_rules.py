"""URL and landing page health guardrail rules (URL-001 through URL-008)."""

from urllib.parse import urlparse

from app.rules.base import AuditContext, Finding, Rule
from app.rules.registry import register_rule

SOFT_404_PHRASES = (
    "page not found",
    "no longer available",
    "404",
    "out of stock",
)


@register_rule
class URL001DeadPageRule(Rule):
    """Detects dead landing pages (4xx/5xx status or fetch error)."""

    id = "URL-001"
    name = "Dead Landing Page"
    category = "url"
    default_severity = "critical"
    description = "Landing page returned a 4xx/5xx HTTP status or failed to load."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        snap = context.page_snapshot
        if snap is None:
            return []
        if snap.error:
            return [
                Finding(
                    rule_id=self.id,
                    category=self.category,
                    severity=self.default_severity,
                    message="Landing page failed to load.",
                    evidence=f"URL: {snap.url} | Error: {snap.error}",
                    suggested_fix="Verify the final URL is reachable and returns HTTP 200.",
                    ad_id=context.ad_id,
                    search_term_id=context.search_term_id,
                )
            ]
        if snap.status_code is not None and snap.status_code >= 400:
            return [
                Finding(
                    rule_id=self.id,
                    category=self.category,
                    severity=self.default_severity,
                    message=f"Landing page returned HTTP {snap.status_code}.",
                    evidence=f"URL: {snap.final_url or snap.url} | Status: {snap.status_code}",
                    suggested_fix="Update the ad final_url to a live, working landing page.",
                    ad_id=context.ad_id,
                    search_term_id=context.search_term_id,
                )
            ]
        return []


@register_rule
class URL002RedirectChainRule(Rule):
    """Detects redirect chains longer than MAX_REDIRECTS."""

    id = "URL-002"
    name = "Long Redirect Chain"
    category = "url"
    default_severity = "medium"
    description = "Landing page redirect chain exceeds the configured maximum hops."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        snap = context.page_snapshot
        if snap is None:
            return []
        max_hops = context.settings.MAX_REDIRECTS
        if len(snap.redirect_chain) > max_hops:
            chain_str = " -> ".join(f"{h.url} ({h.status})" for h in snap.redirect_chain)
            return [
                Finding(
                    rule_id=self.id,
                    category=self.category,
                    severity=self.default_severity,
                    message=f"Redirect chain has {len(snap.redirect_chain)} hops (max {max_hops}).",
                    evidence=f"Chain: {chain_str} -> {snap.final_url}",
                    suggested_fix="Point the ad final_url directly to the final destination URL.",
                    ad_id=context.ad_id,
                    search_term_id=context.search_term_id,
                )
            ]
        return []


@register_rule
class URL003AllowedDomainRule(Rule):
    """Detects final URLs whose domain is not in allowed_domains."""

    id = "URL-003"
    name = "Disallowed Final URL Domain"
    category = "url"
    default_severity = "high"
    description = "Final URL domain is not listed in the advertiser's allowed_domains."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        snap = context.page_snapshot
        target_url = (snap.final_url or snap.url) if snap else (context.ad.final_url if context.ad else None)
        if not target_url or not context.config.allowed_domains:
            return []
        netloc = urlparse(target_url).netloc.lower()
        allowed = {d.lower() for d in context.config.allowed_domains}
        if netloc not in allowed:
            return [
                Finding(
                    rule_id=self.id,
                    category=self.category,
                    severity=self.default_severity,
                    message=f"Final URL domain '{netloc}' is not in allowed_domains.",
                    evidence=f"Domain: {netloc} | Allowed: {sorted(allowed)}",
                    suggested_fix="Update final_url to an approved advertiser domain.",
                    ad_id=context.ad_id,
                    search_term_id=context.search_term_id,
                )
            ]
        return []


@register_rule
class URL004ExcludedUrlPatternRule(Rule):
    """Detects final URLs matching any excluded_url_patterns."""

    id = "URL-004"
    name = "Excluded URL Pattern"
    category = "url"
    default_severity = "high"
    description = "Final URL matches an excluded URL pattern."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        snap = context.page_snapshot
        target_url = (snap.final_url or snap.url) if snap else (context.ad.final_url if context.ad else None)
        if not target_url:
            return []
        lowered = target_url.lower()
        for pattern in context.config.excluded_url_patterns:
            if pattern.lower() in lowered:
                return [
                    Finding(
                        rule_id=self.id,
                        category=self.category,
                        severity=self.default_severity,
                        message=f"Final URL matches excluded pattern '{pattern}'.",
                        evidence=f"URL: {target_url} | Matched pattern: {pattern}",
                        suggested_fix="Replace final_url with an approved campaign landing page.",
                        ad_id=context.ad_id,
                        search_term_id=context.search_term_id,
                    )
                ]
        return []


@register_rule
class URL005HttpsRule(Rule):
    """Detects non-HTTPS final URLs (configurable localhost skip)."""

    id = "URL-005"
    name = "Non-HTTPS Final URL"
    category = "url"
    default_severity = "medium"
    description = "Final URL does not use HTTPS."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        snap = context.page_snapshot
        target_url = (snap.final_url or snap.url) if snap else (context.ad.final_url if context.ad else None)
        if not target_url:
            return []
        parsed = urlparse(target_url)
        hostname = (parsed.hostname or "").lower()
        if context.settings.ALLOW_HTTP_LOCALHOST and hostname in {"localhost", "127.0.0.1"}:
            return []
        if parsed.scheme.lower() != "https":
            return [
                Finding(
                    rule_id=self.id,
                    category=self.category,
                    severity=self.default_severity,
                    message="Final URL does not use HTTPS.",
                    evidence=f"URL: {target_url} | Scheme: {parsed.scheme}",
                    suggested_fix="Serve the landing page over HTTPS and update final_url.",
                    ad_id=context.ad_id,
                    search_term_id=context.search_term_id,
                )
            ]
        return []


@register_rule
class URL006NoindexRule(Rule):
    """Detects landing pages marked with noindex."""

    id = "URL-006"
    name = "Noindex Landing Page"
    category = "url"
    default_severity = "medium"
    description = "Landing page contains a noindex directive."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        snap = context.page_snapshot
        if snap is None or not snap.noindex:
            return []
        return [
            Finding(
                rule_id=self.id,
                category=self.category,
                severity=self.default_severity,
                message="Landing page is marked noindex.",
                evidence=f"URL: {snap.final_url or snap.url} | noindex=True",
                suggested_fix="Remove the noindex directive or point the ad to an indexable page.",
                ad_id=context.ad_id,
                search_term_id=context.search_term_id,
            )
        ]


@register_rule
class URL007Soft404Rule(Rule):
    """Detects soft 404 pages (HTTP 200 with not-found messaging)."""

    id = "URL-007"
    name = "Soft 404 Page"
    category = "url"
    default_severity = "high"
    description = "Landing page returned HTTP 200 but body text indicates it is unavailable."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        snap = context.page_snapshot
        if snap is None or snap.status_code != 200 or not snap.text_full:
            return []
        lowered = snap.text_full.lower()
        for phrase in SOFT_404_PHRASES:
            if phrase in lowered:
                return [
                    Finding(
                        rule_id=self.id,
                        category=self.category,
                        severity=self.default_severity,
                        message="Landing page appears to be a soft 404.",
                        evidence=f"URL: {snap.final_url or snap.url} | Matched phrase: '{phrase}'",
                        suggested_fix="Return HTTP 404/410 for unavailable items and update the ad URL.",
                        ad_id=context.ad_id,
                        search_term_id=context.search_term_id,
                    )
                ]
        return []


@register_rule
class URL008SlowPageRule(Rule):
    """Detects slow-loading landing pages exceeding SLOW_PAGE_MS."""

    id = "URL-008"
    name = "Slow Landing Page"
    category = "url"
    default_severity = "low"
    description = "Landing page load time exceeds the configured threshold."

    def evaluate(self, context: AuditContext) -> list[Finding]:
        snap = context.page_snapshot
        if snap is None or snap.load_ms is None:
            return []
        threshold = context.settings.SLOW_PAGE_MS
        if snap.load_ms > threshold:
            return [
                Finding(
                    rule_id=self.id,
                    category=self.category,
                    severity=self.default_severity,
                    message=f"Landing page took {snap.load_ms}ms to load (threshold {threshold}ms).",
                    evidence=f"URL: {snap.final_url or snap.url} | load_ms={snap.load_ms}",
                    suggested_fix="Optimize landing page response time and asset delivery.",
                    ad_id=context.ad_id,
                    search_term_id=context.search_term_id,
                )
            ]
        return []
