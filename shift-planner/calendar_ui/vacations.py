from datetime import date, timedelta

import streamlit as st

from .data import shifts


def render_vacations_section():
    st.header("🏖️ Urlaub & Ausfälle")
    st.subheader("Freie Tage eintragen")

    date_mode = st.radio(
        "Modus",
        ["Einzelner Tag", "Zeitraum"],
        horizontal=True,
        key="vacation_mode",
    )

    urlaub_index = list(shifts.keys()).index("Urlaub") if "Urlaub" in shifts else 0
    vacation_shift = st.selectbox(
        "Grund",
        list(shifts.keys()),
        index=urlaub_index,
        format_func=lambda key: (
            f"{key} ({shifts[key]['start']}-{shifts[key]['stop']})"
            if shifts[key]
            else key
        ),
        key="vacation_shift_select",
    )

    if date_mode == "Einzelner Tag":
        vacation_date = st.date_input(
            "Datum", value=date.today(), key="vacation_date_input"
        )
        if st.button("➕ Hinzufügen", use_container_width=True):
            st.session_state.vacations[vacation_date] = vacation_shift
            st.rerun()
    else:
        vac_cols = st.columns(2)
        with vac_cols[0]:
            vac_start = st.date_input(
                "Von", value=date.today(), key="vacation_start_input"
            )
        with vac_cols[1]:
            vac_end = st.date_input(
                "Bis", value=date.today() + timedelta(days=13), key="vacation_end_input"
            )

        if st.button("➕ Hinzufügen", use_container_width=True):
            current_vac_date = vac_start
            while current_vac_date <= vac_end:
                st.session_state.vacations[current_vac_date] = vacation_shift
                current_vac_date += timedelta(days=1)
            st.rerun()

    st.divider()
    st.subheader("Eingetragene Tage")
    if st.session_state.vacations:
        for vac_date in sorted(st.session_state.vacations.keys()):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(
                    f"**{vac_date.strftime('%d.%m.%Y')}** → "
                    f"{st.session_state.vacations[vac_date]}"
                )
            with col2:
                if st.button("❌", key=f"delete_vac_{vac_date}"):
                    del st.session_state.vacations[vac_date]
                    st.rerun()
    else:
        st.info("Noch keine freien Tage eingetragen.")
