"""Visualizações Plotly do recorte analítico."""

from html import escape
from math import floor, log10

import plotly.graph_objects as go
import streamlit as st

from seismic_dashboard.components.analysis_context import Analysis
from seismic_dashboard.components.charts import (
    apply_plotly_style,
    render_analytical_chart,
)
from seismic_dashboard.components.identity import CATALOGS, format_number
from seismic_dashboard.components.profile_education import render_depth_legend
from seismic_dashboard.data import analytical_sql as sql
from seismic_dashboard.data.profile_sql import MAGNITUDE_DEPTH_DENSITY

SCATTER_LIMIT = 2000


def _plot(
    figure: go.Figure,
    key: str,
    alt: str,
    x_title: str = "",
    y_title: str = "Registros",
    *,
    height: int = 350,
) -> None:
    apply_plotly_style(figure)
    figure.update_layout(barmode="group", margin={"l": 12, "r": 18, "t": 34, "b": 18})
    figure.update_xaxes(title_text=x_title, title_standoff=8, automargin=True)
    figure.update_yaxes(title_text=y_title, title_standoff=8, automargin=True)
    if y_title == "Registros":
        figure.update_yaxes(tickformat=",d")
    render_analytical_chart(
        figure,
        key=key,
        height=height,
        alt=alt,
    )


def _percent_label(value: float) -> str:
    return format_number(value, 5).rstrip("0").rstrip(",") + "%"


def render_magnitude(analysis: Analysis, key: str) -> None:
    rows = [row for row in analysis.rows(sql.MAGNITUDE_HISTOGRAM) if row[2] > 0]
    if not rows:
        st.info("O recorte não contém registros com magnitude disponível.")
        return

    measure, scale = st.columns(2, gap="small")
    percent = (
        measure.segmented_control(
            "Exibir por",
            ("Quantidade", "Percentual"),
            default="Quantidade",
            required=True,
            key=f"{key}-measure",
        )
        == "Percentual"
    )
    logarithmic = (
        scale.segmented_control(
            "Escala do gráfico",
            ("Linear", "Logarítmica"),
            default="Logarítmica",
            required=True,
            key=f"{key}-scale",
        )
        == "Logarítmica"
    )

    first_bin = min(round(start * 2) for _, start, _, _ in rows)
    last_bin = max(round(start * 2) for _, start, _, _ in rows)
    starts = [index / 2 for index in range(first_bin, last_bin + 1)]
    centers = [start + 0.25 for start in starts]
    values = [pct if percent else count for _, _, count, pct in rows]
    figure = go.Figure()
    for source in analysis.filters.catalogs:
        catalog = CATALOGS[source]
        bins = {start: (n, pct) for code, start, n, pct in rows if code == source}
        if bins:
            # Empty slots keep adjacent catalog bars aligned without drawing zeros.
            details = [
                [
                    _interval(start, 0.5, 1),
                    format_number(bins[start][0]),
                    _percent_label(bins[start][1]),
                ]
                if start in bins
                else None
                for start in starts
            ]
            figure.add_bar(
                x=centers,
                y=[
                    bins[start][1 if percent else 0] if start in bins else None
                    for start in starts
                ],
                name=catalog.acronym,
                marker_color=catalog.color,
                marker_line_width=0,
                text=[
                    detail[2 if percent else 1] if detail else "" for detail in details
                ],
                textposition="outside",
                textangle=-90,
                textfont_size=10,
                constraintext="none",
                cliponaxis=False,
                customdata=details,
                hovertemplate=(
                    f"<b>{catalog.acronym}</b><br>"
                    "Faixa de magnitude: %{customdata[0]}<br>"
                    "Registros: %{customdata[1]}<br>"
                    "Percentual no catálogo: %{customdata[2]}<extra></extra>"
                ),
            )

    figure.update_xaxes(
        tickmode="array",
        tickvals=centers,
        ticktext=[_interval(start, 0.5, 1) for start in starts],
        tickangle=-55,
        tickfont_size=10,
        ticklabeloverflow="allow",
        showgrid=False,
        range=[starts[0] - 0.05, starts[-1] + 0.55],
    )
    figure.update_layout(
        bargap=0.15,
        bargroupgap=0.1,
        barcornerradius=3,
    )
    if logarithmic:
        low, high = log10(min(values)), log10(max(values))
        first_tick, last_tick = floor(low), floor(high + 0.25)
        decades = range(first_tick, last_tick + 1)
        bottom = min(low - 0.32, first_tick)
        figure.update_yaxes(
            type="log",
            range=[bottom, high + max(0.4, (high - bottom) * 0.27)],
            tickmode="array",
            tickvals=[10**decade for decade in decades],
            ticktext=[
                f"{format_number(10**decade, max(0, -decade))}{'%' if percent else ''}"
                for decade in decades
            ],
        )
    else:
        figure.update_yaxes(type="linear", range=[0, max(values) * 1.28])
        if percent:
            figure.update_yaxes(ticksuffix="%")
    with st.container(key=f"{key}-chart"):
        _plot(
            figure,
            key,
            "Distribuição de magnitude em faixas de meio ponto, com uma série por catálogo.",
            "Faixa de magnitude",
            "Percentual do catálogo" if percent else "Registros",
            height=415,
        )
    st.caption(
        "A escala logarítmica destaca registros menos frequentes, especialmente os de magnitudes elevadas, sem alterar os valores."
        if logarithmic
        else "A escala linear destaca as diferenças absolutas de quantidade ou percentual entre as faixas."
    )
    st.caption(
        "Cada faixa tem 0,5 ponto. O limite final pertence à faixa seguinte. Os percentuais usam "
        "os registros com magnitude disponível dentro de cada catálogo. As fontes podem "
        "adotar escalas de magnitude diferentes."
    )


def render_depth(analysis: Analysis) -> None:
    rows = analysis.rows(sql.DEPTH_BANDS)
    if not rows:
        st.info("O recorte não contém registros para comparar profundidades.")
        return

    counts = [0, 0, 0, 0]
    for _, band, amount in rows:
        counts[band] += amount

    render_depth_legend((counts[0], counts[1], counts[2], counts[3]))
    if negative := analysis.summary().negative_depth:
        st.caption(
            f"O recorte inclui {format_number(negative)} registros com valores negativos, "
            "que podem indicar focos acima da referência de profundidade do catálogo."
        )


def _interval(lower: float, width: float, decimals: int) -> str:
    return f"{format_number(lower, decimals)}–{format_number(lower + width, decimals)}"


def _scatter_figure(analysis: Analysis) -> tuple[go.Figure, int]:
    rows = analysis.rows(sql.SCATTER, SCATTER_LIMIT)
    figure = go.Figure()
    for source in analysis.filters.catalogs:
        catalog = CATALOGS[source]
        points = [
            (mag, depth, when, place)
            for code, mag, depth, when, place in rows
            if code == source
        ]
        if points:
            figure.add_scatter(
                x=[mag for mag, _, _, _ in points],
                y=[depth for _, depth, _, _ in points],
                mode="markers",
                name=catalog.acronym,
                marker={
                    "color": catalog.color,
                    "size": 6,
                    "opacity": 0.46,
                    "line": {"width": 0},
                },
                customdata=[
                    [
                        when.strftime("%d/%m/%Y %H:%M UTC"),
                        escape(place or "Local não informado"),
                    ]
                    for _, _, when, place in points
                ],
                hovertemplate=(
                    "%{customdata[1]}<br>%{customdata[0]}<br>"
                    "Magnitude %{x:.2f}<br>Profundidade %{y:.2f} km"
                    "<extra>%{fullData.name}</extra>"
                ),
            )
    return figure, len(rows)


def _density_figure(analysis: Analysis) -> tuple[go.Figure, int]:
    rows = analysis.rows(MAGNITUDE_DEPTH_DENSITY)
    counts = {(magnitude, depth): amount for magnitude, depth, amount in rows}
    magnitudes = range(
        min(count[0] for count in counts), max(count[0] for count in counts) + 1
    )
    depths = range(
        min(count[1] for count in counts), max(count[1] for count in counts) + 1
    )
    max_count = max(counts.values())
    tick_counts = [10**step for step in range(len(str(max_count)))]
    if tick_counts[-1] < max_count * 0.5:
        tick_counts.append(max_count)

    shades = []
    values = []
    for depth in depths:
        shade_row = []
        value_row = []
        for magnitude in magnitudes:
            amount = counts.get((magnitude, depth), 0)
            shade_row.append(log10(1 + amount) if amount else None)
            value_row.append(
                [
                    _interval(magnitude / 2, 0.5, 1),
                    _interval(depth * 25, 25, 0),
                    format_number(amount),
                ]
            )
        shades.append(shade_row)
        values.append(value_row)

    figure = go.Figure(
        go.Heatmap(
            x=[
                magnitude / 2
                for magnitude in range(magnitudes.start, magnitudes.stop + 1)
            ],
            y=[depth * 25 for depth in range(depths.start, depths.stop + 1)],
            z=shades,
            zmin=0,
            zmax=log10(1 + max_count),
            customdata=values,
            colorscale=(
                (0, "#EEF7FD"),
                (0.25, "#BAE6FD"),
                (0.6, "#0284C7"),
                (1, "#173450"),
            ),
            colorbar={
                "title": {"text": "Registros"},
                "tickvals": [log10(1 + count) for count in tick_counts],
                "ticktext": [format_number(count) for count in tick_counts],
                "thickness": 12,
            },
            xgap=1,
            ygap=1,
            hoverongaps=False,
            hovertemplate=(
                "Magnitude %{customdata[0]}<br>"
                "Profundidade %{customdata[1]} km<br>"
                "%{customdata[2]} registros<extra></extra>"
            ),
        )
    )
    return figure, sum(counts.values())


def render_magnitude_depth(analysis: Analysis) -> None:
    total = analysis.summary().scatter_count
    if not total:
        st.info(
            "O recorte não contém registros com magnitude e profundidade disponíveis juntas."
        )
        return

    mode = st.segmented_control(
        "Exibir magnitude e profundidade por",
        ("Dispersão", "Densidade"),
        default="Dispersão",
        required=True,
        key="profile-scatter-mode",
    )
    density = mode == "Densidade"
    figure, shown = _density_figure(analysis) if density else _scatter_figure(analysis)
    figure.update_yaxes(autorange="reversed")
    _plot(
        figure,
        "profile-depth-density" if density else "profile-depth-scatter",
        (
            "Concentração de registros por faixa de magnitude e profundidade no recorte."
            if density
            else "Magnitude e profundidade dos registros, com uma cor por catálogo."
        ),
        "Magnitude",
        "Profundidade (km)",
        height=465,
    )
    if density:
        st.caption(
            f"{format_number(shown)} registros agrupados em células de 0,5 ponto de magnitude "
            "por 25 km de profundidade. A legenda usa uma escala de cores logarítmica para "
            "destacar também as concentrações menores."
        )
    else:
        limit_note = (
            " Os pontos são selecionados de forma alternada entre os catálogos."
            if shown < total
            else ""
        )
        st.caption(
            f"{format_number(shown)} de {format_number(total)} registros com as duas medidas disponíveis."
            + limit_note
        )
