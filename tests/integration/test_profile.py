import json
from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from seismic_dashboard.components.analysis_charts import SCATTER_LIMIT
from seismic_dashboard.components.analysis_context import ACTIVE_ANALYSIS
from seismic_dashboard.data.analytical_sql import MAGNITUDE_HISTOGRAM
from seismic_dashboard.data.manifest import DEFAULT_SNAPSHOT
from seismic_dashboard.data.profile_sql import MAGNITUDE_DEPTH_DENSITY

pytestmark = pytest.mark.integration


@pytest.fixture
def app():
    if not DEFAULT_SNAPSHOT.is_dir():
        pytest.skip("Snapshot local ausente.")
    page = Path(__file__).resolve().parents[2] / "seismic_dashboard/pages/magnitudes.py"
    return AppTest.from_string(
        f"""
from datetime import date
import runpy
import streamlit as st
from seismic_dashboard.components.analysis_context import ACTIVE_ANALYSIS, Analysis, open_snapshot
from seismic_dashboard.data.manifest import DEFAULT_SNAPSHOT
from seismic_dashboard.domain.filters import Filters, Period

report, key = open_snapshot(DEFAULT_SNAPSHOT)
filters = Filters((Period.inclusive(date(2025, 3, 1), date(2025, 3, 31)),), ('emsc', 'usgs'))
st.session_state[ACTIVE_ANALYSIS] = Analysis(DEFAULT_SNAPSHOT, key, report, filters)
runpy.run_path({str(page)!r})
        """,
        default_timeout=20,
    ).run()


def _figures(app):
    return [json.loads(chart.proto.spec) for chart in app.get("plotly_chart")]


def test_profile_switches_modes_without_changing_filtered_population(app):
    assert not app.exception
    assert app.header[0].value == "Perfil dos terremotos"
    analysis = app.session_state[ACTIVE_ANALYSIS]
    assert analysis.filters.periods[0].start == date(2025, 3, 1)
    summary = analysis.summary()
    histogram, scatter = _figures(app)
    assert (
        sum(
            value
            for series in histogram["data"]
            for value in series["y"]
            if value is not None
        )
        == summary.valid_magnitude
    )
    assert sum(len(series["x"]) for series in scatter["data"]) == min(
        SCATTER_LIMIT, summary.scatter_count
    )
    assert scatter["layout"]["yaxis"]["autorange"] == "reversed"

    app.segmented_control(key="profile-magnitude-measure").set_value("Percentual")
    app.segmented_control(key="profile-scatter-mode").set_value("Densidade")
    app.select_slider(key="profile-wave-magnitude").set_value(7.5)
    app.run()

    assert not app.exception
    assert app.select_slider(key="profile-wave-magnitude").value == 7.5
    histogram, density = _figures(app)
    assert all(
        sum(value for value in series["y"] if value is not None) == pytest.approx(100)
        for series in histogram["data"]
    )
    assert density["data"][0]["type"] == "heatmap"
    assert density["layout"]["yaxis"]["autorange"] == "reversed"
    assert (
        sum(row[2] for row in analysis.rows(MAGNITUDE_DEPTH_DENSITY))
        == summary.scatter_count
    )


def test_magnitude_modes_match_between_pages_and_keep_global_filters():
    if not DEFAULT_SNAPSHOT.is_dir():
        pytest.skip("Snapshot local ausente.")
    root = Path(__file__).resolve().parents[2]
    app = AppTest.from_file(str(root / "app.py"), default_timeout=20).run()
    app.selectbox(key="seismic-filter-period").set_value("months").run()
    app.multiselect(key="seismic-filter-months").set_value([3]).run()
    analysis = app.session_state[ACTIVE_ANALYSIS]
    rows = analysis.rows(MAGNITUDE_HISTOGRAM)
    assert any(count == 1 for _, _, count, _ in rows)
    starts = [int(start * 2) for _, start, _, _ in rows]
    centers = [index / 2 + 0.25 for index in range(min(starts), max(starts) + 1)]

    expected = {}
    for page, key, position in (
        ("magnitudes", "profile-magnitude", 0),
        ("catalogs", "catalogs-magnitude", 1),
    ):
        app.switch_page(f"seismic_dashboard/pages/{page}.py").run()
        measure = app.segmented_control(key=f"{key}-measure")
        scale = app.segmented_control(key=f"{key}-scale")
        assert (measure.value, scale.value) == ("Quantidade", "Logarítmica")
        for unit, axis in (
            ("Quantidade", "Logarítmica"),
            ("Quantidade", "Linear"),
            ("Percentual", "Linear"),
            ("Percentual", "Logarítmica"),
        ):
            app.segmented_control(key=f"{key}-measure").set_value(unit)
            app.segmented_control(key=f"{key}-scale").set_value(axis).run()
            assert not app.exception and not app.error
            assert app.session_state[ACTIVE_ANALYSIS].filters == analysis.filters
            histogram = _figures(app)[position]
            assert histogram["layout"]["xaxis"]["tickvals"] == centers
            yaxis = histogram["layout"]["yaxis"]
            assert yaxis["type"] == ("log" if axis == "Logarítmica" else "linear")
            if axis == "Logarítmica":
                assert yaxis["range"][0] < 0
            for trace in histogram["data"]:
                bins = [row for row in rows if row[0].upper() == trace["name"]]
                assert [value for value in trace["y"] if value is not None] == [
                    row[2 if unit == "Quantidade" else 3] for row in bins
                ]
                assert trace["x"] == centers
                details = [item for item in trace["customdata"] if item is not None]
                assert [label for label in trace["text"] if label] == [
                    item[2 if unit == "Percentual" else 1] for item in details
                ]
                assert all(
                    (value is None) == (label == "")
                    for value, label in zip(trace["y"], trace["text"], strict=True)
                )
                assert [int(item[1].replace(".", "")) for item in details] == [
                    row[2] for row in bins
                ]
                assert [
                    float(item[2].rstrip("%").replace(",", ".")) for item in details
                ] == pytest.approx([row[3] for row in bins], abs=0.000005)
            if page == "magnitudes":
                expected[unit, axis] = histogram
            else:
                assert histogram == expected[unit, axis]

    app.pills(key="seismic-filter-catalogs").set_value([]).run()
    assert not app.exception and not _figures(app)
    app.switch_page("seismic_dashboard/pages/magnitudes.py").run()
    assert not app.exception and not _figures(app)
