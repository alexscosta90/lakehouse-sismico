from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from seismic_dashboard.components.analysis_context import ACTIVE_ANALYSIS
from seismic_dashboard.data import analytical_sql as sql
from seismic_dashboard.data.analytics import build_filtered_csv, query_snapshot
from seismic_dashboard.data.manifest import DEFAULT_SNAPSHOT
from seismic_dashboard.data.repository import EARTHQUAKE
from seismic_dashboard.domain.filters import Filters, Period, month_periods

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not DEFAULT_SNAPSHOT.is_dir(), reason="Snapshot real ausente."),
]
YEAR = Period.inclusive(date(2025, 1, 1), date(2025, 12, 31))
APP = Path(__file__).resolve().parents[2] / "app.py"


def rows(filters, query, *parameters):
    return query_snapshot(DEFAULT_SNAPSHOT, filters, query, parameters)


def test_full_year_reconciles_across_charts_maps_and_catalogs():
    filters = Filters((YEAR,), ("emsc", "usgs"))
    summary = rows(filters, sql.SUMMARY, EARTHQUAKE)[0]
    assert summary[:3] == (108481, 108481, 8.8)
    assert summary[6:8] == (12, 108481)
    assert rows(filters, sql.BY_CATALOG, EARTHQUAKE) == [
        ("emsc", 79401, 79401),
        ("usgs", 29080, 29080),
    ]
    for grain in ("day", "week", "month"):
        assert (
            sum(count for _, _, count in rows(filters, sql.TIME_SERIES, grain))
            == summary[0]
        )
    histogram = rows(filters, sql.MAGNITUDE_HISTOGRAM)
    assert sum(row[2] for row in histogram) == summary[9]
    for catalog in filters.catalogs:
        assert sum(row[3] for row in histogram if row[0] == catalog) == pytest.approx(
            100
        )
    assert sum(row[2] for row in rows(filters, sql.DEPTH_BANDS)) == summary[0]
    assert sum(row[2] for row in rows(filters, sql.DENSITY)) == summary[7]
    assert len(rows(filters, sql.POINTS, 3500)) == 3500
    assert (
        rows(replace(filters, event_mode="all"), sql.SUMMARY, EARTHQUAKE)[0][0]
        == 108838
    )
    assert rows(replace(filters, event_mode="other"), sql.SUMMARY, EARTHQUAKE)[0][
        :2
    ] == (357, 0)


def test_march_usgs_and_mag5_across_sql_and_csv():
    filters = Filters(
        (Period.inclusive(date(2025, 3, 1), date(2025, 3, 31)),), ("usgs",), (5, 8.8)
    )
    assert rows(filters, sql.SUMMARY, EARTHQUAKE)[0][:3] == (115, 115, 7.7)
    assert rows(filters, sql.TIME_SERIES, "month") == [(date(2025, 3, 1), "usgs", 115)]
    assert sum(row[2] for row in rows(filters, sql.DENSITY)) == 115
    assert sum(row[2] for row in rows(filters, sql.MAGNITUDE_HISTOGRAM)) == 115
    first_page = rows(filters, sql.record_page("magnitude", True), 50, 0)
    last_page = rows(filters, sql.record_page("magnitude", True), 50, 100)
    assert len(first_page) == 50 and len(last_page) == 15
    assert first_page[0][3] == 7.7 and all(
        event[0] == "usgs" and event[3] >= 5 for event in first_page + last_page
    )
    assert rows(filters, sql.DETAIL, *first_page[0][:2]) == [first_page[0]]
    csv = build_filtered_csv(DEFAULT_SNAPSHOT, filters)
    assert csv.startswith("fonte,id,evento_em,magnitude,")
    assert len(csv.splitlines()) == 116


def test_nonconsecutive_months_and_empty_results():
    periods = month_periods((1, 3), YEAR.start, date(2025, 12, 31))
    filters = Filters(periods, ("usgs",))
    series = rows(filters, sql.TIME_SERIES, "month")
    assert [row[0].month for row in series] == [1, 3]
    assert sum(row[2] for row in series) == rows(filters, sql.SUMMARY, EARTHQUAKE)[0][0]
    empty = replace(filters, place="__local_sem_correspondencia__")
    assert rows(empty, sql.SUMMARY, EARTHQUAKE)[0][:3] == (0, 0, None)
    assert rows(empty, sql.DENSITY) == []


def test_filter_navigation_date_range_and_reset():
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.selectbox(key="seismic-filter-period").set_value("months").run()
    app.multiselect(key="seismic-filter-months").set_value([3])
    app.pills(key="seismic-filter-catalogs").set_value(["usgs"])
    app.selectbox(key="seismic-filter-magnitude-preset").set_value("5").run()
    assert not app.exception and not app.error
    assert app.metric[0].value == "115"
    assert app.session_state[ACTIVE_ANALYSIS].summary().records == 115
    app.switch_page("seismic_dashboard/pages/map.py").run()
    assert not app.exception and not app.error
    assert app.session_state[ACTIVE_ANALYSIS].filters.catalogs == ("usgs",)
    assert not app.dataframe
    app.session_state["radar-records"] = True
    app.run()
    assert len(app.dataframe[0].value) == 50
    assert set(app.dataframe[0].value["Catálogo"]) == {"USGS"}
    assert len(app.dataframe[0].value.columns) == 6
    assert len(app.get("download_button")) == 0
    assert st.get_option("client.disableDataExport") is True
    next(widget for widget in app.number_input if widget.label == "Página").set_value(
        3
    ).run()
    assert len(app.dataframe[0].value) == 15

    app.selectbox(key="seismic-filter-period").set_value("custom").run()
    app.date_input(key="seismic-filter-dates").set_value(
        (date(2025, 3, 28), date(2025, 3, 28))
    ).run()
    assert not app.exception and not app.error
    assert app.session_state[ACTIVE_ANALYSIS].filters.periods == (
        Period(date(2025, 3, 28), date(2025, 3, 29)),
    )
    assert (
        app.dataframe[0].value["Data e hora (UTC)"].str.startswith("28/03/2025").all()
    )

    next(
        button for button in app.button if button.label == "Limpar filtros"
    ).click().run()
    assert not app.exception and not app.error
    assert app.session_state[ACTIVE_ANALYSIS].filters == Filters(
        (YEAR,), ("emsc", "usgs")
    )
    assert app.session_state[ACTIVE_ANALYSIS].summary().records == 108481


def test_advanced_filters_refine_the_same_recorte_on_other_pages():
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.selectbox(key="seismic-filter-period").set_value("quarter")
    app.selectbox(key="seismic-filter-magnitude-preset").set_value("custom")
    app.selectbox(key="seismic-filter-depth-mode").set_value("custom")
    app.selectbox(key="seismic-filter-event-mode").set_value("custom").run()

    app.selectbox(key="seismic-filter-quarter").set_value(3)
    app.slider(key="seismic-filter-magnitude-range").set_value((8.0, 8.8))
    app.slider(key="seismic-filter-depth-range").set_value((-5.0, 70.0))
    app.checkbox(key="seismic-filter-missing-depth").uncheck()
    app.multiselect(key="seismic-filter-scales").set_value(["mww"])
    app.multiselect(key="seismic-filter-types").set_value(["earthquake"])
    app.text_input(key="seismic-filter-place").set_value("Kamchatka").run()

    analysis = app.session_state[ACTIVE_ANALYSIS]
    assert not app.exception and not app.error
    assert analysis.summary().records == analysis.summary().mappable == 1
    assert (
        next(metric.value for metric in app.metric if metric.label == "Maior magnitude")
        == "8,8"
    )

    app.switch_page("seismic_dashboard/pages/catalogs.py").run()
    assert not app.exception and not app.error
    assert app.session_state[ACTIVE_ANALYSIS].filters == analysis.filters

    app.switch_page("seismic_dashboard/pages/overview.py").run()
    app.text_input(key="seismic-filter-place").set_value("SemCorrespondencia123").run()
    assert not app.exception and not app.error
    assert app.session_state[ACTIVE_ANALYSIS].summary().records == 0
    assert not app.get("deck_gl_json_chart")
