import streamlit as st

from .data import generate_calendar_data, generate_ical, shifts


SHIFT_COLORS = {
    "Tagschicht": "background-color: #FFD700",
    "Frühschicht": "background-color: #87CEEB",
    "Spätschicht": "background-color: #FFA500",
    "Nachtschicht": "background-color: #4B0082",
    "Frei": "background-color: #90EE90",
    "Urlaub": "background-color: #FF6347",
    "Springer": "background-color: #D3D3D3",
}


def render_preview_section(overall_start, overall_end):
    st.header("📊 Kalender Vorschau")

    if not st.session_state.rules:
        st.warning("⚠️ Bitte fügen Sie mindestens eine Schicht-Regel hinzu.")
        return

    try:
        df = generate_calendar_data(
            overall_start,
            overall_end,
            st.session_state.rules,
            st.session_state.vacations,
        )
        st.subheader(f"Schichten von {overall_start} bis {overall_end}")
        styled_df = df.style.map(
            lambda value: SHIFT_COLORS.get(value, ""),
            subset=["Schicht"],
        )
        st.dataframe(styled_df, use_container_width=True, height=600)

        st.subheader("📈 Statistik")
        stat_cols = st.columns(len(shifts))
        for idx, shift_name in enumerate(shifts.keys()):
            count = (df["Schicht"] == shift_name).sum()
            stat_cols[idx].metric(shift_name, int(count))

        st.divider()
        # if st.button(
        #     "📥 Kalender herunterladen",
        #     use_container_width=True,
        #     type="primary",
        # ):
        cal = generate_ical(
            overall_start,
            overall_end,
            st.session_state.rules,
            st.session_state.vacations,
        )
        st.download_button(
            label="⬇️ Kalender als .ics Datei",
            data=cal.to_ical(),
            file_name="schichtkalender.ics",
            mime="text/calendar",
            use_container_width=True,
        )
    except Exception as error:
        st.error(f"Fehler beim Generieren der Vorschau: {error}")
