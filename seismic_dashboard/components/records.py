"""Ficha de evento e tabela paginada de registros."""

import hashlib
from urllib.parse import urlsplit

import pandas as pd
import streamlit as st

from seismic_dashboard.components.analysis_context import Analysis
from seismic_dashboard.components.identity import CATALOGS, format_number
from seismic_dashboard.data import analytical_sql as sql

PAGE_SIZE = 50
SORTS = {"date": "Data do registro", "magnitude": "Magnitude", "depth": "Profundidade"}
DISPLAY_COLUMNS = (
    "Data e hora (UTC)",
    "Localização",
    "Magnitude",
    "Profundidade (km)",
    "Catálogo",
    "Registro original",
)


def selection_key(*values: object) -> str:
    return hashlib.sha256(repr(values).encode()).hexdigest()[:16]


def original_url(url: str | None) -> str | None:
    if not url:
        return None
    try:
        parsed = urlsplit(url)
        if (
            parsed.scheme == "https"
            and parsed.hostname in {"earthquake.usgs.gov", "www.seismicportal.eu"}
            and not (parsed.username or parsed.password)
        ):
            return url
    except ValueError:
        pass
    return None


def render_event_detail(analysis: Analysis, source: str, identifier: str) -> None:
    result = analysis.rows(sql.DETAIL, source, identifier)
    if not result:
        return
    code, event_id, timestamp, mag, scale, place, lon, lat, depth, event_type, url = (
        result[0]
    )
    catalog = CATALOGS[code]
    with st.container(border=True):
        st.subheader("Detalhe do registro", anchor=False)
        st.text(place or "Localização não informada")
        st.caption(
            f"{catalog.name} ({catalog.acronym}) · {timestamp:%d/%m/%Y %H:%M:%S} UTC"
        )
        mag_col, depth_col = st.columns(2, gap="small")
        mag_col.metric(
            "Magnitude", format_number(mag, 2) if mag is not None else "Não informada"
        )
        depth_col.metric(
            "Profundidade (km)",
            format_number(depth, 2) if depth is not None else "Não informada",
        )
        if link := original_url(url):
            st.link_button(
                f"Abrir registro original no {catalog.acronym}",
                link,
            )
        with st.expander("Dados adicionais do registro"):
            st.text(f"Identificador: {event_id}")
            st.text(f"Escala de magnitude: {scale or 'não informada'}")
            st.text(f"Tipo publicado: {event_type or 'não informado'}")
            coordinates = [
                f"{label} {format_number(value, 4)}°"
                if value is not None
                else f"{label} não informada"
                for label, value in (("Latitude", lat), ("Longitude", lon))
            ]
            st.text(" · ".join(coordinates))


def render_records(analysis: Analysis) -> None:
    total = analysis.summary().records
    if not total:
        st.info("Nenhum registro corresponde ao recorte selecionado.")
        return
    order, direction, page_control = st.columns([1, 1, 1], gap="small")
    sort = order.selectbox(
        "Ordenar por", list(SORTS), format_func=SORTS.__getitem__, key="explorer-sort"
    )
    descending = direction.selectbox(
        "Ordem",
        (True, False),
        format_func=lambda value: "Decrescente" if value else "Crescente",
        key="explorer-direction",
    )
    key = selection_key(analysis.snapshot_key, analysis.filters, sort, descending)
    pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
    page = page_control.number_input(
        "Página", min_value=1, max_value=pages, step=1, key=f"explorer-page-{key}"
    )
    offset = (page - 1) * PAGE_SIZE
    rows = analysis.rows(sql.record_page(sort, descending), PAGE_SIZE, offset)
    st.caption(
        f"Registros {format_number(offset + 1)} a {format_number(offset + len(rows))} de {format_number(total)}. Página {format_number(page)} de {format_number(pages)}."
    )
    frame = pd.DataFrame(
        [
            (
                when.strftime("%d/%m/%Y %H:%M"),
                place or "Localização não informada",
                format_number(mag, 2) if mag is not None else "Não informada",
                format_number(depth, 2) if depth is not None else "Não informada",
                CATALOGS[code].acronym,
                original_url(url),
            )
            for code, _, when, mag, _, place, _, _, depth, _, url in rows
        ],
        columns=DISPLAY_COLUMNS,
    )
    table = st.dataframe(
        frame,
        hide_index=True,
        key=f"explorer-grid-{key}-{page}",
        on_select="rerun",
        selection_mode="single-row",
        alt="Registros da página atual do recorte.",
        column_config={
            "Registro original": st.column_config.LinkColumn(
                display_text="Abrir na fonte"
            ),
        },
    )
    if table.selection.rows:
        selected = table.selection.rows[0]
        if 0 <= selected < len(rows):
            render_event_detail(analysis, rows[selected][0], rows[selected][1])
