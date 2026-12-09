"""Cache de sessão e contexto tipado usado pela navegação."""

from dataclasses import dataclass
from pathlib import Path

import streamlit as st

from seismic_dashboard.data import analytical_sql as sql
from seismic_dashboard.data.analytics import query_snapshot
from seismic_dashboard.data.manifest import TABLE_SCHEMAS, SnapshotError
from seismic_dashboard.data.repository import (
    EARTHQUAKE,
    SnapshotReport,
    validate_snapshot,
)
from seismic_dashboard.domain.filters import Filters

ACTIVE_ANALYSIS = "seismic-active-analysis"


@dataclass(frozen=True)
class Profile:
    magnitude_min: float | None
    magnitude_max: float | None
    depth_min: float | None
    depth_max: float | None
    types: list[str] | None
    magnitude_types: list[str] | None


@dataclass(frozen=True)
class Summary:
    records: int
    earthquakes: int
    maximum: float | None
    mean: float | None
    median_depth: float | None
    m5: int
    months: int
    mappable: int
    scatter_count: int
    valid_magnitude: int
    valid_depth: int
    negative_depth: int


@st.cache_data(show_spinner=False, max_entries=4)
def _validated(directory: Path, revision: tuple) -> SnapshotReport:
    return validate_snapshot(directory)


@st.cache_data(show_spinner=False, max_entries=128)
def _cached_rows(
    directory: Path,
    snapshot_key: tuple,
    filters: Filters | None,
    query: str,
    parameters: tuple,
) -> list[tuple]:
    return query_snapshot(directory, filters, query, parameters)


def open_snapshot(directory: Path) -> tuple[SnapshotReport, tuple]:
    names = ("manifest.json", *(f"{table}.parquet" for table in TABLE_SCHEMAS))
    try:
        stats = [(directory / name).stat() for name in names]
        signatures = tuple((file.st_size, file.st_mtime_ns) for file in stats)
    except OSError:
        # Preserve the manifest's existing diagnostic listing the missing files.
        validate_snapshot(directory)
        raise SnapshotError("Falha ao identificar os arquivos do snapshot.") from None
    report = _validated(directory, signatures)
    return report, (
        report.manifest.snapshot_id,
        report.manifest.created_at_utc,
        signatures,
    )


def snapshot_profile(directory: Path, key: tuple) -> Profile:
    return Profile(*_cached_rows(directory, key, None, sql.PROFILE, ())[0])


@dataclass(frozen=True)
class Analysis:
    directory: Path
    snapshot_key: tuple
    report: SnapshotReport
    filters: Filters

    def rows(self, query: str, *parameters) -> list[tuple]:
        return _cached_rows(
            self.directory, self.snapshot_key, self.filters, query, parameters
        )

    def summary(self) -> Summary:
        return Summary(*self.rows(sql.SUMMARY, EARTHQUAKE)[0])
