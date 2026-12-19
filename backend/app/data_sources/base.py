"""Abstract data source interface for loading advertiser guardrails, ads, and search terms."""

from abc import ABC, abstractmethod

from app.schemas import AdIn, GuardrailConfigIn, SearchTermIn


class DataSourceError(ValueError):
    """Raised when an ad data source cannot be read or fails validation."""


class AdDataSource(ABC):
    """Abstract interface for loading advertiser data.

    A future ``GoogleAdsApiDataSource`` can implement this same interface
    without changing the rule engine, scoring, or audit pipeline.
    """

    @abstractmethod
    def load_config(self, advertiser_ref: str) -> GuardrailConfigIn:
        """Load and validate guardrail configuration for an advertiser."""

    @abstractmethod
    def load_ads(self, advertiser_ref: str) -> list[AdIn]:
        """Load and validate ad creatives for an advertiser."""

    @abstractmethod
    def load_search_terms(self, advertiser_ref: str) -> list[SearchTermIn]:
        """Load and validate matched search terms for an advertiser."""
