"""Cards institucionais do EMSC e do USGS."""

from html import escape

import streamlit as st

from seismic_dashboard.components.identity import CATALOGS, format_number
from seismic_dashboard.data.repository import SourceCounts


def render_source_card(
    source: SourceCounts, total_records: int, *, active_days: int
) -> None:
    catalog = CATALOGS[source.source]
    share = (
        f"{format_number(source.records / total_records * 100, 1)}%"
        if total_records
        else "Sem registros"
    )
    st.html(f"""
        <article class="seismic-source" style="--source-color:{catalog.color};--source-ink:{catalog.ink}">
          <div class="seismic-source__top">
            <span class="seismic-source__badge">{escape(catalog.acronym)}</span>
            <a class="seismic-source__link" href="{escape(catalog.url)}" target="_blank"
              rel="noopener noreferrer" aria-label="Site oficial do {escape(catalog.acronym)} (nova aba)">
              Site oficial <span aria-hidden="true">↗</span>
            </a>
          </div>
          <h3>{escape(catalog.name)}</h3>
          <p class="seismic-source__translation">{escape(catalog.translation)}</p>
          <p>{escape(catalog.description)}</p>
          <dl class="seismic-source__figures">
            <div><dt>Registros no recorte</dt><dd>{format_number(source.records)}</dd></div>
            <div><dt>Participação</dt><dd>{share}</dd></div>
          </dl>
          <p class="seismic-source__total">{format_number(active_days)} {"dia" if active_days == 1 else "dias"} com registros no recorte</p>
        </article>
    """)
