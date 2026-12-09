"""Cabeçalho da visão geral e selos de contexto do snapshot."""

from base64 import b64encode
from html import escape

import streamlit as st

from seismic_dashboard.components.identity import ASSETS
from seismic_dashboard.data.manifest import SnapshotManifest
from seismic_dashboard.domain.filters import MONTHS


def _context_badges(manifest: SnapshotManifest | None) -> str:
    label = "Dados históricos"
    if manifest is not None:
        start_month = MONTHS[manifest.period_start.month - 1][:3].capitalize()
        end_month = MONTHS[manifest.period_end.month - 1][:3].capitalize()
        label += f" · {start_month}–{end_month} {manifest.period_end.year} (UTC)"
    return f"""
        <li class="seismic-badge seismic-badge--historical">{escape(label)}</li>
        <li class="seismic-badge">Cobertura mundial</li>
        <li class="seismic-badge">EMSC + USGS</li>
    """


def render_hero(manifest: SnapshotManifest | None) -> None:
    illustration = (ASSETS / "seismic_hero.svg").read_text(encoding="utf-8")
    still = illustration.replace(' class="seismic-motion"', "", 1)
    animated_svg = b64encode(illustration.encode()).decode("ascii")
    still_svg = b64encode(still.encode()).decode("ascii")
    st.html(f"""
        <section class="seismic-hero" aria-labelledby="seismic-title">
          <div class="seismic-hero__copy">
            <p class="seismic-hero__eyebrow">Global Seismic Intelligence</p>
            <h1 id="seismic-title">Seismic Lakehouse <span>Analytics</span></h1>
            <p class="seismic-hero__description">Explore a atividade sísmica mundial de 2025. Analise magnitudes, epicentros e padrões de ocorrência a partir dos catálogos internacionais EMSC e USGS.</p>
            <ul class="seismic-hero__badges" aria-label="Contexto dos dados">
              {_context_badges(manifest)}
            </ul>
          </div>
          <figure class="seismic-hero__art" role="img"
                  aria-label="Ilustração decorativa de ondas sísmicas e cartografia, sem medições reais.">
            <img class="seismic-hero__animated" src="data:image/svg+xml;base64,{animated_svg}"
                 width="520" height="276" alt="">
            <img class="seismic-hero__still" src="data:image/svg+xml;base64,{still_svg}"
                 width="520" height="276" alt="">
          </figure>
        </section>
    """)
