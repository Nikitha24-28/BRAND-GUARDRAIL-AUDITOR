"""Rule registry for automatic discovery of guardrail rules."""

from app.rules.base import Rule

_RULE_REGISTRY: dict[str, type[Rule]] = {}


def register_rule(rule_cls: type[Rule]) -> type[Rule]:
    """Class decorator that registers a Rule subclass by its id."""
    _RULE_REGISTRY[rule_cls.id] = rule_cls
    return rule_cls


def get_all_rules() -> list[Rule]:
    """Instantiate and return all registered rules sorted by rule id."""
    return [_RULE_REGISTRY[rule_id]() for rule_id in sorted(_RULE_REGISTRY)]
