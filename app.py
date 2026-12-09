"""Entrada Streamlit e estado global da exploração sísmica."""

import logging

import streamlit as st

from seismic_dashboard.components.about import render_about
from seismic_dashboard.components.analysis_context import (
    ACTIVE_ANALYSIS,
    Analysis,
    open_snapshot,
    snapshot_profile,
)
from seismic_dashboard.components.filters import render_filter_summary, render_filters
from seismic_dashboard.components.hero import render_hero
from seismic_dashboard.components.identity import ASSETS
from seismic_dashboard.components.status import render_status
from seismic_dashboard.data.manifest import DEFAULT_SNAPSHOT, SnapshotError

logger = logging.getLogger(__name__)
PAGES = (
    ("overview", "Panorama global", "panorama"),
    ("map", "Radar sísmico", "mapa"),
    ("magnitudes", "Perfil dos terremotos", "magnitudes"),
    ("catalogs", "Catálogos sísmicos", "catalogos"),
)


def main() -> None:
    st.set_page_config(page_title="Seismic Lakehouse Analytics", layout="wide")
    st.html(ASSETS / "styles.css")
    pages = [
        st.Page(
            f"seismic_dashboard/pages/{file}.py",
            title=title,
            url_path=route,
            default=file == "overview",
        )
        for file, title, route in PAGES
    ]
    current = st.navigation(pages, position="top")
    with st.container(key="seismic-dashboard", gap=14):
        try:
            report, version = open_snapshot(DEFAULT_SNAPSHOT)
        except SnapshotError:
            logger.warning("Falha ao carregar o conjunto histórico", exc_info=True)
            render_hero(None)
            render_status(
                "error",
                "Os dados históricos estão indisponíveis",
                "Confira se o conjunto de 2025 está disponível e tente novamente.",
            )
            return

        if current == pages[0]:
            render_hero(report.manifest)
        if report.silver_issues:
            logger.warning(
                "Análise suspensa por falhas de qualidade: %s", report.silver_issues
            )
            render_status(
                "error",
                "A análise foi suspensa",
                "A conferência identificou problemas nos registros de origem. Os resultados dependem da correção dos dados.",
            )
            render_about(report)
            return

        try:
            filters = render_filters(
                report.manifest, snapshot_profile(DEFAULT_SNAPSHOT, version)
            )
            analysis = Analysis(DEFAULT_SNAPSHOT, version, report, filters)
            render_filter_summary(filters)
            st.session_state[ACTIVE_ANALYSIS] = analysis
            current.run()
        except SnapshotError:
            logger.warning("Falha ao consultar o recorte", exc_info=True)
            render_status(
                "error",
                "Não foi possível exibir este recorte",
                "Tente novamente ou ajuste os filtros.",
            )
        render_about(report)


if __name__ == "__main__":
    main()
