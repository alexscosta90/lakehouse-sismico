import json
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from seismic_dashboard.data.manifest import DEFAULT_SNAPSHOT
from seismic_dashboard.data.repository import validate_snapshot

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not DEFAULT_SNAPSHOT.is_dir(), reason="Snapshot real de 2025 ausente."
    ),
]


@pytest.fixture(scope="module")
def report():
    return validate_snapshot()


def test_silver_matches_databricks_reference(report):
    assert not report.silver_issues
    assert report.manifest.snapshot_id == "snapshot_2025"
    assert (report.silver.records, report.silver.earthquakes) == (108_838, 108_481)
    assert report.silver.records - report.silver.earthquakes == 357
    assert {row.source: (row.records, row.earthquakes) for row in report.by_source} == {
        "emsc": (79_515, 79_401),
        "usgs": (29_323, 29_080),
    }
    assert report.silver.invalid_keys == report.silver.duplicate_keys == 0


def test_silver_period_and_quality(report):
    silver = report.silver
    assert silver.first_event == datetime(2025, 1, 1, 0, 13, 22, 650_000, tzinfo=UTC)
    assert silver.last_event == datetime(2025, 12, 31, 23, 58, 33, tzinfo=UTC)
    assert (silver.minimum_magnitude, silver.maximum_magnitude) == (2.5, 8.8)
    assert silver.null_coordinates == silver.invalid_coordinates == 0
    assert (silver.negative_depths, silver.null_depths) == (75, 0)
    assert silver.negative_magnitudes == silver.null_magnitudes == 0
    assert {(row.source, row.month) for row in report.by_month if row.earthquakes} == {
        (source, date(2025, month, 1))
        for source in ("emsc", "usgs")
        for month in range(1, 13)
    }
    assert sum(row.earthquakes for row in report.by_month) == silver.earthquakes


def test_gold_totals_and_group_values(report):
    monthly, magnitude, regional = report.gold
    assert (monthly.rows, magnitude.rows, regional.rows) == (24, 14, 789)
    for table in report.gold:
        assert table.records == report.silver.earthquakes
    assert monthly.missing_rows == monthly.extra_rows == 0
    assert magnitude.missing_rows == magnitude.extra_rows == 0
    assert regional.missing_rows == regional.extra_rows == 0
    assert not regional.expected_examples and not regional.observed_examples
    assert not report.gold_issues


def _assert_stable_plotly_view(app, count):
    charts = app.get("plotly_chart")
    assert len(charts) == count
    for chart in charts:
        layout = json.loads(chart.proto.spec)["layout"]
        assert layout["dragmode"] is False and layout["clickmode"] == "none"
        assert layout["xaxis"]["fixedrange"] and layout["yaxis"]["fixedrange"]
        assert layout["legend"]["itemclick"] is False
        assert layout["legend"]["itemdoubleclick"] is False
        config = json.loads(chart.proto.config)
        assert all(
            config[name] is False
            for name in ("displayModeBar", "scrollZoom", "doubleClick")
        )
        assert not config.get("staticPlot") and not chart.proto.selection_mode


def test_app_shows_filtered_overview_and_reconciled_gold():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[2] / "app.py")).run(
        timeout=15
    )
    assert not app.exception
    assert not app.error
    metrics = {metric.label: metric.value for metric in app.metric}
    assert len(metrics) == 4
    assert metrics["Registros de terremotos"] == "108.481"
    assert metrics["Maior magnitude"] == "8,8"
    assert "O mundo em atividade" in [header.value for header in app.header]
    assert len(app.get("deck_gl_json_chart")) == 1
    html_content = "\n".join(element.proto.body for element in app.get("html"))
    assert "snapshot_2025" not in html_content
    assert any("foram conciliados" in node.value for node in app.caption)
    _assert_stable_plotly_view(app, 1)
    app.switch_page("seismic_dashboard/pages/catalogs.py").run(timeout=15)
    assert not app.exception and not app.error
    html_content = "\n".join(element.proto.body for element in app.get("html"))
    assert "European-Mediterranean Seismological Centre" in html_content
    assert "United States Geological Survey" in html_content
    assert "73,2%" in html_content and "26,8%" in html_content
    _assert_stable_plotly_view(app, 2)
    app.switch_page("seismic_dashboard/pages/magnitudes.py").run(timeout=15)
    assert not app.exception and not app.error
    assert "Perfil dos terremotos" in [header.value for header in app.header]
    _assert_stable_plotly_view(app, 2)
    app.segmented_control(key="profile-scatter-mode").set_value("Densidade").run()
    _assert_stable_plotly_view(app, 2)
    app.switch_page("seismic_dashboard/pages/map.py").run(timeout=15)
    assert not app.exception and not app.error
    assert len(app.get("deck_gl_json_chart")) == 1
    _assert_stable_plotly_view(app, 1)
