"""Visão executiva do recorte atual."""

import streamlit as st

from seismic_dashboard.components.analysis_context import ACTIVE_ANALYSIS
from seismic_dashboard.components.insights import render_insights
from seismic_dashboard.components.metrics import render_metrics
from seismic_dashboard.components.seismic_map import render_map
from seismic_dashboard.components.timeline import render_timeline
from seismic_dashboard.data.repository import EARTHQUAKE

analysis = st.session_state[ACTIVE_ANALYSIS]
filters = analysis.filters
earthquakes_only = filters.event_mode == "earthquake" or (
    filters.event_mode == "custom" and filters.event_types == (EARTHQUAKE,)
)
with st.container(key="panorama-world", border=True, gap="xsmall"):
    st.header("O mundo em atividade", anchor=False)
    subject = "dos terremotos" if earthquakes_only else "dos eventos"
    st.write(f"Distribuição geográfica {subject} registrados no período selecionado.")
    render_map(analysis, interactive=True, key_prefix="panorama-map", height=460)
st.header("Números do recorte", anchor=False)
render_metrics(analysis.summary(), earthquakes_only=earthquakes_only)
with st.container(key="seismic-timeline-card", border=True):
    st.header("Como os registros evoluíram", anchor=False)
    render_timeline(analysis)
st.header("O que os dados revelam", anchor=False)
render_insights(analysis)
st.caption(
    "Cada registro é uma entrada de um catálogo. USGS e EMSC podem registrar o mesmo terremoto físico."
)
