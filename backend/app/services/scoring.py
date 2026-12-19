"""Scoring and summary helpers for guardrail audit runs."""

from collections import Counter
from typing import Any

from app.rules.base import Finding

SEVERITY_PENALTIES: dict[str, int] = {
    "critical": 40,
    "high": 20,
    "medium": 10,
    "low": 4,
    "info": 0,
}


def score_ad(findings: list[Finding]) -> float:
    """Compute a 0..100 score for a single ad by subtracting severity penalties."""
    penalty = sum(SEVERITY_PENALTIES.get(f.severity, 0) for f in findings)
    return float(max(0, 100 - penalty))


def label_for_score(score: float) -> str:
    """Map numeric run score to pass, warning, or fail."""
    if score >= 85:
        return "pass"
    if score >= 60:
        return "warning"
    return "fail"


def score_run(ad_ids: list[int], findings: list[Finding]) -> tuple[float, str]:
    """Compute the average ad score and status label for an audit run."""
    if not ad_ids:
        return 100.0, "pass"

    by_ad: dict[int, list[Finding]] = {ad_id: [] for ad_id in ad_ids}
    for finding in findings:
        if finding.ad_id is not None and finding.ad_id in by_ad:
            by_ad[finding.ad_id].append(finding)

    ad_scores = [score_ad(by_ad[ad_id]) for ad_id in ad_ids]
    overall = round(sum(ad_scores) / len(ad_scores), 2)
    return overall, label_for_score(overall)


def build_summary(findings: list[Finding], ads_audited: int) -> dict[str, Any]:
    """Build summary counts by severity, category, and top 5 rule IDs."""
    severity_counts = Counter(f.severity for f in findings)
    category_counts = Counter(f.category for f in findings)
    rule_counts = Counter(f.rule_id for f in findings)

    return {
        "total_findings": len(findings),
        "ads_audited": ads_audited,
        "by_severity": {
            "critical": severity_counts.get("critical", 0),
            "high": severity_counts.get("high", 0),
            "medium": severity_counts.get("medium", 0),
            "low": severity_counts.get("low", 0),
            "info": severity_counts.get("info", 0),
        },
        "by_category": dict(category_counts),
        "top_rules": [
            {"rule_id": rule_id, "count": count}
            for rule_id, count in rule_counts.most_common(5)
        ],
    }
