from datetime import date

import pytest

from seismic_dashboard.data.connection import connect
from seismic_dashboard.data.filter_sql import compile_filters
from seismic_dashboard.domain.filters import Filters, GeographicBounds, Period
from seismic_dashboard.domain.radar import (
    AREAS,
    initial_view,
    intersect_month,
    next_playback_month,
)


def test_month_selection_intersects_custom_and_disjoint_periods():
    periods = (
        Period(date(2025, 1, 25), date(2025, 2, 8)),
        Period(date(2025, 2, 20), date(2025, 3, 1)),
        Period(date(2025, 4, 1), date(2025, 4, 25)),
    )

    assert intersect_month(periods, date(2025, 2, 1)) == (
        Period(date(2025, 2, 1), date(2025, 2, 8)),
        Period(date(2025, 2, 20), date(2025, 3, 1)),
    )
    assert intersect_month(periods, date(2025, 3, 1)) == ()


def test_pacific_bounds_cross_the_antimeridian_and_center_in_the_pacific():
    bounds = AREAS["Oceano Pacífico"]

    assert bounds.crosses_antimeridian
    assert bounds.longitude_span == 172
    assert initial_view(bounds)[0] == -154


def test_playback_uses_only_eligible_months_and_stops_at_the_end():
    january, march = date(2025, 1, 1), date(2025, 3, 1)
    months = (january, march)
    assert next_playback_month(months, None) == january
    assert next_playback_month(months, january) == march
    assert next_playback_month(months, march) is None
    assert next_playback_month((), None) is None


@pytest.mark.parametrize(
    "coordinates",
    [(0, 0, -5, 5), (180, -180, -5, 5), (-5, 5, 20, -20), (float("nan"), 5, -5, 5)],
)
def test_invalid_geographic_bounds_raise(coordinates):
    with pytest.raises(ValueError):
        GeographicBounds(*coordinates)


def test_coordinates_and_catalog_region_are_applied_in_the_shared_query():
    filters = Filters(
        periods=(Period(date(2025, 1, 1), date(2026, 1, 1)),),
        catalogs=("usgs",),
        bounds=GeographicBounds(150, -150, -40, 40),
        region="PACIFIC OCEAN",
    )
    predicate, parameters = compile_filters(filters)

    with connect() as db:
        rows = db.execute(
            f"""
            SELECT id FROM (
                VALUES
                  ('west', 'usgs', DATE '2025-03-01', 'earthquake',  170.0, 10.0, 'Near a buoy, Pacific Ocean'),
                  ('east', 'usgs', DATE '2025-03-01', 'earthquake', -170.0, 10.0, ' Pacific Ocean '),
                  ('between', 'usgs', DATE '2025-03-01', 'earthquake', 0.0, 10.0, 'Pacific Ocean'),
                  ('outside', 'usgs', DATE '2025-03-01', 'earthquake',  190.0, 10.0, 'Pacific Ocean'),
                  ('north', 'usgs', DATE '2025-03-01', 'earthquake',  180.0, 45.0, 'Pacific Ocean'),
                  ('unlabeled', 'usgs', DATE '2025-03-01', 'earthquake', -180.0, 10.0, NULL),
                  ('catalog', 'emsc', DATE '2025-03-01', 'earthquake', -180.0, 10.0, 'Pacific Ocean')
            ) AS events(id, fonte, evento_em, tipo, longitude, latitude, lugar)
            WHERE {predicate} ORDER BY id
            """,
            parameters,
        ).fetchall()

    assert rows == [("east",), ("west",)]
