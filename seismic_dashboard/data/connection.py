"""Conexões DuckDB descartáveis com operações de data em UTC."""

from collections.abc import Iterator
from contextlib import contextmanager

import duckdb

from seismic_dashboard.data.manifest import SnapshotError


@contextmanager
def connect() -> Iterator[duckdb.DuckDBPyConnection]:
    try:
        with duckdb.connect(
            ":memory:", config={"autoinstall_known_extensions": "false"}
        ) as db:
            db.execute("SET TimeZone = 'UTC'")
            yield db
    except duckdb.Error as exc:
        raise SnapshotError("Falha ao ler o snapshot com DuckDB.") from exc
