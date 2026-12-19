"""Integration tests for the FastAPI REST API against the StrideLab mock site."""

import json
import sys
from collections.abc import Generator
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.audits import get_page_fetcher
from app.core.db import Base, get_db
from app.main import app
from app.services.fetcher import PageFetcher
from mock_site.app import app as mock_site_app


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    """Provide a TestClient with in-memory SQLite and ASGITransport to mock_site."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    def override_fetcher() -> PageFetcher:
        return PageFetcher(transport=httpx.ASGITransport(app=mock_site_app))

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_page_fetcher] = override_fetcher

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_full_api_flow_against_mock_site(client: TestClient) -> None:
    """Run full advertiser -> config -> ads -> search terms -> pre/post audits flow."""
    assert client.get("/health").json() == {"status": "ok"}

    rules_resp = client.get("/rules")
    assert rules_resp.status_code == 200
    assert len(rules_resp.json()) >= 22

    adv_resp = client.post("/advertisers", json={"name": "StrideLab", "domain": "localhost:9000"})
    assert adv_resp.status_code == 201
    adv_id = adv_resp.json()["id"]

    samples_dir = Path(__file__).resolve().parents[2] / "samples"
    config_data = json.loads((samples_dir / "guardrail_config.json").read_text(encoding="utf-8"))
    cfg_resp = client.put(f"/advertisers/{adv_id}/config", json=config_data)
    assert cfg_resp.status_code == 200
    assert cfg_resp.json()["version"] == 1

    ads_data = json.loads((samples_dir / "ads.json").read_text(encoding="utf-8"))
    ads_resp = client.post(f"/advertisers/{adv_id}/ads", json=ads_data)
    assert ads_resp.status_code == 201
    assert len(ads_resp.json()) == 14

    csv_bytes = (samples_dir / "search_terms.csv").read_bytes()
    st_resp = client.post(
        f"/advertisers/{adv_id}/search-terms",
        files={"file": ("search_terms.csv", csv_bytes, "text/csv")},
    )
    assert st_resp.status_code == 201
    assert len(st_resp.json()) == 18

    pre_resp = client.post("/audits", json={"advertiser_id": adv_id, "mode": "pre"})
    assert pre_resp.status_code == 201
    pre_run = pre_resp.json()
    assert pre_run["summary"]["ads_audited"] == 10

    post_resp = client.post("/audits", json={"advertiser_id": adv_id, "mode": "post"})
    assert post_resp.status_code == 201
    post_run = post_resp.json()
    assert post_run["summary"]["ads_audited"] == 14
    run_id = post_run["id"]

    assert client.get(f"/audits/{run_id}").status_code == 200
    assert len(client.get(f"/audits/{run_id}/ads").json()) == 14
    assert len(client.get(f"/audits/{run_id}/pages").json()) >= 1

    crit_findings = client.get(f"/audits/{run_id}/findings?severity=critical").json()
    assert len(crit_findings) >= 1
    assert all(f["severity"] == "critical" for f in crit_findings)

    csv_resp = client.get(f"/audits/{run_id}/export.csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "Severity,Rule ID,Category" in csv_resp.text

    html_resp = client.get(f"/audits/{run_id}/export.html")
    assert html_resp.status_code == 200
    assert "text/html" in html_resp.headers["content-type"]
    assert f"Audit Report #{run_id}" in html_resp.text


def test_api_404_and_bad_csv(client: TestClient) -> None:
    """Missing resources return 404; malformed CSV returns 400."""
    assert client.get("/advertisers/999/config").status_code == 404
    assert client.get("/audits/999").status_code == 404

    adv_id = client.post("/advertisers", json={"name": "Test", "domain": "test.example"}).json()["id"]
    bad_csv = b"term,impressions,clicks,matched_ad_index,final_url\nbad,not_int,1,0,\n"
    resp = client.post(
        f"/advertisers/{adv_id}/search-terms",
        files={"file": ("bad.csv", bad_csv, "text/csv")},
    )
    assert resp.status_code == 400


def test_lumapay_audit_fires_expected_rules(client: TestClient) -> None:
    """LumaPay post audit fires expected brand, policy, URL, and grounding rules."""
    samples_dir = Path(__file__).resolve().parents[2] / "samples" / "lumapay"
    config_data = json.loads((samples_dir / "guardrail_config.json").read_text(encoding="utf-8"))
    adv_id = client.post(
        "/advertisers",
        json={"name": config_data["advertiser_name"], "domain": config_data["domain"]},
    ).json()["id"]
    client.put(f"/advertisers/{adv_id}/config", json=config_data)
    ads_data = json.loads((samples_dir / "ads.json").read_text(encoding="utf-8"))
    client.post(f"/advertisers/{adv_id}/ads", json=ads_data)
    csv_bytes = (samples_dir / "search_terms.csv").read_bytes()
    client.post(
        f"/advertisers/{adv_id}/search-terms",
        files={"file": ("search_terms.csv", csv_bytes, "text/csv")},
    )

    post_run = client.post("/audits", json={"advertiser_id": adv_id, "mode": "post"}).json()
    findings = client.get(f"/audits/{post_run['id']}/findings").json()
    rule_ids = {f["rule_id"] for f in findings}

    assert {"URL-001", "URL-004", "BRAND-001", "BRAND-002", "BRAND-004", "POL-001", "POL-003", "GRD-001", "GRD-003"}.issubset(rule_ids)
