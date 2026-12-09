from dataclasses import replace
from datetime import date

import pytest

from seismic_dashboard.data.analytical_sql import DENSITY, SUMMARY
from seismic_dashboard.data.analytics import query_snapshot
from seismic_dashboard.data.connection import connect
from seismic_dashboard.domain.filters import (
    Filters,
    Period,
    month_periods,
    time_buckets,
)


@pytest.fixture
def snapshot(tmp_path):
    with connect() as db:
        db.execute(
            """
            COPY (
                SELECT * FROM (VALUES
                  ('usgs','negative', TIMESTAMP'2025-03-01 00:00:00', 5., 'mw', 'Califórnia %', -3., 30., -118., 'earthquake'),
                  ('usgs','shallow', TIMESTAMP'2025-03-31 23:59:59.999999', 5., 'mw', 'Califórnia', 70., 30., -118., 'earthquake'),
                  ('usgs','middle', TIMESTAMP'2025-03-20', 6., 'mb', 'Outra região', 300., NULL, 10., 'earthquake'),
                  ('emsc','deep', TIMESTAMP'2025-03-15', 6., 'mw', 'Outro local', 301., 50., 20., 'earthquake'),
                  ('usgs','missing', TIMESTAMP'2025-03-16', NULL, NULL, NULL, NULL, 91., 10., 'earthquake'),
                  ('usgs','nan', TIMESTAMP'2025-03-17', 'NaN'::DOUBLE, NULL, NULL, 'Infinity'::DOUBLE, 25., 'Infinity'::DOUBLE, 'earthquake'),
                  ('usgs','explosion', TIMESTAMP'2025-03-19', 6., 'mw', 'Mina', 32., -90., 180., 'mining explosion'),
                  ('usgs','april', TIMESTAMP'2025-04-01', 9., 'mw', 'Califórnia', 59., 30., -118., 'earthquake')
                ) e(fonte,id,evento_em,magnitude,tipo_magnitude,lugar,profundidade_km,latitude,longitude,tipo)
            ) TO ? (FORMAT PARQUET)
        """,
            [str(tmp_path / "eventos.parquet")],
        )
    return tmp_path


@pytest.fixture
def march():
    return Filters(
        (Period.inclusive(date(2025, 3, 1), date(2025, 3, 31)),), ("emsc", "usgs")
    )


def ids(directory, filters):
    return {
        row[0] for row in query_snapshot(directory, filters, "SELECT id FROM filtered")
    }


def test_period_and_nonconsecutive_months():
    start, end = date(2025, 1, 1), date(2025, 12, 31)
    periods = month_periods((1, 3, 4), start, end)
    assert periods == (
        Period(start, date(2025, 2, 1)),
        Period(date(2025, 3, 1), date(2025, 5, 1)),
    )
    assert date(2025, 2, 1) not in time_buckets(periods, "day")
    assert len(time_buckets(periods, "day")) == 92
    assert time_buckets(periods, "week")[0] == date(2024, 12, 30)
    assert Period.inclusive(end, end).end_exclusive == date(2026, 1, 1)


def test_combined_filters_include_last_instant_and_literal_text(snapshot, march):
    filters = replace(
        march,
        catalogs=("usgs",),
        magnitude=(5, 8),
        magnitude_types=("mw",),
        place="CALIFÓRNIA",
    )
    assert ids(snapshot, filters) == {"negative", "shallow"}
    assert ids(snapshot, replace(filters, place="%")) == {"negative"}
    assert not ids(snapshot, replace(filters, place="' OR TRUE --"))
    assert not ids(snapshot, replace(filters, catalogs=()))


@pytest.mark.parametrize(
    ("mode", "depth", "expected"),
    [
        ("shallow", None, {"negative", "shallow"}),
        ("middle", None, {"middle"}),
        ("deep", None, {"deep"}),
        ("custom", (-5.0, -1.0), {"negative"}),
    ],
)
def test_depth_boundaries_and_missing_values(snapshot, march, mode, depth, expected):
    filters = replace(march, depth_mode=mode, depth=depth, include_missing_depth=False)
    assert ids(snapshot, filters) == expected
    assert ids(snapshot, replace(filters, include_missing_depth=True)) == expected | {
        "missing",
        "nan",
    }


def test_type_and_numeric_validity(snapshot, march):
    assert ids(snapshot, replace(march, event_mode="other")) == {"explosion"}
    assert ids(
        snapshot, replace(march, event_mode="custom", event_types=("mining explosion",))
    ) == {"explosion"}
    assert not ids(snapshot, replace(march, event_mode="custom"))
    full = replace(march, event_mode="all")
    summary = query_snapshot(snapshot, full, SUMMARY, ("earthquake",))[0]
    assert summary[:3] == (7, 6, 6)
    assert summary[7:11] == (4, 5, 5, 5)
    cells = query_snapshot(snapshot, full, DENSITY)
    assert sum(cell[2] for cell in cells) == 4
    assert (119, 0, 1) in cells
