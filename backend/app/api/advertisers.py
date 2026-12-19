"""Advertiser, guardrail config, ad, and search-term endpoints."""

import csv
import io
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models import Ad, Advertiser, GuardrailConfig, SearchTerm
from app.schemas import AdIn, AdOut, GuardrailConfigIn, GuardrailConfigOut, SearchTermIn, SearchTermOut

router = APIRouter(prefix="/advertisers", tags=["advertisers"])


class AdvertiserCreate(BaseModel):
    """Request body for creating an advertiser."""

    name: str = Field(min_length=1)
    domain: str = Field(min_length=1)


class AdvertiserOut(BaseModel):
    """Response model for an advertiser."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    domain: str


def _get_advertiser_or_404(db: Session, advertiser_id: int) -> Advertiser:
    adv = db.get(Advertiser, advertiser_id)
    if adv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Advertiser not found")
    return adv


@router.post("", response_model=AdvertiserOut, status_code=status.HTTP_201_CREATED)
def create_advertiser(payload: AdvertiserCreate, db: Session = Depends(get_db)) -> Advertiser:
    """Create a new advertiser."""
    adv = Advertiser(name=payload.name, domain=payload.domain)
    db.add(adv)
    db.commit()
    db.refresh(adv)
    return adv


@router.get("", response_model=list[AdvertiserOut])
def list_advertisers(db: Session = Depends(get_db)) -> list[Advertiser]:
    """List all advertisers."""
    return list(db.scalars(select(Advertiser).order_by(Advertiser.id)).all())


@router.put("/{advertiser_id}/config", response_model=GuardrailConfigOut)
def upsert_config(
    advertiser_id: int,
    payload: GuardrailConfigIn,
    db: Session = Depends(get_db),
) -> GuardrailConfig:
    """Create a new versioned guardrail configuration for an advertiser."""
    _get_advertiser_or_404(db, advertiser_id)
    latest = db.scalar(
        select(GuardrailConfig)
        .where(GuardrailConfig.advertiser_id == advertiser_id)
        .order_by(GuardrailConfig.version.desc())
    )
    next_version = (latest.version + 1) if latest else 1
    cfg = GuardrailConfig(
        advertiser_id=advertiser_id,
        version=next_version,
        category=payload.category,
        brand_terms=payload.brand_terms,
        competitor_terms=payload.competitor_terms,
        excluded_url_patterns=payload.excluded_url_patterns,
        allowed_domains=payload.allowed_domains,
        banned_phrases=payload.banned_phrases,
        required_disclaimers=payload.required_disclaimers,
    )
    db.add(cfg)
    db.commit()
    db.refresh(cfg)
    return cfg


@router.get("/{advertiser_id}/config", response_model=GuardrailConfigOut)
def get_latest_config(advertiser_id: int, db: Session = Depends(get_db)) -> GuardrailConfig:
    """Get the latest guardrail configuration for an advertiser."""
    _get_advertiser_or_404(db, advertiser_id)
    cfg = db.scalar(
        select(GuardrailConfig)
        .where(GuardrailConfig.advertiser_id == advertiser_id)
        .order_by(GuardrailConfig.version.desc())
    )
    if cfg is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Guardrail config not found")
    return cfg


@router.post("/{advertiser_id}/ads", response_model=list[AdOut], status_code=status.HTTP_201_CREATED)
def bulk_create_ads(
    advertiser_id: int,
    payload: list[AdIn],
    db: Session = Depends(get_db),
) -> list[Ad]:
    """Bulk-create ads for an advertiser."""
    _get_advertiser_or_404(db, advertiser_id)
    created: list[Ad] = []
    for item in payload:
        ad = Ad(
            advertiser_id=advertiser_id,
            campaign=item.campaign,
            ad_group=item.ad_group,
            headlines=item.headlines,
            descriptions=item.descriptions,
            final_url=item.final_url,
            source=item.source,
        )
        db.add(ad)
        created.append(ad)
    db.commit()
    for ad in created:
        db.refresh(ad)
    return created


@router.get("/{advertiser_id}/ads", response_model=list[AdOut])
def list_ads(advertiser_id: int, db: Session = Depends(get_db)) -> list[Ad]:
    """List all ads for an advertiser."""
    _get_advertiser_or_404(db, advertiser_id)
    return list(db.scalars(select(Ad).where(Ad.advertiser_id == advertiser_id).order_by(Ad.id)).all())


@router.post(
    "/{advertiser_id}/search-terms",
    response_model=list[SearchTermOut],
    status_code=status.HTTP_201_CREATED,
)
async def upload_search_terms(
    advertiser_id: int,
    file: UploadFile,
    db: Session = Depends(get_db),
) -> list[SearchTerm]:
    """Upload a search_terms.csv file for an advertiser."""
    _get_advertiser_or_404(db, advertiser_id)
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV must be UTF-8 encoded") from exc

    ads = list(db.scalars(select(Ad).where(Ad.advertiser_id == advertiser_id).order_by(Ad.id)).all())
    reader = csv.DictReader(io.StringIO(text))
    created: list[SearchTerm] = []

    for row_num, row in enumerate(reader, start=2):
        cleaned: dict[str, Any] = {
            "term": (row.get("term") or "").strip(),
            "impressions": row.get("impressions"),
            "clicks": row.get("clicks"),
            "matched_ad_index": (
                row.get("matched_ad_index").strip()
                if row.get("matched_ad_index") not in (None, "")
                else None
            ),
            "final_url": (
                row.get("final_url").strip()
                if row.get("final_url") not in (None, "")
                else None
            ),
        }
        try:
            validated = SearchTermIn.model_validate(cleaned)
        except ValidationError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid CSV row {row_num}: {exc}",
            ) from exc

        matched_ad_id: int | None = None
        if validated.matched_ad_index is not None and validated.matched_ad_index < len(ads):
            matched_ad_id = ads[validated.matched_ad_index].id

        st = SearchTerm(
            advertiser_id=advertiser_id,
            term=validated.term,
            impressions=validated.impressions,
            clicks=validated.clicks,
            matched_ad_id=matched_ad_id,
            final_url=validated.final_url,
        )
        db.add(st)
        created.append(st)

    db.commit()
    for st in created:
        db.refresh(st)
    return created
