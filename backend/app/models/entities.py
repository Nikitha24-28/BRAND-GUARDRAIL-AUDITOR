"""SQLAlchemy 2.x declarative models for Brand Guardrail Auditor."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


def _utcnow() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(timezone.utc)


class Advertiser(Base):
    """Advertiser account metadata."""

    __tablename__ = "advertisers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    guardrail_configs: Mapped[list["GuardrailConfig"]] = relationship(back_populates="advertiser")
    ads: Mapped[list["Ad"]] = relationship(back_populates="advertiser")
    search_terms: Mapped[list["SearchTerm"]] = relationship(back_populates="advertiser")
    audit_runs: Mapped[list["AuditRun"]] = relationship(back_populates="advertiser")


class GuardrailConfig(Base):
    """Versioned guardrail configuration for an advertiser."""

    __tablename__ = "guardrail_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    advertiser_id: Mapped[int] = mapped_column(ForeignKey("advertisers.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="general")
    brand_terms: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    competitor_terms: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    excluded_url_patterns: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    allowed_domains: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    banned_phrases: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    required_disclaimers: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    advertiser: Mapped["Advertiser"] = relationship(back_populates="guardrail_configs")


class Ad(Base):
    """Ad creative (original or AI-generated) associated with an advertiser."""

    __tablename__ = "ads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    advertiser_id: Mapped[int] = mapped_column(ForeignKey("advertisers.id"), nullable=False)
    campaign: Mapped[str] = mapped_column(String(255), nullable=False)
    ad_group: Mapped[str] = mapped_column(String(255), nullable=False)
    headlines: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    descriptions: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    final_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    advertiser: Mapped["Advertiser"] = relationship(back_populates="ads")


class SearchTerm(Base):
    """Matched search term report row."""

    __tablename__ = "search_terms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    advertiser_id: Mapped[int] = mapped_column(ForeignKey("advertisers.id"), nullable=False)
    term: Mapped[str] = mapped_column(String(512), nullable=False)
    impressions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    clicks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    matched_ad_id: Mapped[int | None] = mapped_column(ForeignKey("ads.id"), nullable=True)
    final_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    advertiser: Mapped["Advertiser"] = relationship(back_populates="search_terms")
    matched_ad: Mapped["Ad | None"] = relationship()


class AuditRun(Base):
    """Single pre- or post-expansion audit execution."""

    __tablename__ = "audit_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    advertiser_id: Mapped[int] = mapped_column(ForeignKey("advertisers.id"), nullable=False)
    config_version: Mapped[int] = mapped_column(Integer, nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    label: Mapped[str | None] = mapped_column(String(64), nullable=True)
    summary: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    advertiser: Mapped["Advertiser"] = relationship(back_populates="audit_runs")
    page_snapshots: Mapped[list["PageSnapshot"]] = relationship(back_populates="run")
    findings: Mapped[list["Finding"]] = relationship(back_populates="run")


class PageSnapshot(Base):
    """Fetched landing page snapshot captured during an audit run."""

    __tablename__ = "page_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("audit_runs.id"), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    final_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    redirect_chain: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    h1: Mapped[str | None] = mapped_column(String(512), nullable=True)
    text_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    text_full: Mapped[str | None] = mapped_column(Text, nullable=True)
    noindex: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    load_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    run: Mapped["AuditRun"] = relationship(back_populates="page_snapshots")


class Finding(Base):
    """Guardrail violation or observation produced by a rule."""

    __tablename__ = "findings"
    __table_args__ = (
        Index("ix_findings_run_id", "run_id"),
        Index("ix_findings_rule_id", "rule_id"),
        Index("ix_findings_severity", "severity"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("audit_runs.id"), nullable=False)
    ad_id: Mapped[int | None] = mapped_column(ForeignKey("ads.id"), nullable=True)
    search_term_id: Mapped[int | None] = mapped_column(ForeignKey("search_terms.id"), nullable=True)
    rule_id: Mapped[str] = mapped_column(String(64), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggested_fix: Mapped[str | None] = mapped_column(Text, nullable=True)

    run: Mapped["AuditRun"] = relationship(back_populates="findings")
    ad: Mapped["Ad | None"] = relationship()
    search_term: Mapped["SearchTerm | None"] = relationship()
