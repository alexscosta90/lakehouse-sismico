"""Estados de carregamento e de qualidade da visão geral."""

from typing import Literal

import streamlit as st


def render_status(
    kind: Literal["success", "attention", "error"], title: str, detail: str
) -> None:
    alerts = {
        "success": (st.success, "check_circle"),
        "attention": (st.warning, "info"),
        "error": (st.error, "error"),
    }
    alert, icon = alerts[kind]
    with st.container(key=f"seismic-status-{kind}"):
        alert(detail, title=title, icon=f":material/{icon}:")
