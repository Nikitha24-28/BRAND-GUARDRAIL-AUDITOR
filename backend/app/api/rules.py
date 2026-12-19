"""Rule metadata endpoint."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.rules import get_all_rules

router = APIRouter(prefix="/rules", tags=["rules"])


class RuleOut(BaseModel):
    """Public metadata for a registered guardrail rule."""

    id: str
    name: str
    category: str
    severity: str
    description: str


@router.get("", response_model=list[RuleOut])
def list_rules() -> list[RuleOut]:
    """Return all registered guardrail rules."""
    return [
        RuleOut(
            id=rule.id,
            name=rule.name,
            category=rule.category,
            severity=rule.default_severity,
            description=rule.description,
        )
        for rule in get_all_rules()
    ]
