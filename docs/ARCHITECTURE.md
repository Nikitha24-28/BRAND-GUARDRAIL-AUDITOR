# Architecture & Design Decisions

## 1. SQLite First, PostgreSQL-Ready
- **Decision**: Default `DATABASE_URL` to `sqlite:///./brand_guardrail.db` with SQLAlchemy 2.x declarative models.
- **Tradeoff**: Zero-setup local development and fast in-memory SQLite tests (`sqlite:///:memory:`), while keeping `DATABASE_URL` configurable for PostgreSQL in production.

## 2. Plugin-Style Rule Engine
- **Decision**: Each rule subclasses `Rule` (`evaluate(context) -> list[Finding]`) and registers via `@register_rule`.
- **Tradeoff**: Slight boilerplate per rule, but rules are isolated, independently testable, and `AuditService` can catch per-rule exceptions (`RULE-ERROR`) without aborting the run.

## 3. How to Add a New Rule in 5 Steps
1. Create or open a module in `backend/app/rules/` (e.g., `brand_rules.py`).
2. Subclass `Rule` and set `id`, `name`, `category`, `default_severity`, and `description`.
3. Decorate the class with `@register_rule`.
4. Implement `evaluate(self, context: AuditContext) -> list[Finding]` with specific `evidence` and `suggested_fix`.
5. Ensure the module is imported in `backend/app/rules/__init__.py` and add passing/failing `pytest` cases.
