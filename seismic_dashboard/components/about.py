"""Metodologia, qualidade e créditos dos dados históricos."""

import streamlit as st

from seismic_dashboard.components.identity import CATALOGS, format_number
from seismic_dashboard.data.repository import SnapshotReport

PROJECT_URL = "https://github.com/alexscosta90/lakehouse-sismico"
CARTOGRAPHY_URL = "https://www.naturalearthdata.com/"


def render_about(report: SnapshotReport) -> None:
    manifest = report.manifest
    with st.container(key="seismic-notes", gap="xsmall"):
        with st.expander("Sobre o projeto e os dados"):
            left, right = st.columns(2)
            with left:
                st.markdown("#### Conjunto histórico")
                st.markdown(
                    f"O conjunto completo reúne **{format_number(report.silver.records)} registros** "
                    f"de {manifest.period_start:%d/%m/%Y} a {manifest.period_end:%d/%m/%Y} (UTC). "
                    f"A data de referência da edição é **{manifest.created_at_utc:%d/%m/%Y} (UTC)**."
                )
                st.markdown(
                    "A seleção inicial reúne os registros classificados como terremotos. "
                    "O filtro de tipo de evento permite explorar as outras classificações publicadas."
                )
            with right:
                st.markdown("#### Como ler os resultados")
                st.markdown(
                    "Cada registro corresponde a uma entrada publicada por um catálogo. "
                    "Um mesmo terremoto físico pode aparecer nas duas fontes. "
                    "As redes de observação, as classificações e as escalas de magnitude variam entre os catálogos."
                )
                st.markdown(
                    "O mapa usa coordenadas válidas. Suas cores de densidade indicam a quantidade "
                    "de registros por célula no recorte selecionado."
                )

            if report.silver_issues:
                st.error(
                    "Uma verificação do conjunto de registros encontrou inconsistências.",
                    title="Revisão necessária",
                )
            elif report.gold_issues or len(report.gold) != len(manifest.row_counts) - 1:
                st.warning(
                    "Os registros individuais passaram pelas verificações. "
                    "Parte dos resumos de referência ainda precisa de revisão.",
                    title="Verificação parcial",
                )
            else:
                st.caption(
                    "Os registros e os resumos de referência foram conciliados na conferência de qualidade."
                )

            institutions = " · ".join(
                f"[{CATALOGS[code].acronym}]({CATALOGS[code].url})"
                for code in manifest.sources
            )
            st.markdown(f"**Catálogos de origem** · {institutions}")
            st.markdown(
                f"**Cartografia** · [Natural Earth]({CARTOGRAPHY_URL}), escala 1:110 milhões"
            )
            st.markdown(
                f"**Projeto** · Alex Santos da Costa · [Repositório no GitHub]({PROJECT_URL})"
            )
        st.caption(
            "Fontes de dados: [EMSC-CSEM SeismicPortal](https://www.seismicportal.eu/) "
            "([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) e "
            "[U.S. Geological Survey (USGS)](https://earthquake.usgs.gov/). "
            "Dados históricos processados para fins educacionais e analíticos."
        )
