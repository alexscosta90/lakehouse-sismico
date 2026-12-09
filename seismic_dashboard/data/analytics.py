"""Execução das consultas analíticas e geração interna de CSV."""

import csv
from io import StringIO
from pathlib import Path

from seismic_dashboard.data.analytical_sql import (
    EVENT_COLUMNS,
    EVENT_PROJECTION,
    record_order,
)
from seismic_dashboard.data.connection import connect
from seismic_dashboard.data.filter_sql import compile_filters
from seismic_dashboard.domain.filters import Filters


def _statement(
    directory: Path, filters: Filters | None, sql: str, parameters: tuple
) -> tuple[str, list]:
    predicate, values = (
        compile_filters(filters) if filters is not None else ("TRUE", [])
    )
    query = f"WITH filtered AS (SELECT * FROM read_parquet(?) WHERE {predicate}) {sql}"
    return query, [str(directory / "eventos.parquet"), *values, *parameters]


def query_snapshot(
    directory: Path, filters: Filters | None, sql: str, parameters: tuple = ()
) -> list[tuple]:
    query, values = _statement(directory, filters, sql, parameters)
    with connect() as db:
        return db.execute(query, values).fetchall()


def build_filtered_csv(directory: Path, filters: Filters) -> str:
    """Geração interna. A interface não disponibiliza download de registros."""
    sql = (
        f"SELECT {EVENT_PROJECTION} FROM filtered ORDER BY {record_order('date', True)}"
    )
    query, values = _statement(directory, filters, sql, ())
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(EVENT_COLUMNS)
    with connect() as db:
        result = db.execute(query, values)
        while rows := result.fetchmany(4096):
            writer.writerows(rows)
    return output.getvalue()
