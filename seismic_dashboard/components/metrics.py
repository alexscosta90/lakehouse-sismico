"""Quatro medidas para interpretar o recorte."""

from base64 import b64encode

import streamlit as st

from seismic_dashboard.components.analysis_context import Summary
from seismic_dashboard.components.identity import format_number


def _measurement(value: float | None) -> str:
    return format_number(value, 2).rstrip("0").rstrip(",") if value is not None else "—"


def render_metrics(summary: Summary, *, earthquakes_only: bool) -> None:
    label = "Registros de terremotos" if earthquakes_only else "Registros de eventos"
    indicators = (
        (
            "earthquakes",
            label,
            format_number(summary.records),
            "M2 12h4l2-6 4 12 3-9 2 3h5",
            "Conta os registros dos catálogos no recorte. Um terremoto pode constar nas duas fontes.",
        ),
        (
            "magnitude",
            "Maior magnitude",
            _measurement(summary.maximum),
            "M3 18l6-6 4 4 8-9m-6 0h6v6",
            "Maior magnitude informada no recorte. Os catálogos podem usar escalas diferentes.",
        ),
        (
            "m5",
            "Magnitude 5 ou mais",
            format_number(summary.m5),
            "M12 3v18m-9-9h18",
            "Quantidade de registros cuja magnitude informada foi igual ou superior a 5.",
        ),
        (
            "depth",
            "Profundidade mediana (km)",
            _measurement(summary.median_depth),
            "M12 3v17m-5-5 5 5 5-5M4 6h3m10 0h3",
            "Metade das profundidades disponíveis fica abaixo ou neste valor. A outra metade fica acima ou neste valor.",
        ),
    )

    with st.grid(4, min_column_width=150, gap=12):
        for key, label, value, icon_path, help_text in indicators:
            with st.container(
                key=f"seismic-kpi-{key}", gap="xxsmall", height="stretch"
            ):
                svg = f"""
                    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"
                         fill="none" stroke="#075985" stroke-width="1.6"
                         stroke-linecap="round" stroke-linejoin="round">
                      <path d="{icon_path}" />
                    </svg>
                """
                image = b64encode(svg.encode("utf-8")).decode("ascii")
                st.html(
                    f'<img class="seismic-kpi__icon" src="data:image/svg+xml;base64,{image}" alt="">'
                )
                st.html(f"""
                    <div class="seismic-kpi__title">
                      <span class="seismic-kpi__label">{label}</span>
                      <button type="button" class="seismic-kpi__help"
                              aria-label="Sobre o indicador {label}"
                              aria-describedby="kpi-tip-{key}">?</button>
                      <span class="seismic-kpi__tip" id="kpi-tip-{key}" role="tooltip">{help_text}</span>
                    </div>
                """)
                st.metric(label, value, label_visibility="collapsed")
