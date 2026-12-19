"""File-based implementation of AdDataSource reading JSON and CSV exports."""

import csv
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.data_sources.base import AdDataSource, DataSourceError
from app.schemas import AdIn, GuardrailConfigIn, SearchTermIn


class FileDataSource(AdDataSource):
    """Loads guardrail_config.json, ads.json, and search_terms.csv from a folder."""

    CONFIG_FILENAME = "guardrail_config.json"
    ADS_FILENAME = "ads.json"
    SEARCH_TERMS_FILENAME = "search_terms.csv"

    def _resolve_file(self, advertiser_ref: str, filename: str) -> Path:
        folder = Path(advertiser_ref)
        if not folder.is_dir():
            raise DataSourceError(f"Advertiser data folder not found: {advertiser_ref}")
        path = folder / filename
        if not path.is_file():
            raise DataSourceError(f"Required file not found: {path}")
        return path

    def _read_json(self, path: Path) -> Any:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise DataSourceError(f"Invalid JSON in {path.name}: {exc}") from exc

    def load_config(self, advertiser_ref: str) -> GuardrailConfigIn:
        """Load and validate guardrail_config.json from the advertiser folder."""
        path = self._resolve_file(advertiser_ref, self.CONFIG_FILENAME)
        data = self._read_json(path)
        try:
            return GuardrailConfigIn.model_validate(data)
        except ValidationError as exc:
            raise DataSourceError(f"Invalid {self.CONFIG_FILENAME}: {exc}") from exc

    def load_ads(self, advertiser_ref: str) -> list[AdIn]:
        """Load and validate ads.json from the advertiser folder."""
        path = self._resolve_file(advertiser_ref, self.ADS_FILENAME)
        data = self._read_json(path)
        if not isinstance(data, list):
            raise DataSourceError(f"Invalid {self.ADS_FILENAME}: expected a JSON array")

        ads: list[AdIn] = []
        for index, item in enumerate(data):
            try:
                ads.append(AdIn.model_validate(item))
            except ValidationError as exc:
                raise DataSourceError(
                    f"Invalid ad at index {index} in {self.ADS_FILENAME}: {exc}"
                ) from exc
        return ads

    def load_search_terms(self, advertiser_ref: str) -> list[SearchTermIn]:
        """Load and validate search_terms.csv from the advertiser folder."""
        path = self._resolve_file(advertiser_ref, self.SEARCH_TERMS_FILENAME)
        terms: list[SearchTermIn] = []

        with path.open(mode="r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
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
                    terms.append(SearchTermIn.model_validate(cleaned))
                except ValidationError as exc:
                    raise DataSourceError(
                        f"Invalid search term at row {row_num} in {self.SEARCH_TERMS_FILENAME}: {exc}"
                    ) from exc

        return terms
