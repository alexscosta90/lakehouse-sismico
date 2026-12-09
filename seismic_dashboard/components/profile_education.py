"""Ilustrações conceituais do perfil sísmico, independentes dos gráficos."""

from math import exp, pi, sin

import streamlit as st

from seismic_dashboard.components.identity import ASSETS, format_number
from seismic_dashboard.domain.filters import DEEP_KM, SHALLOW_KM

DEPTH_BANDS = (
    ("Rasos", f"Até {SHALLOW_KM} km", "#0284C7"),
    ("Intermediários", f"Mais de {SHALLOW_KM} até {DEEP_KM} km", "#0D9488"),
    ("Profundos", f"Mais de {DEEP_KM} km", "#C24A0D"),
    ("Sem profundidade disponível", "", "#64748B"),
)
MAGNITUDE_EXAMPLES = tuple(float(magnitude) / 2 for magnitude in range(6, 19))
USGS_MAGNITUDE_URL = "https://earthquake.usgs.gov/education/how_much_bigger.php"


def seismogram_svg(magnitude: float) -> str:
    """Desenha uma onda esquemática com variação de amplitude visível."""
    minimum, maximum = MAGNITUDE_EXAMPLES[0], MAGNITUDE_EXAMPLES[-1]
    proportion = min(1.0, max(0.0, (magnitude - minimum) / (maximum - minimum)))
    amplitude = 16 + 89 * proportion**1.2
    points = []
    for sample in range(241):
        t = sample / 240
        envelope = (
            0.14 * exp(-(((t - 0.24) / 0.05) ** 2))
            + exp(-(((t - 0.51) / 0.11) ** 2))
            + 0.31 * exp(-(((t - 0.67) / 0.14) ** 2))
        )
        displacement = (
            amplitude * envelope * (0.7 * sin(47 * pi * t) + 0.3 * sin(81 * pi * t))
        )
        points.append(f"{28 + t * 744:.1f},{120 - displacement:.1f}")
    line = " ".join(points)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 240">
      <defs>
        <pattern id="seismic-grid" width="28" height="24" patternUnits="userSpaceOnUse">
          <path d="M28 0H0v24" fill="none" stroke="#CBDDEB" stroke-opacity=".67"/>
        </pattern>
        <linearGradient id="seismic-trace" x2="1" y2="0">
          <stop stop-color="#0369A1"/><stop offset="1" stop-color="#0891B2"/>
        </linearGradient>
      </defs>
      <rect width="800" height="240" rx="23" fill="#F1F8FD"/>
      <rect x="14" y="14" width="772" height="212" rx="15" fill="url(#seismic-grid)"/>
      <path d="M28 120h744" fill="none" stroke="#9BB6CC" stroke-dasharray="4 8"/>
      <polyline points="{line}" fill="none" stroke="url(#seismic-trace)"
                stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>'''


@st.fragment
def render_seismogram() -> None:
    magnitude = st.select_slider(
        "Magnitude ilustrada",
        options=MAGNITUDE_EXAMPLES,
        value=5.0,
        format_func=lambda value: format_number(value, 1),
        key="profile-wave-magnitude",
    )
    st.image(
        seismogram_svg(magnitude),
        alt=f"Onda conceitual para magnitude {format_number(magnitude, 1)}. O traço fica mais alto conforme o valor escolhido aumenta.",
        width="stretch",
    )
    st.caption(
        "Ilustração educativa · traço conceitual, sem escala de tempo ou amplitude."
    )
    st.markdown(
        "A magnitude é **logarítmica**. Pela relação empírica usual, uma unidade a mais "
        "corresponde a cerca de **32 vezes mais energia liberada**. A magnitude descreve "
        "o tamanho do evento. O tremor sentido varia de lugar para lugar. "
        f"[Entenda a relação entre magnitude e energia no USGS]({USGS_MAGNITUDE_URL})."
    )


def render_depth_legend(counts: tuple[int, int, int, int]) -> None:
    total = sum(counts)
    illustration, legend = st.columns([1.2, 1.0], vertical_alignment="center")
    with illustration:
        st.image(
            ASSETS / "seismic_depth.svg",
            alt="Três faixas conceituais sob uma superfície de referência. Os registros rasos estão na faixa superior, seguidos dos intermediários e profundos.",
            width="stretch",
        )
        st.caption(
            "Ilustração conceitual · faixas de profundidade sem escala vertical."
        )

    with legend:
        entries = []
        for count, (label, detail, color) in zip(counts, DEPTH_BANDS, strict=True):
            if label == DEPTH_BANDS[-1][0] and count == 0:
                continue
            percentage = count * 100 / total
            entries.append(f"""<div class="profile-depth-row" style="--profile-band:{color}">
              <dt><strong>{label}</strong>{f"<small>{detail}</small>" if detail else ""}</dt>
              <dd><strong>{format_number(percentage, 1)}%</strong><small>{format_number(count)} registros</small></dd>
              <span class="profile-depth-track" aria-hidden="true"><i style="width:{percentage:.4f}%"></i></span>
            </div>""")
        st.html(f'<dl class="profile-depth-legend">{"".join(entries)}</dl>')
        st.caption(f"Percentuais sobre os {format_number(total)} registros do recorte.")
