"""Mapa PyDeck com cartografia local e camadas derivadas da Silver."""

import json
import tomllib
from base64 import b64encode

import pydeck as pdk
import streamlit as st

from seismic_dashboard.components.analysis_context import Analysis
from seismic_dashboard.components.identity import ASSETS, CATALOGS, format_number
from seismic_dashboard.components.records import render_event_detail, selection_key
from seismic_dashboard.data import analytical_sql as sql
from seismic_dashboard.domain.radar import initial_view

POINT_LIMIT = 3500
MERCATOR_LIMIT = 85.051129
MAP_STYLE = tomllib.loads((ASSETS / "map_design.toml").read_text(encoding="utf-8"))
MIN_RADIUS = MAP_STYLE["epicenters"]["radius_min_pixels"]
MAX_RADIUS = MAP_STYLE["epicenters"]["radius_max_pixels"]
# A style with no sources prevents Streamlit's automatic CARTO tile fallback.
LOCAL_BASEMAP = "data:application/json;base64," + b64encode(
    json.dumps(
        {
            "version": 8,
            "sources": {},
            "layers": [
                {
                    "id": "ocean",
                    "type": "background",
                    "paint": {"background-color": "#F2F7FC"},
                }
            ],
        }
    ).encode()
).decode("ascii")
MAG_BANDS = (
    (4, "Abaixo de 4", [14, 116, 183]),
    (5, "4 a < 5", [13, 148, 136]),
    (6, "5 a < 6", [217, 119, 6]),
    (7, "6 a < 7", [234, 88, 12]),
    (float("inf"), "7 ou mais", [190, 18, 60]),
)
COUNT_BANDS = (
    (10, "1–9", [186, 230, 253]),
    (50, "10–49", [56, 189, 248]),
    (200, "50–199", [2, 132, 199]),
    (1000, "200–999", [7, 89, 133]),
    (float("inf"), "1.000 ou mais", [23, 52, 80]),
)


@st.cache_data(show_spinner=False)
def _land() -> dict:
    return json.loads(
        (ASSETS / MAP_STYLE["basemap"]["asset"]).read_text(encoding="utf-8")
    )


def _color(value: float, bands: tuple) -> list[int]:
    return next(color for threshold, _, color in bands if value < threshold)


def _lat(value: float) -> float:
    return max(-MERCATOR_LIMIT, min(MERCATOR_LIMIT, value))


def _density_layer(rows: list[tuple]) -> pdk.Layer:
    cells = []
    for x, y, count in rows:
        west, south = x * 3 - 180, y * 3 - 90
        a, b = _lat(south), _lat(south + 3)
        # Keep polar cells visible at the edge of Web Mercator.
        if a == b:
            a, b = (a, b + 0.3) if a < 0 else (a - 0.3, b)
        cells.append(
            {
                "polygon": [[west, a], [west + 3, a], [west + 3, b], [west, b]],
                "count": format_number(count),
                "color": [*_color(count, COUNT_BANDS), 183],
            }
        )
    return pdk.Layer(
        "PolygonLayer",
        id="seismic-density",
        data=cells,
        get_polygon="polygon",
        get_fill_color="color",
        get_line_color=[255, 255, 255, 180],
        line_width_min_pixels=0.5,
        pickable=True,
    )


def _point_layer(rows: list[tuple], color_mode: str) -> pdk.Layer:
    points = []
    for code, identifier, when, mag, scale, place, lon, lat, depth, _, _ in rows:
        catalog = CATALOGS[code]
        if color_mode == "catalog":
            color = [int(catalog.color[i : i + 2], 16) for i in (1, 3, 5)]
        else:
            color = _color(mag, MAG_BANDS) if mag is not None else [100, 116, 139]
        points.append(
            {
                "fonte": code,
                "id": identifier,
                "catalog": catalog.acronym,
                "position": [lon, _lat(lat)],
                "time": when.strftime("%d/%m/%Y %H:%M:%S UTC"),
                "place": place or "Localização não informada",
                "magnitude": f"{format_number(mag, 1)} {scale or ''}".strip()
                if mag is not None
                else "Indisponível",
                "depth": f"{format_number(depth, 2)} km"
                if depth is not None
                else "Indisponível",
                "radius": max(
                    MIN_RADIUS, min(MAX_RADIUS, MIN_RADIUS + (mag - 2.5) * 1.45)
                )
                if mag is not None
                else MIN_RADIUS,
                "color": [*color, 163],
            }
        )
    return pdk.Layer(
        "ScatterplotLayer",
        id="seismic-epicenters",
        data=points,
        get_position="position",
        get_radius="radius",
        radius_units="pixels",
        radius_min_pixels=MIN_RADIUS,
        radius_max_pixels=MAX_RADIUS,
        get_fill_color="color",
        stroked=True,
        get_line_color=MAP_STYLE["epicenters"]["stroke_color"],
        line_width_min_pixels=0.45,
        pickable=True,
        auto_highlight=True,
    )


def _legend(labels: list[tuple[str, str]]) -> None:
    items = "".join(
        f'<span class="seismic-map-legend__item"><i style="--swatch:{color}" aria-hidden="true"></i>{label}</span>'
        for label, color in labels
    )
    st.html(
        '<div class="seismic-map-legend" aria-label="Legenda do mapa">'
        + items
        + "</div>"
    )


def render_map(
    analysis: Analysis,
    *,
    interactive: bool,
    key_prefix: str = "seismic-map",
    height: int | None = None,
    focus: tuple[str, str, int] | None = None,
) -> None:
    summary = analysis.summary()
    mode, color_mode = "density", "catalog"
    if interactive:
        first, second = st.columns(2)
        mode = first.segmented_control(
            "Exibição",
            ("density", "points"),
            required=True,
            default="density",
            format_func={"density": "Densidade", "points": "Epicentros"}.__getitem__,
            key=f"{key_prefix}-mode",
        )
        if mode == "points":
            color_mode = second.segmented_control(
                "Cor dos pontos",
                ("catalog", "magnitude"),
                required=True,
                default="catalog",
                format_func={
                    "catalog": "Catálogo",
                    "magnitude": "Magnitude",
                }.__getitem__,
                key=f"{key_prefix}-color",
            )
    if not summary.mappable:
        st.info("Nenhum registro deste recorte pôde ser localizado no mapa.")
        return

    land = pdk.Layer(
        "GeoJsonLayer",
        id="seismic-natural-earth",
        data=_land(),
        get_fill_color=[234, 242, 249, 255],
        get_line_color=[171, 193, 213, 255],
        line_width_min_pixels=0.65,
    )
    if mode == "density":
        rows = analysis.rows(sql.DENSITY)
        layer = _density_layer(rows)
        tooltip = {"text": "{count} registros nesta célula"}
        legend = [(label, f"rgb({r},{g},{b})") for _, label, (r, g, b) in COUNT_BANDS]
        coverage = f"{format_number(sum(row[2] for row in rows))} registros distribuídos em {format_number(len(rows))} áreas de 3° × 3°. A cor mostra quantos registros há em cada área."
    else:
        rows = analysis.rows(sql.POINTS, POINT_LIMIT)
        layer = _point_layer(rows, color_mode)
        tooltip = {
            "text": "{catalog} · {time}\n{place}\nMagnitude {magnitude}\nProfundidade {depth}"
        }
        if color_mode == "catalog":
            legend = [
                (CATALOGS[code].acronym, CATALOGS[code].color)
                for code in analysis.filters.catalogs
            ]
        else:
            legend = [
                (label, f"rgb({r},{g},{b})") for _, label, (r, g, b) in MAG_BANDS
            ] + [("Ausente", "#64748b")]
        coverage = f"{format_number(len(rows))} epicentros exibidos. Com mais de {format_number(POINT_LIMIT)} registros localizados, entram primeiro os de maior magnitude e depois os mais recentes. Selecione um ponto para ver a ficha."

    bounds = analysis.filters.bounds
    longitude, latitude, zoom = initial_view(bounds)
    if focus and (result := analysis.rows(sql.DETAIL, *focus[:2])):
        lon, lat = result[0][6:8]
        if lon is not None and lat is not None:
            longitude, latitude, zoom = lon, lat, 4.4

    deck = pdk.Deck(
        layers=[land, layer],
        initial_view_state=pdk.ViewState(
            latitude=_lat(latitude),
            longitude=longitude,
            zoom=zoom,
            min_zoom=-1.15,
            max_zoom=12,
        ),
        views=[
            pdk.View(
                type="MapView",
                controller=True,
                repeat=bool(bounds and bounds.crosses_antimeridian),
            )
        ],
        map_provider=None,
        map_style=LOCAL_BASEMAP,
        tooltip=tooltip,
        parameters={"clearColor": [0.95, 0.98, 1, 1]},
    )
    key = selection_key(
        analysis.snapshot_key, analysis.filters, mode, color_mode, focus
    )
    with st.container(
        key=f"{key_prefix}-viewport",
        height=height or (500 if interactive else 375),
        border=False,
    ):
        state = st.pydeck_chart(
            deck,
            key=f"{key_prefix}-{key}",
            height="stretch",
            on_select="rerun" if mode == "points" else "ignore",
            alt="Distribuição mundial dos registros sísmicos no recorte selecionado.",
        )
    _legend(legend)
    st.caption(
        f"{format_number(summary.records)} registros no recorte · {format_number(summary.mappable)} localizados no mapa"
    )
    st.caption(coverage)
    if mode == "density":
        st.caption(
            "A concentração de registros descreve os catálogos. Intensidade do tremor, previsão e risco exigem outras medidas."
        )
    st.caption("Cartografia: Natural Earth, escala 1:110 milhões.")
    if mode == "points":
        selected = state.selection.objects.get("seismic-epicenters", [])
        if selected:
            render_event_detail(analysis, selected[0]["fonte"], selected[0]["id"])
