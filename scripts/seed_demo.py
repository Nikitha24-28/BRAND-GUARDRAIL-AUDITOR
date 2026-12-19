"""Seed the database with StrideLab demo data and run pre/post audits."""

import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402
from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.api.advertisers import AdvertiserCreate, bulk_create_ads, create_advertiser, upsert_config  # noqa: E402
from app.core.db import SessionLocal, init_db  # noqa: E402
from app.data_sources import FileDataSource  # noqa: E402
from app.models import AuditRun, Finding, SearchTerm  # noqa: E402
from app.services.audit_service import AuditService  # noqa: E402
from app.services.fetcher import PageFetcher  # noqa: E402
from mock_site.app import app as mock_site_app  # noqa: E402


def _print_run_summary(run: AuditRun, findings: list[Finding]) -> None:
    print(f"\n=== Audit Run #{run.id} ({run.mode.upper()} mode) ===")
    print(f"Score: {run.overall_score} | Label: {run.label}")
    print(f"Ads audited: {run.summary.get('ads_audited', 0)} | Total findings: {run.summary.get('total_findings', 0)}")
    print(f"By severity: {run.summary.get('by_severity', {})}")
    print("Top findings:")
    for f in findings[:5]:
        print(f"  - [{f.severity.upper()}] {f.rule_id}: {f.message}")


ADVERTISER_PATHS: dict[str, Path] = {
    "stridelab": ROOT / "samples",
    "lumapay": ROOT / "samples" / "lumapay",
}


async def _seed_one(db: Session, samples_dir: Path, fetcher: PageFetcher) -> None:
    source = FileDataSource()
    config = source.load_config(str(samples_dir))
    ads = source.load_ads(str(samples_dir))
    terms = source.load_search_terms(str(samples_dir))

    adv = create_advertiser(
        AdvertiserCreate(name=config.advertiser_name, domain=config.domain),
        db=db,
    )
    upsert_config(adv.id, config, db=db)
    created_ads = bulk_create_ads(adv.id, ads, db=db)

    for st in terms:
        matched_ad_id = (
            created_ads[st.matched_ad_index].id
            if st.matched_ad_index is not None and st.matched_ad_index < len(created_ads)
            else None
        )
        db.add(
            SearchTerm(
                advertiser_id=adv.id,
                term=st.term,
                impressions=st.impressions,
                clicks=st.clicks,
                matched_ad_id=matched_ad_id,
                final_url=st.final_url,
            )
        )
    db.commit()

    service = AuditService(db=db, fetcher=fetcher)
    pre_run = await service.run(adv.id, mode="pre")
    post_run = await service.run(adv.id, mode="post")

    for run in (pre_run, post_run):
        findings = list(
            db.scalars(select(Finding).where(Finding.run_id == run.id).order_by(Finding.id)).all()
        )
        _print_run_summary(run, findings)


async def main(advertiser: str = "all", live: bool = False) -> None:
    """Seed selected advertiser(s) and run pre and post audits."""
    init_db()
    targets = (
        list(ADVERTISER_PATHS.values())
        if advertiser == "all"
        else [ADVERTISER_PATHS[advertiser]]
    )
    fetcher = (
        PageFetcher()
        if live
        else PageFetcher(transport=httpx.ASGITransport(app=mock_site_app))
    )
    with SessionLocal() as db:
        for samples_dir in targets:
            await _seed_one(db, samples_dir, fetcher)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed demo data and run audits.")
    parser.add_argument(
        "--advertiser",
        choices=["stridelab", "lumapay", "all"],
        default="all",
        help="Which advertiser to seed (default: all)",
    )
    parser.add_argument("--live", action="store_true", help="Fetch from live localhost:9000 instead of ASGI mock")
    args = parser.parse_args()
    asyncio.run(main(advertiser=args.advertiser, live=args.live))
