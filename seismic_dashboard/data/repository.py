"""Consultas ao snapshot e relatório de integridade dos dados."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

from duckdb import DuckDBPyConnection, Error

from seismic_dashboard.data.connection import connect
from seismic_dashboard.data.manifest import (
    DEFAULT_SNAPSHOT,
    TABLE_SCHEMAS,
    SnapshotError,
    SnapshotManifest,
    load_manifest,
)
from seismic_dashboard.data.reconciliation import GoldValidation, reconcile_gold

EARTHQUAKE = "earthquake"
DUCKDB_TYPES = {
    "string": "VARCHAR",
    "timestamp": "TIMESTAMP",
    "double": "DOUBLE",
    "date": "DATE",
    "long": "BIGINT",
    "decimal(27,2)": "DECIMAL(27,2)",
}


@dataclass(frozen=True)
class SilverValidation:
    records: int
    earthquakes: int
    first_event: datetime | None
    last_event: datetime | None
    minimum_magnitude: float | None
    maximum_magnitude: float | None
    null_coordinates: int
    invalid_coordinates: int
    negative_depths: int
    null_depths: int
    nonfinite_depths: int
    negative_magnitudes: int
    null_magnitudes: int
    nonfinite_magnitudes: int
    invalid_keys: int
    duplicate_keys: int
    null_dates: int
    dates_outside_period: int


@dataclass(frozen=True)
class SourceCounts:
    source: str
    records: int
    earthquakes: int


@dataclass(frozen=True)
class MonthlyCounts:
    source: str
    month: date
    records: int
    earthquakes: int


@dataclass(frozen=True)
class SnapshotReport:
    manifest: SnapshotManifest
    silver: SilverValidation
    by_source: tuple[SourceCounts, ...]
    by_month: tuple[MonthlyCounts, ...]
    gold: tuple[GoldValidation, ...]
    silver_issues: tuple[str, ...]
    gold_issues: tuple[str, ...]


def _register_parquet(db: DuckDBPyConnection, directory: Path) -> None:
    for table, schema in TABLE_SCHEMAS.items():
        path = directory / f"{table}.parquet"
        try:
            db.read_parquet(str(path)).create_view(table)
            # Identifiers come exclusively from TABLE_SCHEMAS, never from the manifest.
            physical = db.execute(f"DESCRIBE {table}").fetchall()
        except Error as exc:
            raise SnapshotError(f"Falha ao ler {path.name} como Parquet.") from exc
        actual = tuple((column[0], column[1]) for column in physical)
        expected = tuple((name, DUCKDB_TYPES[kind]) for name, kind in schema)
        if actual != expected:
            raise SnapshotError(
                f"Schema Parquet incompatível em {path.name}. Esperado {expected}, obtido {actual}."
            )


def _silver_validation(
    db: DuckDBPyConnection, manifest: SnapshotManifest
) -> SilverValidation:
    records, earthquakes, first, last, *quality = db.execute(
        """
        SELECT count(*), count(*) FILTER (WHERE tipo = ?), min(evento_em), max(evento_em),
               min(magnitude) FILTER (WHERE isfinite(magnitude)),
               max(magnitude) FILTER (WHERE isfinite(magnitude)),
               count(*) FILTER (WHERE latitude IS NULL OR longitude IS NULL),
               count(*) FILTER (
                   WHERE NOT isfinite(latitude) OR latitude NOT BETWEEN -90 AND 90
                      OR NOT isfinite(longitude) OR longitude NOT BETWEEN -180 AND 180
               ),
               count(*) FILTER (WHERE isfinite(profundidade_km) AND profundidade_km < 0),
               count(*) FILTER (WHERE profundidade_km IS NULL),
               count(*) FILTER (WHERE NOT isfinite(profundidade_km)),
               count(*) FILTER (WHERE isfinite(magnitude) AND magnitude < 0),
               count(*) FILTER (WHERE magnitude IS NULL),
               count(*) FILTER (WHERE NOT isfinite(magnitude)),
               count(*) FILTER (
                   WHERE fonte IS NULL OR trim(fonte) = '' OR id IS NULL OR trim(id) = ''
               ),
               (SELECT count(*) FROM (
                    SELECT fonte, id FROM eventos GROUP BY fonte, id HAVING count(*) > 1
               )),
               count(*) FILTER (WHERE evento_em IS NULL),
               count(*) FILTER (WHERE evento_em::DATE NOT BETWEEN ? AND ?)
        FROM eventos
        """,
        [EARTHQUAKE, manifest.period_start, manifest.period_end],
    ).fetchall()[0]

    # Parquet exposes a timezone-naive TIMESTAMP whose wall time the export defines as UTC.
    return SilverValidation(
        records,
        earthquakes,
        first.replace(tzinfo=UTC) if first is not None else None,
        last.replace(tzinfo=UTC) if last is not None else None,
        *quality,
    )


def validate_snapshot(directory: Path = DEFAULT_SNAPSHOT) -> SnapshotReport:
    """Read the snapshot and report discrepancies before showing its indicators."""
    manifest = load_manifest(directory)
    with connect() as db:
        _register_parquet(db, directory)
        silver = _silver_validation(db, manifest)
        by_source = tuple(
            SourceCounts(*row)
            for row in db.execute(
                """
                SELECT coalesce(fonte, ''), count(*), count(*) FILTER (WHERE tipo = ?)
                FROM eventos GROUP BY fonte ORDER BY fonte
                """,
                [EARTHQUAKE],
            ).fetchall()
        )
        by_month = tuple(
            MonthlyCounts(*row)
            for row in db.execute(
                """
                SELECT coalesce(fonte, ''), date_trunc('month', evento_em)::DATE AS mes,
                       count(*), count(*) FILTER (WHERE tipo = ?)
                FROM eventos WHERE evento_em IS NOT NULL
                GROUP BY fonte, mes ORDER BY fonte, mes
                """,
                [EARTHQUAKE],
            ).fetchall()
        )
        aggregates_defined = not (
            silver.nonfinite_magnitudes or silver.nonfinite_depths
        )
        gold = reconcile_gold(db, EARTHQUAKE) if aggregates_defined else ()

    silver_issues = []
    if not aggregates_defined:
        silver_issues.append("A Silver contém magnitudes ou profundidades não finitas.")
    if silver.records != manifest.row_counts["eventos"]:
        silver_issues.append(
            f"A Silver tem {silver.records} linhas. O manifesto declara {manifest.row_counts['eventos']}."
        )
    if silver.invalid_keys or silver.duplicate_keys:
        silver_issues.append(
            f"A Silver contém {silver.invalid_keys} chaves inválidas e {silver.duplicate_keys} chaves repetidas."
        )
    if silver.null_dates or silver.dates_outside_period:
        silver_issues.append(
            f"A Silver contém {silver.null_dates} datas ausentes e {silver.dates_outside_period} fora de 2025."
        )
    if {source.source for source in by_source} != set(manifest.sources):
        silver_issues.append(
            "Os catálogos da Silver divergem dos declarados no manifesto."
        )
    expected_months = {
        date(manifest.period_start.year, month, 1) for month in range(1, 13)
    }
    for source in manifest.sources:
        months = {
            row.month
            for row in by_month
            if row.source == source and row.earthquakes > 0
        }
        if months != expected_months:
            silver_issues.append(
                f"A cobertura mensal de earthquake em {source.upper()} diverge de 2025."
            )

    gold_issues = []
    if not aggregates_defined:
        gold_issues.append(
            "A conciliação da Gold requer validar os valores não finitos da Silver."
        )
    for result in gold:
        declared = manifest.row_counts[result.table]
        if result.rows != declared:
            gold_issues.append(
                f"{result.table} tem {result.rows} linhas. O manifesto declara {declared}."
            )
        if result.records != silver.earthquakes:
            gold_issues.append(
                f"{result.table} soma {result.records} registros. A Silver soma {silver.earthquakes} earthquake."
            )
        if result.missing_rows or result.extra_rows:
            gold_issues.append(
                f"{result.table} tem {result.missing_rows} linhas esperadas ausentes "
                f"e {result.extra_rows} linhas extras ou divergentes."
            )
    return SnapshotReport(
        manifest,
        silver,
        by_source,
        by_month,
        gold,
        tuple(silver_issues),
        tuple(gold_issues),
    )
