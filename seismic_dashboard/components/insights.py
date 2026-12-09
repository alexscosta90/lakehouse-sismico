"""Leituras descritivas calculadas para o Panorama global."""

from collections import Counter

import streamlit as st

from seismic_dashboard.components.analysis_context import Analysis
from seismic_dashboard.components.identity import format_number
from seismic_dashboard.data.analytical_sql import DEPTH_BANDS, TIME_SERIES
from seismic_dashboard.domain.filters import MONTHS, SHALLOW_KM


def render_insights(analysis: Analysis) -> None:
    summary = analysis.summary()
    if not summary.records:
        st.info("Os destaques aparecem quando o recorte contém registros.")
        return

    months = Counter()
    for month, _, count in analysis.rows(TIME_SERIES, "month"):
        months[month] += count
    peak_month, count = months.most_common(1)[0]
    tied = sum(total == count for total in months.values())
    peak_note = (
        f" Empatou com {tied - 1} {'mês' if tied == 2 else 'meses'}."
        if tied > 1
        else ""
    )
    cards = [
        (
            "Concentração no tempo",
            f"{MONTHS[peak_month.month - 1].capitalize()} de {peak_month.year} teve {format_number(count)} registros, a maior contagem mensal do recorte.{peak_note}",
        )
    ]
    if summary.valid_magnitude:
        share = format_number(100 * summary.m5 / summary.valid_magnitude, 1)
        cards.append(
            (
                "Magnitude 5 ou mais",
                f"{share}% dos {format_number(summary.valid_magnitude)} registros com magnitude disponível alcançaram 5 ou mais.",
            )
        )
    if summary.valid_depth:
        shallow = sum(
            count for _, band, count in analysis.rows(DEPTH_BANDS) if band == 0
        )
        share = format_number(100 * shallow / summary.valid_depth, 1)
        cards.append(
            (
                "Profundidades rasas",
                f"{share}% dos registros com profundidade disponível estavam na faixa de até {SHALLOW_KM} km.",
            )
        )
    if len(cards) == 1:
        cards.append(
            (
                "Cobertura no tempo",
                f"Há registros em {summary.months} {'mês selecionado' if summary.months == 1 else 'meses selecionados'}.",
            )
        )

    with st.grid(3, min_column_width=235, gap=12):
        for title, detail in cards:
            with st.container(border=True, height="stretch", gap="xxsmall"):
                st.markdown(f"**{title}**")
                st.write(detail)
