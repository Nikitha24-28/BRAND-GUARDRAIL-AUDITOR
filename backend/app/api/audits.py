"""Audit run, findings, ad scores, and page snapshot endpoints."""

import csv
import html
import io
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models import Ad, Advertiser, AuditRun, Finding, GuardrailConfig, PageSnapshot
from app.rules.base import Finding as RuleFinding
from app.schemas import AdOut, AuditRunOut, FindingOut, PageSnapshotOut
from app.services.audit_service import AuditService
from app.services.fetcher import PageFetcher
from app.services.scoring import score_ad

router = APIRouter(prefix="/audits", tags=["audits"])


class AuditRunCreate(BaseModel):
    """Request body for triggering an audit run."""

    advertiser_id: int
    mode: Literal["pre", "post"]


class AuditedAdOut(BaseModel):
    """Ad with its computed score and finding counts for a specific run."""

    ad: AdOut
    score: float
    finding_counts: dict[str, int]


def get_page_fetcher() -> PageFetcher:
    """Dependency provider for PageFetcher (overridable in tests)."""
    return PageFetcher()


def _get_run_or_404(db: Session, run_id: int) -> AuditRun:
    run = db.get(AuditRun, run_id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Audit run not found")
    return run


@router.post("", response_model=AuditRunOut, status_code=status.HTTP_201_CREATED)
async def run_audit(
    payload: AuditRunCreate,
    db: Session = Depends(get_db),
    fetcher: PageFetcher = Depends(get_page_fetcher),
) -> AuditRun:
    """Execute a pre- or post-expansion audit run."""
    if db.get(Advertiser, payload.advertiser_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Advertiser not found")

    service = AuditService(db=db, fetcher=fetcher)
    try:
        return await service.run(advertiser_id=payload.advertiser_id, mode=payload.mode)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("", response_model=list[AuditRunOut])
def list_audits(db: Session = Depends(get_db)) -> list[AuditRun]:
    """List all audit runs."""
    return list(db.scalars(select(AuditRun).order_by(AuditRun.id.desc())).all())


@router.get("/{run_id}", response_model=AuditRunOut)
def get_audit(run_id: int, db: Session = Depends(get_db)) -> AuditRun:
    """Get a single audit run by ID."""
    return _get_run_or_404(db, run_id)


@router.get("/{run_id}/ads", response_model=list[AuditedAdOut])
def get_audit_ads(run_id: int, db: Session = Depends(get_db)) -> list[AuditedAdOut]:
    """Return each audited ad in the run with its score and finding counts."""
    run = _get_run_or_404(db, run_id)
    ad_query = select(Ad).where(Ad.advertiser_id == run.advertiser_id)
    if run.mode == "pre":
        ad_query = ad_query.where(Ad.source == "original")
    ads = list(db.scalars(ad_query.order_by(Ad.id)).all())

    findings = list(db.scalars(select(Finding).where(Finding.run_id == run_id)).all())
    by_ad: dict[int, list[Finding]] = {ad.id: [] for ad in ads}
    for f in findings:
        if f.ad_id is not None and f.ad_id in by_ad:
            by_ad[f.ad_id].append(f)

    result: list[AuditedAdOut] = []
    for ad in ads:
        ad_findings = by_ad[ad.id]
        rule_findings = [
            RuleFinding(
                rule_id=f.rule_id,
                category=f.category,
                severity=f.severity,  # type: ignore[arg-type]
                message=f.message,
                evidence=f.evidence or "",
                suggested_fix=f.suggested_fix or "",
                ad_id=f.ad_id,
                search_term_id=f.search_term_id,
            )
            for f in ad_findings
        ]
        counts: dict[str, int] = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
        for f in ad_findings:
            counts[f.severity] = counts.get(f.severity, 0) + 1
        result.append(
            AuditedAdOut(
                ad=AdOut.model_validate(ad),
                score=score_ad(rule_findings),
                finding_counts=counts,
            )
        )
    return result


@router.get("/{run_id}/findings", response_model=list[FindingOut])
def get_audit_findings(
    run_id: int,
    severity: str | None = Query(default=None),
    rule_id: str | None = Query(default=None),
    category: str | None = Query(default=None),
    ad_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Finding]:
    """List findings for an audit run with optional filters."""
    _get_run_or_404(db, run_id)
    query = select(Finding).where(Finding.run_id == run_id)
    if severity is not None:
        query = query.where(Finding.severity == severity)
    if rule_id is not None:
        query = query.where(Finding.rule_id == rule_id)
    if category is not None:
        query = query.where(Finding.category == category)
    if ad_id is not None:
        query = query.where(Finding.ad_id == ad_id)
    return list(db.scalars(query.order_by(Finding.id)).all())


@router.get("/{run_id}/pages", response_model=list[PageSnapshotOut])
def get_audit_pages(run_id: int, db: Session = Depends(get_db)) -> list[PageSnapshot]:
    """List all page snapshots captured during an audit run."""
    _get_run_or_404(db, run_id)
    return list(
        db.scalars(
            select(PageSnapshot).where(PageSnapshot.run_id == run_id).order_by(PageSnapshot.id)
        ).all()
    )


@router.get("/{run_id}/export.csv")
def export_audit_csv(run_id: int, db: Session = Depends(get_db)) -> StreamingResponse:
    """Export all findings for an audit run as a plain-language CSV."""
    _get_run_or_404(db, run_id)
    findings = list(db.scalars(select(Finding).where(Finding.run_id == run_id).order_by(Finding.id)).all())
    ads_by_id = {
        ad.id: ad for ad in db.scalars(select(Ad)).all()
    }

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["Severity", "Rule ID", "Category", "Issue", "Evidence", "Suggested Fix", "Campaign", "First Headline", "Final URL"]
    )
    for f in findings:
        ad = ads_by_id.get(f.ad_id) if f.ad_id is not None else None
        writer.writerow(
            [
                f.severity,
                f.rule_id,
                f.category,
                f.message,
                f.evidence or "",
                f.suggested_fix or "",
                ad.campaign if ad else "",
                ad.headlines[0] if ad and ad.headlines else "",
                ad.final_url if ad else "",
            ]
        )

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="audit_run_{run_id}.csv"'},
    )


@router.get("/{run_id}/export.html", response_class=HTMLResponse)
def export_audit_html(run_id: int, db: Session = Depends(get_db)) -> HTMLResponse:
    """Export a printable HTML report for an audit run."""
    run = _get_run_or_404(db, run_id)
    findings = list(db.scalars(select(Finding).where(Finding.run_id == run_id).order_by(Finding.id)).all())
    cfg = db.scalar(
        select(GuardrailConfig)
        .where(
            GuardrailConfig.advertiser_id == run.advertiser_id,
            GuardrailConfig.version == run.config_version,
        )
    )

    mode_label = "Before expansion (Pre)" if run.mode == "pre" else "After expansion (Post)"
    rows_html = "".join(
        f"<tr><td>{html.escape(f.severity.upper())}</td>"
        f"<td><code>{html.escape(f.rule_id)}</code></td>"
        f"<td>{html.escape(f.message)}</td>"
        f"<td>{html.escape(f.suggested_fix or '')}</td></tr>"
        for f in findings
    )
    cfg_summary = (
        f"Category: {html.escape(cfg.category)} | "
        f"Brand terms: {html.escape(', '.join(cfg.brand_terms))} | "
        f"Competitors: {html.escape(', '.join(cfg.competitor_terms))}"
        if cfg
        else f"Config v{run.config_version}"
    )

    report = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Audit Report #{run.id}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; max-width: 900px; margin: 2rem auto; color: #0f172a; }}
    .banner {{ padding: 1rem 1.25rem; border: 1px solid #cbd5e1; border-radius: 8px; background: #f8fafc; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 1.5rem; font-size: 14px; }}
    th, td {{ border: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; }}
    th {{ background: #f1f5f9; }}
  </style>
</head>
<body>
  <h1>Brand Guardrail Audit Report #{run.id}</h1>
  <div class="banner">
    <p><strong>Date:</strong> {run.started_at.isoformat()} | <strong>Mode:</strong> {mode_label}</p>
    <p><strong>Score:</strong> {run.overall_score} ({html.escape(run.label or '')}) | <strong>Findings:</strong> {len(findings)}</p>
    <p><strong>Guardrails used:</strong> {cfg_summary}</p>
  </div>
  <table>
    <thead><tr><th>Severity</th><th>Rule</th><th>What we found</th><th>How to fix it</th></tr></thead>
    <tbody>{rows_html}</tbody>
  </table>
</body>
</html>"""
    return HTMLResponse(
        content=report,
        headers={"Content-Disposition": f'attachment; filename="audit_run_{run_id}.html"'},
    )
