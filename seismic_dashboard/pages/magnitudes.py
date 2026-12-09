"""Perfil visual dos registros e conceitos de sismologia."""

import streamlit as st

from seismic_dashboard.components.analysis_charts import (
    render_depth,
    render_magnitude,
    render_magnitude_depth,
)
from seismic_dashboard.components.analysis_context import ACTIVE_ANALYSIS
from seismic_dashboard.components.identity import ASSETS
from seismic_dashboard.components.profile_education import render_seismogram

analysis = st.session_state[ACTIVE_ANALYSIS]
st.html(ASSETS / "profile.css")
st.header("Perfil dos terremotos", anchor=False)
st.caption("Explore o tamanho dos eventos registrados e a profundidade de seus focos.")

with st.container(key="seismic-profile-pair"):
    with st.container(key="seismic-profile-histogram", border=True):
        st.subheader("Distribuição das magnitudes", anchor=False)
        render_magnitude(analysis, "profile-magnitude")
    with st.container(key="seismic-profile-education", border=True):
        st.subheader("Como muda a magnitude?", anchor=False)
        render_seismogram()

with st.container(key="seismic-profile-depth", border=True):
    st.subheader("A que profundidades ocorrem?", anchor=False)
    render_depth(analysis)

with st.container(key="seismic-profile-relationship", border=True):
    st.subheader("Magnitude e profundidade juntas", anchor=False)
    render_magnitude_depth(analysis)
