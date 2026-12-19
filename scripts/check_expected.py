"""Compare actual audit findings against docs/expected_findings.md."""

import asyncio
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402
from sqlalchemy import create_engine, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.db import Base  # noqa: E402
from app.data_sources import FileDataSource  # noqa: E402
from app.models import Ad, Advertiser, Finding, GuardrailConfig, SearchTerm  # noqa: E402
from app.services.audit_service import AuditService  # noqa: E402
from app.services.fetcher import PageFetcher  # noqa: E402
from mock_site.app import app as mock_site_app  # noqa: E402


def _parse_expected_rules(md_path: Path) -> tuple[dict[int, set[str]], dict[int, set[str]]]:
    """Parse expected rule IDs for ads (0-indexed) and search terms (1-indexed) from markdown."""
    text = md_path.read_text(encoding="utf-8")
    ad_expected: dict[int, set[str]] = {}
    term_expected: dict[int, set[str]] = {}

    section = ""
    for line in text.splitlines():
        if line.startswith("## Ads"):
            section = "ads"
            continue
        if line.startswith("## Search Terms"):
            section = "terms"
            continue
        if not line.startswith("|") or line.startswith("| Index") or line.startswith("| Row") or line.startswith("| ---"):
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) < 4 or not cols[0].isdigit():
            continue
        idx = int(cols[0])
        rules = set(re.findall(r"(?:URL|BRAND|POL|GRD)-\d{3}", cols[3]))
        if section == "ads":
            ad_expected[idx] = rules
        elif section == "terms":
            term_expected[idx] = rules

    return ad_expected, term_expected


async def main() -> int:
    """Run post audit in-memory and compare findings with docs/expected_findings.md."""
    ad_expected, term_expected = _parse_expected_rules(ROOT / "docs" / "expected_findings.md")

    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(bind=engine)

    source = FileDataSource()
    samples_dir = ROOT / "samples"
    config = source.load_config(str(samples_dir))
    ads = source.load_ads(str(samples_dir))
    terms = source.load_search_terms(str(samples_dir))

    with Session(engine) as db:
        adv = Advertiser(name=config.advertiser_name, domain=config.domain)
        db.add(adv)
        db.flush()
        db.add(
            GuardrailConfig(
                advertiser_id=adv.id,
                version=1,
                category=config.category,
                brand_terms=config.brand_terms,
                competitor_terms=config.competitor_terms,
                excluded_url_patterns=config.excluded_url_patterns,
                allowed_domains=config.allowed_domains,
                banned_phrases=config.banned_phrases,
                required_disclaimers=config.required_disclaimers,
            )
        )
        ad_rows: list[Ad] = []
        for a in ads:
            row = Ad(
                advertiser_id=adv.id,
                campaign=a.campaign,
                ad_group=a.ad_group,
                headlines=a.headlines,
                descriptions=a.descriptions,
                final_url=a.final_url,
                source=a.source,
            )
            db.add(row)
            ad_rows.append(row)
        db.flush()

        term_rows: list[SearchTerm] = []
        for st in terms:
            matched_ad_id = (
                ad_rows[st.matched_ad_index].id
                if st.matched_ad_index is not None and st.matched_ad_index < len(ad_rows)
                else None
            )
            row = SearchTerm(
                advertiser_id=adv.id,
                term=st.term,
                impressions=st.impressions,
                clicks=st.clicks,
                matched_ad_id=matched_ad_id,
                final_url=st.final_url,
            )
            db.add(row)
            term_rows.append(row)
        db.commit()

        fetcher = PageFetcher(transport=httpx.ASGITransport(app=mock_site_app))
        run = await AuditService(db=db, fetcher=fetcher).run(adv.id, mode="post")
        findings = list(db.scalars(select(Finding).where(Finding.run_id == run.id)).all())

        actual_by_ad: dict[int, set[str]] = {i: set() for i in range(len(ad_rows))}
        ad_id_to_idx = {r.id: i for i, r in enumerate(ad_rows)}
        actual_by_term: dict[int, set[str]] = {i + 1: set() for i in range(len(term_rows))}
        term_id_to_row = {r.id: i + 1 for i, r in enumerate(term_rows)}

        for f in findings:
            if f.search_term_id is not None and f.search_term_id in term_id_to_row:
                actual_by_term[term_id_to_row[f.search_term_id]].add(f.rule_id)
            elif f.ad_id is not None and f.ad_id in ad_id_to_idx:
                actual_by_ad[ad_id_to_idx[f.ad_id]].add(f.rule_id)

    mismatches = 0
    for idx, exp in sorted(ad_expected.items()):
        act = actual_by_ad.get(idx, set())
        missing = exp - act
        unexpected = act - exp
        if missing or unexpected:
            mismatches += 1
            print(f"Ad[{idx}] mismatch | missing={sorted(missing)} | unexpected={sorted(unexpected)}")

    for row_num, exp in sorted(term_expected.items()):
        act = actual_by_term.get(row_num, set())
        missing = exp - act
        unexpected = act - exp
        if missing or unexpected:
            mismatches += 1
            print(f"Term[{row_num}] mismatch | missing={sorted(missing)} | unexpected={sorted(unexpected)}")

    if mismatches == 0:
        print("All ad and search term findings match docs/expected_findings.md!")
    return mismatches


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
