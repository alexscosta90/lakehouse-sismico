"""Controles, destaques e leitura regional do Radar sísmico."""

from dataclasses import replace
from datetime import date
from html import escape
from math import isfinite
from textwrap import wrap
from time import monotonic

import plotly.graph_objects as go
import streamlit as st

from seismic_dashboard.components.analysis_context import Analysis
from seismic_dashboard.components.charts import (
    apply_plotly_style,
    render_analytical_chart,
)
from seismic_dashboard.components.identity import CATALOGS, format_number
from seismic_dashboard.components.records import (
    original_url,
    render_records,
    selection_key,
)
from seismic_dashboard.components.seismic_map import render_map
from seismic_dashboard.data.radar_sql import HIGHLIGHTS, REGION_OPTIONS, REGION_RANKING
from seismic_dashboard.domain.filters import MONTHS, GeographicBounds, time_buckets
from seismic_dashboard.domain.radar import AREAS, intersect_month, next_playback_month

_PREFIX = "seismic-filter-radar-"
_MAP_KEY = "radar-map"
_FOCUS_KEY = f"{_PREFIX}focus"
_PLAYBACK = f"{_PREFIX}playback"
_INTERVAL = 4.0


def _month_name(month: date | None) -> str:
    return (
        f"{MONTHS[month.month - 1].capitalize()} de {month.year}"
        if month
        else "Todo o período dos filtros"
    )


def _month_selector(months: tuple[date, ...], timed: bool) -> date | None:
    key = f"{_PREFIX}month-{selection_key(months)}"
    playback = st.session_state.get(_PLAYBACK)
    if timed and playback is None:
        st.rerun()
    if playback and monotonic() >= playback[1]:
        upcoming = next_playback_month(months, st.session_state.get(key))
        if upcoming is None:
            del st.session_state[_PLAYBACK]
            st.rerun()
        st.session_state[key] = upcoming
        st.session_state[_PLAYBACK] = (months, monotonic() + _INTERVAL - 0.25)

    selector = st.empty()
    with st.container(horizontal=True, gap="xsmall"):
        if st.button(
            "Iniciar", key="radar-play", disabled=bool(playback) or len(months) < 2
        ):
            current = st.session_state.get(key)
            if current not in months or current == months[-1]:
                st.session_state[key] = months[0]
            st.session_state[_PLAYBACK] = (months, monotonic() + _INTERVAL - 0.25)
            st.rerun()
        if st.button("Pausar", key="radar-pause", disabled=not playback):
            del st.session_state[_PLAYBACK]
            st.rerun()
        if st.button("Reiniciar", key="radar-restart", disabled=not months):
            st.session_state[key] = months[0]
            if playback:
                st.session_state[_PLAYBACK] = (months, monotonic() + _INTERVAL - 0.25)
            st.rerun()

    month = selector.selectbox(
        "2025 em movimento",
        (None, *months),
        format_func=_month_name,
        key=key,
        disabled=bool(playback),
        help="Escolha um mês manualmente ou reproduza os meses do recorte. Os demais filtros continuam ativos.",
    )
    st.caption(f"Mês exibido: {_month_name(month)}" if month else _month_name(None))
    return month


def _month_and_area(
    analysis: Analysis, months: tuple[date, ...], timed: bool
) -> Analysis | None:
    time_col, area_col = st.columns(2, gap="small")
    with time_col:
        month = _month_selector(months, timed)
    area = area_col.selectbox(
        "Área no mapa", ("Mundo", *AREAS, "Área personalizada"), key=f"{_PREFIX}area"
    )
    bounds = AREAS.get(area)
    if area == "Área personalizada":
        west_col, east_col, south_col, north_col = st.columns(4, gap="small")
        west = west_col.number_input(
            "Oeste (°)", -180.0, 180.0, -180.0, key=f"{_PREFIX}west"
        )
        east = east_col.number_input(
            "Leste (°)", -180.0, 180.0, 180.0, key=f"{_PREFIX}east"
        )
        south = south_col.number_input(
            "Sul (°)", -90.0, 90.0, -90.0, key=f"{_PREFIX}south"
        )
        north = north_col.number_input(
            "Norte (°)", -90.0, 90.0, 90.0, key=f"{_PREFIX}north"
        )
        try:
            bounds = GeographicBounds(west, east, south, north)
        except ValueError as error:
            st.warning(str(error))
            return None
    if bounds:
        west, east, south, north = (
            format_number(value, 2).rstrip("0").rstrip(",")
            for value in (bounds.west, bounds.east, bounds.south, bounds.north)
        )
        crossing = " · Cruza o antimeridiano" if bounds.crosses_antimeridian else ""
        st.caption(
            f"Limites aproximados · Oeste {west}°, leste {east}° · Sul {south}°, norte {north}°{crossing}"
        )
    periods = (
        intersect_month(analysis.filters.periods, month)
        if month
        else analysis.filters.periods
    )
    return replace(
        analysis, filters=replace(analysis.filters, periods=periods, bounds=bounds)
    )


def _center_event(analysis: Analysis, source: str, event_id: str) -> None:
    previous = st.session_state.get(_FOCUS_KEY)
    generation = previous[3] + 1 if previous else 1
    st.session_state[_FOCUS_KEY] = (analysis.filters, source, event_id, generation)
    st.session_state[f"{_MAP_KEY}-mode"] = "points"
    st.session_state.pop(_PLAYBACK, None)


def _highlights(analysis: Analysis) -> None:
    st.subheader("Eventos de destaque", anchor=False)
    rows = analysis.rows(HIGHLIGHTS, 3)
    if not rows:
        st.caption("O recorte não tem registros com magnitude informada.")
        return
    columns = st.columns(3, gap="small")
    for column, row in zip(columns, rows):
        source, event_id, when, magnitude, _, place, lon, lat, depth, _, url = row
        tag = CATALOGS[source].acronym
        with column, st.container(border=True, gap="xsmall"):
            st.caption(f"{tag} · {when:%d/%m/%Y %H:%M} UTC")
            st.metric("Magnitude", format_number(magnitude, 1))
            st.text(place or "Localização não informada")
            st.caption(
                f"Profundidade {format_number(depth, 1)} km"
                if depth is not None
                else "Profundidade não informada"
            )
            if (
                lon is not None
                and lat is not None
                and isfinite(lon)
                and isfinite(lat)
                and -180 <= lon <= 180
                and -90 <= lat <= 90
            ):
                st.button(
                    "Centralizar no mapa",
                    key=f"radar-highlight-{source}-{event_id}",
                    on_click=_center_event,
                    args=(analysis, source, event_id),
                    width="stretch",
                )
            if link := original_url(url):
                st.link_button("Ver registro original", link, width="stretch")
    st.caption(
        "São destaques por registro de catálogo. O mesmo terremoto físico pode aparecer em mais de uma fonte."
    )


def _regional_ranking(analysis: Analysis, all_periods: Analysis) -> Analysis:
    st.subheader("Regiões com mais registros sísmicos", anchor=False)
    st.caption(
        "O ranking é calculado a partir dos registros individuais do recorte. Cada catálogo tem seus próprios rótulos regionais, e os registros sem rótulo ficam fora do ranking."
    )
    if not analysis.filters.catalogs:
        st.info("Selecione um catálogo nos filtros para explorar o ranking.")
        return analysis
    source_col, size_col, order_col = st.columns([1, 1, 1.3], gap="small")
    source = source_col.selectbox(
        "Catálogo do ranking",
        analysis.filters.catalogs,
        format_func=lambda code: CATALOGS[code].acronym,
        key=f"{_PREFIX}rank-source",
    )
    size = size_col.selectbox(
        "Regiões exibidas", (5, 10, 15), index=1, key="radar-rank-size"
    )
    orders = {"count": "Quantidade de registros", "magnitude": "Maior magnitude"}
    order = order_col.selectbox(
        "Ordenar ranking por",
        list(orders),
        format_func=orders.__getitem__,
        key="radar-rank-order",
    )
    region_options = [label for (label,) in all_periods.rows(REGION_OPTIONS, source)]
    region = st.selectbox(
        "Filtrar o Radar por rótulo regional",
        (None, *region_options),
        format_func=lambda label: label or "Todas as regiões",
        key=f"{_PREFIX}region-{selection_key(all_periods.filters, source)}",
        help="Ao escolher um rótulo, mapa, destaques e consulta de registros passam a mostrar somente a região desse catálogo.",
    )
    if region is not None:
        analysis = replace(
            analysis,
            filters=replace(analysis.filters, catalogs=(source,), region=region),
        )
    rows = analysis.rows(REGION_RANKING, source, order, size)
    if not rows:
        st.info("Nenhuma região com nome informado neste recorte.")
        return analysis

    catalog = CATALOGS[source]
    labels, records, magnitudes, depths = zip(*rows)
    names = [escape(label) for label in labels]
    label_lines = [wrap(label, width=18) for label in labels]
    row_height = max(27, 6 + 13 * max(map(len, label_lines)))
    by_magnitude = order == "magnitude"
    figure = go.Figure(
        go.Bar(
            y=names,
            x=magnitudes if by_magnitude else records,
            orientation="h",
            marker_color=catalog.color,
            customdata=[
                [
                    format_number(total),
                    format_number(maximum, 1)
                    if maximum is not None
                    else "Não informada",
                    f"{format_number(depth, 1)} km"
                    if depth is not None
                    else "Não informada",
                ]
                for total, maximum, depth in zip(records, magnitudes, depths)
            ],
            hovertemplate="%{y}<br>%{customdata[0]} registros<br>Maior magnitude: %{customdata[1]}<br>Profundidade média: %{customdata[2]}<extra></extra>",
        )
    )
    apply_plotly_style(figure)
    figure.update_layout(
        margin={"l": 8, "r": 18, "t": 12, "b": 30}, showlegend=False, barcornerradius=5
    )
    figure.update_yaxes(
        autorange="reversed",
        automargin=True,
        showgrid=False,
        tickmode="array",
        tickvals=names,
        ticktext=["<br>".join(escape(line) for line in lines) for lines in label_lines],
    )
    figure.update_xaxes(
        title_text="Maior magnitude" if by_magnitude else "Registros",
        tickformat=".1f" if by_magnitude else ",d",
    )
    render_analytical_chart(
        figure,
        height=max(240, 58 + len(rows) * row_height),
        key="radar-regional-ranking",
        alt=f"Ranking de rótulos regionais em {catalog.acronym}, ordenado por {orders[order].lower()}.",
    )
    return analysis


def _render_radar_body(
    analysis: Analysis, months: tuple[date, ...], timed: bool
) -> None:
    scoped = _month_and_area(analysis, months, timed)
    if scoped is None:
        return
    map_slot, highlights_slot, ranking_slot, records_slot = (
        st.container() for _ in range(4)
    )
    all_periods = replace(
        scoped, filters=replace(scoped.filters, periods=analysis.filters.periods)
    )
    with ranking_slot:
        scoped = _regional_ranking(scoped, all_periods)
    focus = st.session_state.get(_FOCUS_KEY)
    focal_event = focus[1:] if focus and focus[0] == scoped.filters else None
    with map_slot:
        render_map(
            scoped, interactive=True, key_prefix=_MAP_KEY, height=550, focus=focal_event
        )
    with highlights_slot:
        _highlights(scoped)
    with records_slot:
        with st.expander(
            "Consultar registros detalhados", key="radar-records", on_change="rerun"
        ) as records:
            if records.open:
                render_records(scoped)


def render_radar(analysis: Analysis) -> None:
    st.header("Radar sísmico", anchor=False)
    st.caption(
        "Explore os registros de 2025 por mês e área ou selecione um epicentro para ver os detalhes."
    )
    months = time_buckets(analysis.filters.periods, "month")
    playback = st.session_state.get(_PLAYBACK)
    timed = bool(playback and playback[0] == months)
    if playback and not timed:
        del st.session_state[_PLAYBACK]
    st.fragment(_render_radar_body, run_every=_INTERVAL if timed else None)(
        analysis, months, timed
    )
