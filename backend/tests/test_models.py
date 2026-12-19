"""Tests for SQLAlchemy 2.x declarative models using in-memory SQLite."""

from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.db import Base
from app.models import (
    Ad,
    Advertiser,
    AuditRun,
    Finding,
    GuardrailConfig,
    PageSnapshot,
    SearchTerm,
)


def test_insert_and_read_all_tables() -> None:
    """Create an in-memory SQLite DB, insert one row per table, and read it back."""
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)

    with Session(engine) as session:
        advertiser = Advertiser(name="Acme Health", domain="acmehealth.example")
        session.add(advertiser)
        session.flush()

        config = GuardrailConfig(
            advertiser_id=advertiser.id,
            version=1,
            category="health",
            brand_terms=["Acme Health"],
            competitor_terms=["RivalCare"],
            excluded_url_patterns=["/promo/expired"],
            allowed_domains=["acmehealth.example"],
            banned_phrases=["guaranteed cure"],
            required_disclaimers={"health": "Consult a physician before use."},
        )
        session.add(config)

        ad = Ad(
            advertiser_id=advertiser.id,
            campaign="Spring Search",
            ad_group="Core",
            headlines=["Acme Health Care"],
            descriptions=["Trusted wellness support."],
            final_url="https://acmehealth.example/care",
            source="original",
        )
        session.add(ad)
        session.flush()

        search_term = SearchTerm(
            advertiser_id=advertiser.id,
            term="acme health care",
            impressions=120,
            clicks=15,
            matched_ad_id=ad.id,
            final_url="https://acmehealth.example/care",
        )
        session.add(search_term)
        session.flush()

        run = AuditRun(
            advertiser_id=advertiser.id,
            config_version=1,
            mode="post",
            finished_at=datetime.now(timezone.utc),
            overall_score=92.5,
            label="low_risk",
            summary={"total_findings": 1},
        )
        session.add(run)
        session.flush()

        snapshot = PageSnapshot(
            run_id=run.id,
            url="https://acmehealth.example/care",
            final_url="https://acmehealth.example/care",
            status_code=200,
            redirect_chain=[],
            title="Acme Health Care",
            h1="Welcome to Acme Health",
            text_excerpt="Consult a physician before use.",
            text_full="Welcome to Acme Health. Consult a physician before use.",
            noindex=False,
            load_ms=145,
            error=None,
        )
        session.add(snapshot)

        finding = Finding(
            run_id=run.id,
            ad_id=ad.id,
            search_term_id=search_term.id,
            rule_id="GRD-001",
            category="brand",
            severity="medium",
            message="Sample finding",
            evidence="acme health care",
            suggested_fix="Review ad copy.",
        )
        session.add(finding)
        session.commit()

        assert session.scalar(select(Advertiser)).name == "Acme Health"
        assert session.scalar(select(GuardrailConfig)).category == "health"
        assert session.scalar(select(Ad)).source == "original"
        assert session.scalar(select(SearchTerm)).matched_ad_id == ad.id
        assert session.scalar(select(AuditRun)).overall_score == 92.5
        assert session.scalar(select(PageSnapshot)).status_code == 200
        assert session.scalar(select(Finding)).rule_id == "GRD-001"
