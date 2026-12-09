"""Exploração geográfica do acervo histórico."""

import streamlit as st

from seismic_dashboard.components.analysis_context import ACTIVE_ANALYSIS
from seismic_dashboard.components.radar import render_radar

render_radar(st.session_state[ACTIVE_ANALYSIS])
