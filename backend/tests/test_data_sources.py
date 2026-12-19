"""Tests for Pydantic schemas and FileDataSource."""

import json
from pathlib import Path

import pytest

from app.data_sources import DataSourceError, FileDataSource


def _write_valid_dataset(folder: Path) -> None:
    (folder / "guardrail_config.json").write_text(
        json.dumps(
            {
                "advertiser_name": "Acme Health",
                "domain": "acmehealth.example",
                "category": "health",
                "brand_terms": ["Acme Health"],
                "competitor_terms": ["RivalCare"],
                "excluded_url_patterns": ["/expired"],
                "allowed_domains": ["acmehealth.example"],
                "banned_phrases": ["guaranteed cure"],
                "required_disclaimers": {"health": "Consult a physician."},
            }
        ),
        encoding="utf-8",
    )
    (folder / "ads.json").write_text(
        json.dumps(
            [
                {
                    "campaign": "Core Search",
                    "ad_group": "Brand",
                    "headlines": ["Acme Health Care"],
                    "descriptions": ["Trusted wellness support."],
                    "final_url": "https://acmehealth.example/care",
                    "source": "original",
                }
            ]
        ),
        encoding="utf-8",
    )
    (folder / "search_terms.csv").write_text(
        "term,impressions,clicks,matched_ad_index,final_url\n"
        "acme health care,120,15,0,https://acmehealth.example/care\n",
        encoding="utf-8",
    )


def test_file_data_source_loads_valid_files(tmp_path: Path) -> None:
    """Valid JSON and CSV files load and validate cleanly."""
    _write_valid_dataset(tmp_path)
    source = FileDataSource()

    config = source.load_config(str(tmp_path))
    ads = source.load_ads(str(tmp_path))
    terms = source.load_search_terms(str(tmp_path))

    assert config.advertiser_name == "Acme Health"
    assert config.category == "health"
    assert len(ads) == 1
    assert ads[0].source == "original"
    assert len(terms) == 1
    assert terms[0].matched_ad_index == 0


def test_file_data_source_missing_fields_raises(tmp_path: Path) -> None:
    """Missing required fields in config or ads raise DataSourceError."""
    _write_valid_dataset(tmp_path)
    (tmp_path / "guardrail_config.json").write_text(
        json.dumps({"domain": "acmehealth.example"}),
        encoding="utf-8",
    )
    source = FileDataSource()

    with pytest.raises(DataSourceError, match="guardrail_config.json"):
        source.load_config(str(tmp_path))


def test_file_data_source_invalid_json_raises(tmp_path: Path) -> None:
    """Malformed JSON raises DataSourceError."""
    _write_valid_dataset(tmp_path)
    (tmp_path / "ads.json").write_text("{not valid json", encoding="utf-8")
    source = FileDataSource()

    with pytest.raises(DataSourceError, match="Invalid JSON"):
        source.load_ads(str(tmp_path))


def test_file_data_source_bad_csv_row_includes_row_number(tmp_path: Path) -> None:
    """Malformed CSV row raises DataSourceError with the 1-based CSV row number."""
    _write_valid_dataset(tmp_path)
    (tmp_path / "search_terms.csv").write_text(
        "term,impressions,clicks,matched_ad_index,final_url\n"
        "acme health care,120,15,0,https://acmehealth.example/care\n"
        "bad row,not_an_int,5,0,https://acmehealth.example/care\n",
        encoding="utf-8",
    )
    source = FileDataSource()

    with pytest.raises(DataSourceError, match="row 3"):
        source.load_search_terms(str(tmp_path))
