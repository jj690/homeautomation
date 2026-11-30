import streamlit as st

from .preview import render_preview_section
from .rules import render_rules_section
from .vacations import render_vacations_section


def run_app():
    st.set_page_config(layout="wide")
    st.title("🗓️ Schichtkalender erstellen")

    if "rules" not in st.session_state:
        st.session_state.rules = []
    if "vacations" not in st.session_state:
        st.session_state.vacations = {}

    tabs = st.tabs(["Regeln & Urlaub", "Vorschau & Export"])

    with tabs[0]:
        col1, col2 = st.columns([2, 1])
        with col1:
            overall_start, overall_end = render_rules_section()
        with col2:
            render_vacations_section()

    with tabs[1]:
        render_preview_section(overall_start, overall_end)
