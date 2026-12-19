"""Tests for AuditService and scoring."""

import httpx
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.db import Base
from app.models import Ad, Advertiser, Finding as FindingModel, GuardrailConfig, SearchTerm
from app.rules.base import AuditContext, Finding, Rule
from app.services.audit_service import AuditService
from app.services.fetcher import PageFetcher
from app.services.scoring import score_run


def _setup_db() -> Session:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)
    return Session(engine)


def _mock_fetcher(status_code: int = 200) -> PageFetcher:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/dead":
            return httpx.Response(404, text="<h1>Not Found</h1>", headers={"content-type": "text/html"})
        return httpx.Response(
            status_code,
            text="<html><head><title>StrideLab</title></head><body><h1>StrideLab Shoes</h1><p>StrideLab running shoes.</p></body></html>",
            headers={"content-type": "text/html"},
        )

    return PageFetcher(transport=httpx.MockTransport(handler))


def test_scoring_critical_and_floor_at_zero() -> None:
    """One critical gives 60; multiple criticals floor at 0."""
    crit = Finding(
        rule_id="URL-001",
        category="url",
        severity="critical",
        message="Dead",
        evidence="404",
        suggested_fix="Fix",
        ad_id=1,
    )
    score_one, label_one = score_run([1], [crit])
    assert score_one == 60.0
    assert label_one == "warning"

    score_floor, label_floor = score_run([1], [crit, crit, crit])
    assert score_floor == 0.0
    assert label_floor == "fail"


@pytest.mark.anyio
async def test_audit_service_clean_run_scores_100() -> None:
    """All-clean run scores 100 with pass label."""
    with _setup_db() as db:
        adv = Advertiser(name="StrideLab", domain="stridelab.example")
        db.add(adv)
        db.flush()
        db.add(
            GuardrailConfig(
                advertiser_id=adv.id,
                version=1,
                category="general",
                allowed_domains=["stridelab.example"],
            )
        )
        db.add(
            Ad(
                advertiser_id=adv.id,
                campaign="Core",
                ad_group="Brand",
                headlines=["StrideLab Shoes"],
                descriptions=["StrideLab running shoes."],
                final_url="https://stridelab.example/",
                source="original",
            )
        )
        db.commit()

        service = AuditService(db, fetcher=_mock_fetcher())
        run = await service.run(adv.id, mode="pre")

        assert run.overall_score == 100.0
        assert run.label == "pass"
        assert run.summary["total_findings"] == 0


@pytest.mark.anyio
async def test_audit_service_pre_vs_post_mode() -> None:
    """Pre mode audits only original ads; post mode includes ai_generated ads and search terms."""
    with _setup_db() as db:
        adv = Advertiser(name="StrideLab", domain="stridelab.example")
        db.add(adv)
        db.flush()
        db.add(
            GuardrailConfig(
                advertiser_id=adv.id,
                version=1,
                category="general",
                competitor_terms=["Nike"],
                allowed_domains=["stridelab.example"],
            )
        )
        db.add(
            Ad(
                advertiser_id=adv.id,
                campaign="Core",
                ad_group="Brand",
                headlines=["StrideLab Shoes"],
                descriptions=["StrideLab running shoes."],
                final_url="https://stridelab.example/",
                source="original",
            )
        )
        ai_ad = Ad(
            advertiser_id=adv.id,
            campaign="AI",
            ad_group="Expanded",
            headlines=["StrideLab Shoes"],
            descriptions=["StrideLab running shoes."],
            final_url="https://stridelab.example/dead",
            source="ai_generated",
        )
        db.add(ai_ad)
        db.flush()
        db.add(
            SearchTerm(
                advertiser_id=adv.id,
                term="nike running shoes",
                impressions=100,
                clicks=10,
                matched_ad_id=ai_ad.id,
                final_url="https://stridelab.example/",
            )
        )
        db.commit()

        service = AuditService(db, fetcher=_mock_fetcher())
        pre_run = await service.run(adv.id, mode="pre")
        post_run = await service.run(adv.id, mode="post")

        assert pre_run.summary["ads_audited"] == 1
        assert pre_run.overall_score == 100.0
        assert post_run.summary["ads_audited"] == 2
        assert post_run.overall_score < 100.0


@pytest.mark.anyio
async def test_audit_service_handles_crashing_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    """A crashing rule is caught, recorded as RULE-ERROR (info), and does not abort the run."""

    class CrashingRule(Rule):
        id = "CRASH-001"
        name = "Crashing Rule"
        category = "system"
        default_severity = "high"
        description = "Always raises."

        def evaluate(self, context: AuditContext) -> list[Finding]:
            raise RuntimeError("boom")

    monkeypatch.setattr("app.services.audit_service.get_all_rules", lambda: [CrashingRule()])

    with _setup_db() as db:
        adv = Advertiser(name="StrideLab", domain="stridelab.example")
        db.add(adv)
        db.flush()
        db.add(GuardrailConfig(advertiser_id=adv.id, version=1, category="general"))
        db.add(
            Ad(
                advertiser_id=adv.id,
                campaign="Core",
                ad_group="Brand",
                headlines=["StrideLab Shoes"],
                descriptions=["StrideLab running shoes."],
                final_url="https://stridelab.example/",
                source="original",
            )
        )
        db.commit()

        service = AuditService(db, fetcher=_mock_fetcher())
        run = await service.run(adv.id, mode="pre")

        findings = list(db.scalars(select(FindingModel).where(FindingModel.run_id == run.id)).all())
        assert len(findings) == 1
        assert findings[0].rule_id == "RULE-ERROR"
        assert findings[0].severity == "info"
        assert "CRASH-001" in (findings[0].evidence or "")
