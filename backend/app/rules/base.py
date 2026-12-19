"""Base classes for guardrail audit rules, contexts, and findings."""

from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel, Field

from app.core.settings import Settings
from app.schemas import AdIn, GuardrailConfigIn, SearchTermIn
from app.services.fetcher import PageSnapshot

Severity = Literal["info", "low", "medium", "high", "critical"]


class Finding(BaseModel):
    """Single guardrail violation or observation produced by a rule."""

    rule_id: str
    category: str
    severity: Severity
    message: str
    evidence: str
    suggested_fix: str
    ad_id: int | None = None
    search_term_id: int | None = None


class AuditContext(BaseModel):
    """Input context passed to each rule during evaluation."""

    ad: AdIn | None = None
    page_snapshot: PageSnapshot | None = None
    config: GuardrailConfigIn
    search_term: SearchTermIn | None = None
    settings: Settings = Field(default_factory=Settings)
    mode: Literal["pre", "post"] = "post"
    ad_id: int | None = None
    search_term_id: int | None = None


class Rule(ABC):
    """Abstract base class for all guardrail audit rules."""

    id: str
    name: str
    category: str
    default_severity: Severity
    description: str

    @abstractmethod
    def evaluate(self, context: AuditContext) -> list[Finding]:
        """Evaluate the given AuditContext and return any findings."""
