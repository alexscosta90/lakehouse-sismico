"""Central de filtros globais e resumo do recorte efetivo."""

from datetime import timedelta
from html import escape

import streamlit as st

from seismic_dashboard.components.analysis_context import Profile
from seismic_dashboard.components.identity import CATALOGS, format_number
from seismic_dashboard.data.manifest import SnapshotManifest
from seismic_dashboard.domain.filters import MONTHS, Filters, Period, month_periods

PREFIX = "seismic-filter-"
MAG_PRESET = f"{PREFIX}magnitude-preset"
MAG_RANGE = f"{PREFIX}magnitude-range"
DEPTHS = {
    "all": "Todas",
    "shallow": "Até 70 km",
    "middle": "Mais de 70 até 300 km",
    "deep": "Acima de 300 km",
    "custom": "Intervalo personalizado",
}
EVENTS = {
    "earthquake": "Terremotos",
    "all": "Todos os eventos",
    "other": "Outros eventos",
    "custom": "Tipos específicos",
}
PERIODS = {
    "year": "Ano completo",
    "months": "Meses",
    "quarter": "Trimestre",
    "custom": "Datas personalizadas",
}
PRESETS = {
    "all": "Todas",
    "4": "≥ 4",
    "5": "≥ 5",
    "6": "≥ 6",
    "7": "≥ 7",
    "custom": "Personalizado",
}


def clear_filters() -> None:
    for key in tuple(st.session_state):
        if key.startswith(PREFIX):
            del st.session_state[key]


def _periods(manifest: SnapshotManifest, mode: str) -> tuple[Period, ...]:
    first, last = manifest.period_start, manifest.period_end
    if mode == "months":
        months = st.multiselect(
            "Meses de 2025",
            range(first.month, last.month + 1),
            default=[first.month],
            format_func=lambda m: MONTHS[m - 1].capitalize(),
            placeholder="Selecione os meses",
            key=f"{PREFIX}months",
        )
        return month_periods(tuple(months), first, last)
    if mode == "quarter":
        quarter = st.selectbox(
            "Trimestre",
            (1, 2, 3, 4),
            format_func=lambda q: f"{q}º trimestre",
            key=f"{PREFIX}quarter",
        )
        start = (quarter - 1) * 3 + 1
        return month_periods(tuple(range(start, start + 3)), first, last)
    if mode == "custom":
        dates = st.date_input(
            "Intervalo em UTC",
            (first, last),
            min_value=first,
            max_value=last,
            format="DD/MM/YYYY",
            key=f"{PREFIX}dates",
        )
        if len(dates) != 2:
            st.caption("Escolha as duas datas do intervalo.")
            return ()
        return (Period.inclusive(*dates),)
    return (Period.inclusive(first, last),)


def _magnitude(profile: Profile, preset: str) -> tuple[float, float] | None:
    lower, upper = profile.magnitude_min, profile.magnitude_max
    if lower is None or upper is None or lower == upper or preset == "all":
        return None
    if preset != "custom":
        return max(lower, float(preset)), upper
    return st.slider(
        "Intervalo de magnitude",
        min_value=lower,
        max_value=upper,
        value=(lower, upper),
        step=0.1,
        key=MAG_RANGE,
    )


def render_filters(manifest: SnapshotManifest, profile: Profile) -> Filters:
    with st.container(key="seismic-filter-panel", gap="xsmall"):
        controls = st.grid(5, min_column_width=130, gap=10, vertical_alignment="bottom")
        with controls.cell():
            mode = st.selectbox(
                "Período",
                list(PERIODS),
                format_func=PERIODS.__getitem__,
                key=f"{PREFIX}period",
            )
        with controls.cell():
            sources = st.pills(
                "Catálogos",
                sorted(manifest.sources),
                default=sorted(manifest.sources),
                selection_mode="multi",
                format_func=lambda code: CATALOGS[code].acronym,
                help=" · ".join(
                    f"{catalog.acronym} — {catalog.name}"
                    for catalog in CATALOGS.values()
                ),
                key=f"{PREFIX}catalogs",
                wrap=True,
            )
        with controls.cell():
            preset = st.selectbox(
                "Magnitude",
                list(PRESETS),
                format_func=PRESETS.__getitem__,
                key=MAG_PRESET,
            )
        with controls.cell():
            st.button("Limpar filtros", on_click=clear_filters, width="stretch")
        with controls.cell():
            advanced = st.popover("Filtros avançados", width="stretch", wrap=True)

        periods = _periods(manifest, mode)
        magnitude = _magnitude(profile, preset)
        with advanced:
            left, right = st.columns(2)
            with left:
                mag_types = st.multiselect(
                    "Escalas de magnitude",
                    profile.magnitude_types or (),
                    placeholder="Todas as escalas",
                    key=f"{PREFIX}scales",
                    help="Os catálogos podem medir a magnitude em escalas diferentes.",
                )
                event_mode = st.selectbox(
                    "Tipo de evento",
                    list(EVENTS),
                    format_func=EVENTS.__getitem__,
                    key=f"{PREFIX}event-mode",
                )
                event_types = ()
                if event_mode == "custom":

                    def event_label(event: str) -> str:
                        return "Terremoto" if event == "earthquake" else event

                    event_types = tuple(
                        sorted(
                            st.multiselect(
                                "Tipos publicados pelos catálogos",
                                profile.types or (),
                                format_func=event_label,
                                placeholder="Selecione os tipos",
                                key=f"{PREFIX}types",
                            )
                        )
                    )
            with right:
                depth_mode = st.selectbox(
                    "Faixa de profundidade",
                    list(DEPTHS),
                    format_func=DEPTHS.__getitem__,
                    key=f"{PREFIX}depth-mode",
                )
                depth = None
                if depth_mode == "custom":
                    if (
                        profile.depth_min is not None
                        and profile.depth_max is not None
                        and profile.depth_min < profile.depth_max
                    ):
                        depth = st.slider(
                            "Intervalo de profundidade (km)",
                            min_value=profile.depth_min,
                            max_value=profile.depth_max,
                            value=(profile.depth_min, profile.depth_max),
                            step=0.1,
                            key=f"{PREFIX}depth-range",
                        )
                    else:
                        depth_mode = "all"
                missing = st.checkbox(
                    "Incluir registros sem profundidade disponível",
                    value=True,
                    key=f"{PREFIX}missing-depth",
                )
                place = st.text_input(
                    "Buscar localização",
                    placeholder="Ex.: Alaska",
                    key=f"{PREFIX}place",
                )

    return Filters(
        periods,
        tuple(sorted(sources)),
        magnitude,
        depth_mode,
        depth,
        missing,
        event_mode,
        event_types,
        tuple(sorted(mag_types)),
        place.strip(),
    )


def render_filter_summary(filters: Filters) -> None:
    spans = [
        f"{period.start:%d/%m}–{period.end_exclusive - timedelta(days=1):%d/%m/%Y}"
        for period in filters.periods
    ]
    catalogs = (
        " + ".join(CATALOGS[code].acronym for code in filters.catalogs)
        or "Nenhum catálogo"
    )
    badges = [catalogs, EVENTS[filters.event_mode]]
    if filters.event_types:
        badges.append(
            ", ".join(
                "Terremoto" if event == "earthquake" else event
                for event in filters.event_types
            )
        )
    if filters.magnitude:
        low, high = (format_number(bound, 1) for bound in filters.magnitude)
        badges.append(f"Magnitude {low} a {high}")
    if filters.depth_mode != "all":
        if filters.depth is not None:
            low, high = (format_number(bound, 1) for bound in filters.depth)
            badges.append(f"{low} a {high} km")
        else:
            badges.append(DEPTHS[filters.depth_mode])
    if not filters.include_missing_depth:
        badges.append("Profundidade informada")
    if filters.magnitude_types:
        badges.append("Escalas " + ", ".join(filters.magnitude_types))
    if filters.place:
        badges.append(f"Local contém ‘{filters.place}’")
    period = (", ".join(spans) + " UTC") if spans else "Nenhum período selecionado"
    st.html(
        f'<p class="seismic-active-filters"><strong>Recorte</strong> '
        f"{escape(period)} · {escape(' · '.join(badges))}</p>"
    )
