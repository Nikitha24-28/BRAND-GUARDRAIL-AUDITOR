"""Audit orchestration service."""

import logging
from datetime import datetime, timezone
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.settings import settings
from app.data_sources.base import AdDataSource
from app.models import (
    Ad,
    AuditRun,
    Finding as FindingModel,
    GuardrailConfig,
    PageSnapshot as PageSnapshotModel,
    SearchTerm,
)
from app.rules import AuditContext, Finding, Rule, get_all_rules
from app.schemas import AdIn, GuardrailConfigIn, SearchTermIn
from app.services.fetcher import PageFetcher, PageSnapshot
from app.services.scoring import build_summary, score_run

logger = logging.getLogger(__name__)


class AuditService:
    """Orchestrates loading advertiser data, fetching pages, running rules, and scoring."""

    def __init__(self, db: Session, fetcher: PageFetcher | None = None) -> None:
        self._db = db
        self._fetcher = fetcher or PageFetcher()

    async def run(
        self,
        advertiser_id: int,
        mode: Literal["pre", "post"],
        data_source: AdDataSource | None = None,
    ) -> AuditRun:
        """Execute a pre- or post-expansion audit run for an advertiser."""
        del data_source  # Reserved for future direct-source ingestion
        config_row = self._db.scalar(
            select(GuardrailConfig)
            .where(GuardrailConfig.advertiser_id == advertiser_id)
            .order_by(GuardrailConfig.version.desc())
        )
        if config_row is None:
            raise ValueError(f"No GuardrailConfig found for advertiser_id={advertiser_id}")

        ad_query = select(Ad).where(Ad.advertiser_id == advertiser_id)
        if mode == "pre":
            ad_query = ad_query.where(Ad.source == "original")
        ads = list(self._db.scalars(ad_query).all())

        search_terms: list[SearchTerm] = []
        if mode == "post":
            search_terms = list(
                self._db.scalars(
                    select(SearchTerm).where(SearchTerm.advertiser_id == advertiser_id)
                ).all()
            )

        run_row = AuditRun(
            advertiser_id=advertiser_id,
            config_version=config_row.version,
            mode=mode,
            summary={},
        )
        self._db.add(run_row)
        self._db.flush()

        urls = [ad.final_url for ad in ads]
        if mode == "post":
            urls.extend(st.final_url for st in search_terms if st.final_url)
        snapshots = await self._fetcher.fetch_many(urls)

        for snap in snapshots.values():
            self._db.add(
                PageSnapshotModel(
                    run_id=run_row.id,
                    url=snap.url,
                    final_url=snap.final_url,
                    status_code=snap.status_code,
                    redirect_chain=[h.model_dump() for h in snap.redirect_chain],
                    title=snap.title,
                    h1=snap.h1,
                    text_excerpt=snap.text_excerpt,
                    text_full=snap.text_full,
                    noindex=snap.noindex,
                    load_ms=snap.load_ms,
                    error=snap.error,
                )
            )

        advertiser_row = config_row.advertiser
        config_in = GuardrailConfigIn(
            advertiser_name=advertiser_row.name,
            domain=advertiser_row.domain,
            category=config_row.category,  # type: ignore[arg-type]
            brand_terms=config_row.brand_terms,
            competitor_terms=config_row.competitor_terms,
            excluded_url_patterns=config_row.excluded_url_patterns,
            allowed_domains=config_row.allowed_domains,
            banned_phrases=config_row.banned_phrases,
            required_disclaimers=config_row.required_disclaimers,
        )

        rules = get_all_rules()
        findings: list[Finding] = []
        ad_by_id = {ad.id: ad for ad in ads}

        for ad in ads:
            ad_in = AdIn(
                campaign=ad.campaign,
                ad_group=ad.ad_group,
                headlines=ad.headlines,
                descriptions=ad.descriptions,
                final_url=ad.final_url,
                source=ad.source,  # type: ignore[arg-type]
            )
            ctx = AuditContext(
                ad=ad_in,
                page_snapshot=snapshots.get(ad.final_url),
                config=config_in,
                settings=settings,
                mode=mode,
                ad_id=ad.id,
            )
            findings.extend(self._evaluate_rules(rules, ctx))

        if mode == "post":
            for st in search_terms:
                matched_ad = ad_by_id.get(st.matched_ad_id) if st.matched_ad_id else None
                snap_url = st.final_url or (matched_ad.final_url if matched_ad else None)
                snap: PageSnapshot | None = snapshots.get(snap_url) if snap_url else None
                ctx = AuditContext(
                    ad=None,
                    page_snapshot=snap,
                    config=config_in,
                    search_term=SearchTermIn(
                        term=st.term,
                        impressions=st.impressions,
                        clicks=st.clicks,
                        final_url=st.final_url,
                    ),
                    settings=settings,
                    mode=mode,
                    ad_id=st.matched_ad_id,
                    search_term_id=st.id,
                )
                findings.extend(self._evaluate_rules(rules, ctx))

        for f in findings:
            self._db.add(
                FindingModel(
                    run_id=run_row.id,
                    ad_id=f.ad_id,
                    search_term_id=f.search_term_id,
                    rule_id=f.rule_id,
                    category=f.category,
                    severity=f.severity,
                    message=f.message,
                    evidence=f.evidence,
                    suggested_fix=f.suggested_fix,
                )
            )

        overall_score, label = score_run([ad.id for ad in ads], findings)
        run_row.finished_at = datetime.now(timezone.utc)
        run_row.overall_score = overall_score
        run_row.label = label
        run_row.summary = build_summary(findings, ads_audited=len(ads))

        self._db.commit()
        self._db.refresh(run_row)
        return run_row

    def _evaluate_rules(self, rules: list[Rule], context: AuditContext) -> list[Finding]:
        collected: list[Finding] = []
        for rule in rules:
            try:
                collected.extend(rule.evaluate(context))
            except Exception as exc:  # noqa: BLE001
                logger.exception("Rule %s crashed during evaluation", rule.id)
                collected.append(
                    Finding(
                        rule_id="RULE-ERROR",
                        category="system",
                        severity="info",
                        message=f"Rule {rule.id} raised an exception during evaluation.",
                        evidence=f"rule_id={rule.id} | error={exc}",
                        suggested_fix="Inspect application logs and fix the rule implementation.",
                        ad_id=context.ad_id,
                        search_term_id=context.search_term_id,
                    )
                )
        return collected
