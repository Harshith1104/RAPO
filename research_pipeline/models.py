from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "free-nse-bars-v1"
MANIFEST_VERSION = "free-nse-manifest-v1"


class DataFrequency(StrEnum):
    DAILY = "1d"
    MINUTE = "1m"


class QualityStatus(StrEnum):
    QUALIFIED = "QUALIFIED"
    PARTIAL = "PARTIAL"
    REJECTED = "REJECTED"


class SourceStatus(StrEnum):
    DOWNLOADED = "Downloaded successfully"
    AVAILABLE = "Available but not downloaded"
    AUTH_REQUIRED = "Authentication required"
    PERMISSION_UNCLEAR = "Permission unclear"
    UNAVAILABLE = "Unavailable"
    FAILED = "Failed validation"


@dataclass(frozen=True)
class SourceRecord:
    source_id: str
    url: str
    status: SourceStatus
    license: str | None
    permission: str
    frequency: str | None = None
    published_size_bytes: int | None = None
    revision: str | None = None
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["status"] = self.status.value
        return value


@dataclass
class QualityMetrics:
    source_id: str
    symbol: str
    frequency: str
    first_date: str | None
    last_date: str | None
    observation_count: int
    valid_observation_count: int
    expected_session_count: int
    missing_session_count: int
    missing_percentage: float
    duplicate_timestamps: int
    weekend_observations: int
    invalid_prices: int
    invalid_volumes: int
    ohlc_inconsistencies: int
    extreme_jumps: int
    corporate_action_candidates: int
    adjustment_events: int
    status: QualityStatus
    reasons: list[str] = field(default_factory=list)
    sha256: str | None = None
    raw_path: str | None = None
    normalized_path: str | None = None
    size_bytes: int = 0
    timezone: str | None = None
    adjustment_convention: str = "unknown"
    special_session_observations: int = 0
    exchange: str = "NSE"
    instrument_type: str = "equity"
    trading_series: str | None = "EQ"
    excluded_observation_count: int = 0
    non_session_observations: int = 0
    qualified_start: str | None = None
    qualified_end: str | None = None
    qualified_observation_count: int = 0
    qualified_missing_percentage: float | None = None
    source_status: str | None = None
    license: str | None = None
    research_permission: str | None = None

    def to_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["status"] = self.status.value
        return value


@dataclass(frozen=True)
class DownloadSpec:
    source_id: str
    url: str
    destination: Path
    expected_size: int | None = None
    expected_sha256: str | None = None


@dataclass(frozen=True)
class DownloadResult:
    destination: str
    size_bytes: int
    sha256: str
    resumed: bool
    duplicate: bool
