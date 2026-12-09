"""Comparação dos catálogos no recorte atual."""

from collections import Counter

import streamlit as st

from seismic_dashboard.components.analysis_charts import render_magnitude
from seismic_dashboard.components.analysis_context import ACTIVE_ANALYSIS
from seismic_dashboard.components.charts import render_catalog_chart
from seismic_dashboard.components.source_cards import render_source_card
from seismic_dashboard.data.analytical_sql import BY_CATALOG, TIME_SERIES
from seismic_dashboard.data.repository import EARTHQUAKE, SourceCounts

analysis = st.session_state[ACTIVE_ANALYSIS]
st.header("Catálogos sísmicos", anchor=False)
st.caption(
    "Conheça as fontes e compare o que cada rede publicou no período selecionado."
)
if not analysis.filters.catalogs:
    st.info("Selecione um catálogo nos filtros para comparar os registros.")
else:
    counts = {
        row[0]: SourceCounts(*row) for row in analysis.rows(BY_CATALOG, EARTHQUAKE)
    }
    sources = tuple(
        counts.get(code, SourceCounts(code, 0, 0)) for code in analysis.filters.catalogs
    )
    total = sum(source.records for source in sources)
    days = Counter(code for _, code, _ in analysis.rows(TIME_SERIES, "day"))
    with st.container(key="seismic-catalogs"):
        cards = st.columns(len(sources), gap="medium")
        for column, source in zip(cards, sources, strict=True):
            with column:
                render_source_card(source, total, active_days=days[source.source])

    if total:
        mode = st.segmented_control(
            "Exibir participação em",
            ["Percentual", "Quantidade"],
            default="Percentual",
            required=True,
            key="catalogs-comparison-mode",
        )
        percent = mode == "Percentual"
        with st.container(key="seismic-catalog-pair"):
            with st.container(
                key="seismic-catalog-participation", border=True, height="stretch"
            ):
                st.subheader("Participação no recorte", anchor=False)
                st.caption(
                    "Cada segmento representa uma parte do total de registros encontrados."
                )
                render_catalog_chart(sources, percent=percent)
            with st.container(
                key="seismic-catalog-histogram", border=True, height="stretch"
            ):
                st.subheader("Distribuição por magnitude", anchor=False)
                render_magnitude(analysis, "catalogs-magnitude")
    else:
        st.info(
            "Nenhum registro corresponde aos filtros atuais. Ajuste o recorte para ver a comparação."
        )

    st.caption(
        "As redes têm coberturas e critérios de classificação próprios. "
        "Um mesmo terremoto físico pode ser registrado pelos dois catálogos."
    )
