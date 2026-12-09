"""Série histórica do recorte e lacunas de cobertura por catálogo."""

from collections import defaultdict
from dataclasses import replace
from datetime import date

import plotly.graph_objects as go
import streamlit as st

from seismic_dashboard.components.analysis_context import Analysis
from seismic_dashboard.components.charts import (
    apply_plotly_style,
    render_analytical_chart,
)
from seismic_dashboard.components.identity import CATALOGS, format_number
from seismic_dashboard.data.analytical_sql import TIME_SERIES
from seismic_dashboard.domain.filters import Filters, Grain, Period, time_buckets


def covered_counts(
    buckets: tuple[date, ...],
    source: str,
    filtered: dict[tuple[date, str], int],
    observed: set[tuple[date, str]],
) -> list[int | None]:
    return [
        filtered.get((bucket, source), 0) if (bucket, source) in observed else None
        for bucket in buckets
    ]


def _highlight(
    figure: go.Figure, filtered: dict[tuple[date, str], int], start: date
) -> str:
    totals: dict[date, int] = defaultdict(int)
    for (bucket, _), count in filtered.items():
        totals[bucket] += count
    peak = max(totals, key=totals.__getitem__)
    visible = max(peak, start)
    figure.add_vline(
        x=visible.isoformat(),
        line_width=1,
        line_dash="dot",
        line_color="#64748B",
        layer="below",
    )
    return f"Maior contagem no recorte: {format_number(totals[peak])} registros no intervalo iniciado em {visible:%d/%m/%Y}."


def render_timeline(analysis: Analysis) -> None:
    options = {"day": "Dia", "week": "Semana", "month": "Mês"}
    grain: Grain = st.segmented_control(
        "Agrupar por",
        list(options),
        default="month",
        required=True,
        format_func=options.__getitem__,
        key="panorama-aggregation",
    )
    filters = analysis.filters
    if not filters.periods or not filters.catalogs or not analysis.summary().records:
        st.info(
            "Nenhum registro neste recorte. Experimente ampliar o período ou ajustar os filtros."
        )
        return

    first = min(period.start for period in filters.periods)
    last = max(period.end_exclusive for period in filters.periods)
    buckets = time_buckets((Period(first, last),), grain)
    dates = [max(bucket, analysis.report.manifest.period_start) for bucket in buckets]
    filtered = {
        (day, source): count for day, source, count in analysis.rows(TIME_SERIES, grain)
    }
    # A baseline for the exact selected dates shows whether the source has any
    # observed records in that window before applying analytical filters.
    baseline = replace(
        analysis, filters=Filters(filters.periods, filters.catalogs, event_mode="all")
    )
    observed = {(day, source) for day, source, _ in baseline.rows(TIME_SERIES, grain)}

    figure = go.Figure()
    for source in filters.catalogs:
        catalog = CATALOGS[source]
        values = covered_counts(buckets, source, filtered, observed)
        figure.add_scatter(
            x=dates,
            y=values,
            name=catalog.acronym,
            mode="lines+markers",
            connectgaps=False,
            line={"color": catalog.color, "width": 2.5},
            marker={"size": 4 if len(buckets) > 52 else 6},
            customdata=[
                format_number(value) if value is not None else None for value in values
            ],
            hovertemplate="%{x|%d/%m/%Y}<br>%{customdata} registros<extra>%{fullData.name}</extra>",
        )
    apply_plotly_style(figure)
    figure.update_layout(
        hovermode="x unified", margin={"l": 16, "r": 16, "t": 44, "b": 12}
    )
    figure.update_xaxes(
        tickformat="%m/%Y" if grain == "month" else "%d/%m",
        hoverformat="%d/%m/%Y",
        automargin=True,
    )
    figure.update_yaxes(
        rangemode="tozero", tickformat=",d", title_text="Registros", automargin=True
    )
    peak = _highlight(figure, filtered, first)
    render_analytical_chart(
        figure,
        key="panorama-timeline",
        height=395,
        alt="Linhas mostram as contagens ao longo do tempo por catálogo. Lacunas indicam datas fora do recorte ou sem registros de origem.",
    )
    st.caption(peak)
    st.caption(
        "Uma lacuna indica uma data fora da seleção ou sem registros de origem no intervalo. Zero indica que nenhum registro passou pelos filtros em um intervalo com dados da fonte."
    )
    if grain == "week":
        st.caption(
            "As semanas começam na segunda-feira. As contagens respeitam os dias selecionados."
        )
