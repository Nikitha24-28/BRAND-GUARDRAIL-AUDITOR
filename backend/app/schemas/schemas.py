"""Pydantic v2 schemas for inputs, outputs, and API responses."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class GuardrailConfigIn(BaseModel):
    """Input schema for advertiser guardrail configuration."""

    advertiser_name: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    category: Literal["general", "finance", "health"] = "general"
    brand_terms: list[str] = Field(default_factory=list)
    competitor_terms: list[str] = Field(default_factory=list)
    excluded_url_patterns: list[str] = Field(default_factory=list)
    allowed_domains: list[str] = Field(default_factory=list)
    banned_phrases: list[str] = Field(default_factory=list)
    required_disclaimers: dict[str, str] = Field(default_factory=dict)


class GuardrailConfigOut(BaseModel):
    """Output schema for persisted guardrail configuration."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    advertiser_id: int
    version: int
    category: Literal["general", "finance", "health"]
    brand_terms: list[str]
    competitor_terms: list[str]
    excluded_url_patterns: list[str]
    allowed_domains: list[str]
    banned_phrases: list[str]
    required_disclaimers: dict[str, str]
    created_at: datetime


class AdIn(BaseModel):
    """Input schema for an ad creative."""

    campaign: str = Field(min_length=1)
    ad_group: str = Field(min_length=1)
    headlines: list[str] = Field(min_length=1)
    descriptions: list[str] = Field(min_length=1)
    final_url: str = Field(min_length=1)
    source: Literal["original", "ai_generated"]


class AdOut(AdIn):
    """Output schema for a persisted ad creative."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    advertiser_id: int
    created_at: datetime


class SearchTermIn(BaseModel):
    """Input schema for a matched search term row."""

    term: str = Field(min_length=1)
    impressions: int = Field(ge=0)
    clicks: int = Field(ge=0)
    matched_ad_index: int | None = Field(default=None, ge=0)
    final_url: str | None = None


class SearchTermOut(BaseModel):
    """Output schema for a persisted search term."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    advertiser_id: int
    term: str
    impressions: int
    clicks: int
    matched_ad_id: int | None
    final_url: str | None
    created_at: datetime


class FindingOut(BaseModel):
    """Output schema for a guardrail audit finding."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: int
    ad_id: int | None
    search_term_id: int | None
    rule_id: str
    category: str
    severity: Literal["info", "low", "medium", "high", "critical"]
    message: str
    evidence: str | None
    suggested_fix: str | None


class PageSnapshotOut(BaseModel):
    """Output schema for a fetched landing page snapshot."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: int
    url: str
    final_url: str | None
    status_code: int | None
    redirect_chain: list[dict[str, Any] | str]
    title: str | None
    h1: str | None
    text_excerpt: str | None
    text_full: str | None
    noindex: bool
    load_ms: int | None
    error: str | None


class AuditRunOut(BaseModel):
    """Output schema for an audit run summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    advertiser_id: int
    config_version: int
    mode: Literal["pre", "post"]
    started_at: datetime
    finished_at: datetime | None
    overall_score: float | None
    label: str | None
    summary: dict[str, Any]
