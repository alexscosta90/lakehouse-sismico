import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from seismic_dashboard.data import manifest
from seismic_dashboard.data.connection import connect
from seismic_dashboard.data.manifest import TABLE_SCHEMAS, SnapshotError, load_manifest
from seismic_dashboard.data.reconciliation import (
    GOLD_QUERIES,
    _spark_round,
    reconcile_gold,
)
from seismic_dashboard.data.repository import EARTHQUAKE, validate_snapshot


@pytest.fixture
def manifest_payload(tmp_path):
    payload = {
        "snapshot_id": "snapshot_2025",
        "manifesto_criado_em_utc": "2026-01-01T12:00:00Z",
        "periodo_inicio": "2025-01-01",
        "periodo_fim": "2025-12-31",
        "fontes": ["USGS", "EMSC"],
        "grao_silver": ["fonte", "id"],
        "escopo_analitico": "tipo = 'earthquake'",
        "arquivos": [],
    }
    for table, schema in TABLE_SCHEMAS.items():
        name = f"{table}.parquet"
        (tmp_path / name).touch()
        payload["arquivos"].append(
            {
                "nome": name,
                "total_linhas": 0,
                "schema": {
                    "fields": [{"name": name, "type": kind} for name, kind in schema]
                },
            }
        )
    (tmp_path / "manifest.json").write_text(json.dumps(payload), encoding="utf-8")
    return payload


def test_load_manifest(tmp_path, manifest_payload):
    loaded = load_manifest(tmp_path)
    assert loaded.snapshot_id == manifest_payload["snapshot_id"]
    assert loaded.created_at_utc == datetime(2026, 1, 1, 12, tzinfo=UTC)
    assert set(loaded.sources) == {"usgs", "emsc"}
    assert loaded.row_counts == dict.fromkeys(TABLE_SCHEMAS, 0)


@pytest.mark.parametrize(
    "name", ["manifest.json", *(f"{table}.parquet" for table in TABLE_SCHEMAS)]
)
def test_missing_snapshot_file(tmp_path, manifest_payload, name):
    (tmp_path / name).unlink()
    with pytest.raises(SnapshotError, match="Arquivos ausentes") as error:
        validate_snapshot(tmp_path)
    assert name in str(error.value)


def test_invalid_manifest_schema(tmp_path, manifest_payload):
    manifest_payload["arquivos"][0]["schema"]["fields"][0]["type"] = "long"
    (tmp_path / "manifest.json").write_text(
        json.dumps(manifest_payload), encoding="utf-8"
    )
    with pytest.raises(SnapshotError, match="schema declarado"):
        load_manifest(tmp_path)


def test_invalid_manifest_json(tmp_path, manifest_payload):
    (tmp_path / "manifest.json").write_text("{", encoding="utf-8")
    with pytest.raises(SnapshotError, match="manifest.json está ilegível"):
        load_manifest(tmp_path)


def test_unreadable_parquet(tmp_path, manifest_payload):
    with pytest.raises(SnapshotError, match="Falha ao ler eventos.parquet"):
        validate_snapshot(tmp_path)


def test_physical_schema_is_checked(tmp_path, manifest_payload):
    path = tmp_path / "eventos.parquet"
    with connect() as db:
        db.execute("COPY (SELECT 42 AS fonte) TO ? (FORMAT PARQUET)", [str(path)])
    with pytest.raises(
        SnapshotError, match="Schema Parquet incompatível em eventos.parquet"
    ):
        validate_snapshot(tmp_path)


def test_reconciliation_detects_group_changes_with_same_total():
    with connect() as db:
        assert db.execute("SELECT current_setting('TimeZone')").fetchall() == [("UTC",)]
        db.execute("""
            CREATE TABLE eventos AS
            SELECT * FROM (VALUES
                ('usgs', 'a', TIMESTAMP '2025-01-01', 3.2, -1.0, 'Um, Teste', 'earthquake'),
                ('usgs', 'b', TIMESTAMP '2025-02-01', 4.3, 5.0, 'Teste', 'earthquake'),
                ('usgs', 'c', TIMESTAMP '2025-02-01', 5.1, 1.0, 'Teste', 'explosion')
            ) AS e(fonte, id, evento_em, magnitude, profundidade_km, lugar, tipo)
        """)
        for table, sql in GOLD_QUERIES.items():
            db.execute(
                f"""
                CREATE TABLE {table} AS
                WITH terremotos AS (SELECT * FROM eventos WHERE tipo = ?)
                SELECT * FROM ({sql})
                """,
                [EARTHQUAKE],
            )
        before = reconcile_gold(db, EARTHQUAKE)
        assert all(
            result.records == 2 and result.missing_rows == 0 for result in before
        )

        db.execute(
            """
            UPDATE terremotos_por_mes SET terremotos = CASE WHEN month(mes) = ? THEN 2 ELSE 0 END
        """,
            [1],
        )
        monthly, *_ = reconcile_gold(db, EARTHQUAKE)
        assert (monthly.records, monthly.missing_rows, monthly.extra_rows) == (2, 2, 2)
        assert {row["terremotos"] for row in monthly.observed_examples} == {0, 2}


def test_spark_rounding_keeps_both_regional_double_boundaries():
    with connect() as db:
        actual = db.execute(f"""
            SELECT round(value, 2), {_spark_round("value")}
            FROM (VALUES (21.474999999999998::DOUBLE), (9.075::DOUBLE), (-9.075::DOUBLE)) t(value)
        """).fetchall()
    assert actual == [(21.48, 21.47), (9.07, 9.08), (-9.07, -9.08)]


def test_streamlit_handles_missing_snapshot(tmp_path, monkeypatch):
    monkeypatch.setattr(manifest, "DEFAULT_SNAPSHOT", tmp_path)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[2] / "app.py")).run(
        timeout=15
    )
    assert not app.exception
    assert "conjunto de 2025 está disponível" in app.error[0].value
    assert not app.metric
