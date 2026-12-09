"""Padrão Plotly e comparação dos registros de terremotos por catálogo."""

import plotly.graph_objects as go
import streamlit as st

from seismic_dashboard.components.identity import CATALOGS, format_number
from seismic_dashboard.data.repository import SourceCounts


def apply_plotly_style(figure: go.Figure) -> None:
    ink = st.get_option("theme.textColor") or "#173450"
    grid = st.get_option("theme.borderColor") or "#E2E8F0"
    figure.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font={
            "family": "Source Sans Pro, Segoe UI, sans-serif",
            "color": ink,
            "size": 13,
        },
        legend={"orientation": "h", "x": 0, "y": 1.12},
        hoverlabel={"bgcolor": "#FFFFFF", "bordercolor": grid, "font_color": ink},
        separators=",.",
        autosize=True,
        margin={"l": 10, "r": 16, "t": 10, "b": 10},
    )
    figure.update_xaxes(gridcolor=grid, zeroline=False)
    figure.update_yaxes(gridcolor=grid, zeroline=False)


def render_analytical_chart(
    figure: go.Figure, *, key: str, height: int, alt: str
) -> None:
    figure.update_layout(
        dragmode=False,
        clickmode="none",
        legend_itemclick=False,
        legend_itemdoubleclick=False,
        hoverlabel_namelength=-1,
    )
    figure.update_xaxes(fixedrange=True)
    figure.update_yaxes(fixedrange=True)
    st.plotly_chart(
        figure,
        key=key,
        width="stretch",
        height=height,
        theme=None,
        config={"displayModeBar": False, "scrollZoom": False, "doubleClick": False},
        on_select="ignore",
        alt=alt,
    )


def render_catalog_chart(
    sources: tuple[SourceCounts, ...], *, percent: bool = False
) -> None:
    total = sum(source.records for source in sources)
    if not total:
        return

    figure = go.Figure()
    legend = []
    for source in sources:
        catalog = CATALOGS[source.source]
        share = source.records / total * 100
        amount = share if percent else source.records
        detail = f"{format_number(source.records)} registros · {format_number(share, 1)}% do recorte"
        legend.append(f"{catalog.acronym} com {detail}")
        figure.add_bar(
            x=[amount],
            y=["Participação"],
            orientation="h",
            marker_color=catalog.color,
            name=f"{catalog.acronym} · {format_number(share, 1)}%"
            if percent
            else f"{catalog.acronym} · {format_number(source.records)}",
            customdata=[detail],
            width=0.66,
            hovertemplate=f"<b>{catalog.acronym}</b><br>%{{customdata}}<extra></extra>",
        )
    apply_plotly_style(figure)
    figure.update_layout(
        barmode="stack",
        showlegend=True,
        barcornerradius=6,
        legend={
            "orientation": "h",
            "x": 0,
            "y": 1,
            "yanchor": "bottom",
        },
        margin={"l": 0, "r": 14, "t": 54, "b": 34},
    )
    figure.update_xaxes(
        tickformat=",.0f" if not percent else ".0f",
        ticksuffix="%" if percent else "",
        nticks=5,
        range=[0, 100 if percent else total],
    )
    figure.update_yaxes(visible=False)
    render_analytical_chart(
        figure,
        key="seismic-catalog-comparison",
        height=160,
        alt="Participação no recorte. " + ". ".join(legend) + ".",
    )
