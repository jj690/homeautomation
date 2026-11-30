from datetime import date, timedelta

import streamlit as st

from .data import presets, shifts


def render_rules_section():
    st.header("📅 Schicht-Regeln")

    st.subheader("Gesamtzeitraum")
    date_cols = st.columns(2)
    with date_cols[0]:
        overall_start = st.date_input("Startdatum", value=date.today())
    with date_cols[1]:
        overall_end = st.date_input("Enddatum", value=date.today() + timedelta(days=90))

    st.divider()
    st.subheader("Schicht-Muster nach Zeitraum")

    for idx, rule in enumerate(st.session_state.rules):
        with st.expander(
            f"Regel {idx + 1}: {rule['start_date']} bis {rule['end_date']}",
            expanded=True,
        ):
            col1, col2, col3 = st.columns([2, 2, 1])

            with col1:
                rule["start_date"] = st.date_input(
                    f"Von (Regel {idx})",
                    value=rule["start_date"],
                    key=f"rule_start_{idx}",
                )
            with col2:
                rule["end_date"] = st.date_input(
                    f"Bis (Regel {idx})",
                    value=rule["end_date"],
                    key=f"rule_end_{idx}",
                )
            with col3:
                if st.button("❌ Löschen", key=f"delete_rule_{idx}"):
                    st.session_state.rules.pop(idx)
                    st.rerun()

            preset_choice = st.radio(
                "Muster wählen",
                ["Vordefiniert", "Manuell"],
                key=f"preset_choice_{idx}",
                horizontal=True,
            )
            if preset_choice == "Vordefiniert":
                selected_preset = st.selectbox(
                    "Vordefiniertes Muster",
                    list(presets.keys()),
                    format_func=lambda key: presets[key]["name"],
                    key=f"preset_{idx}",
                )
                if presets[selected_preset]:
                    st.info(f"📋 {presets[selected_preset]['description']}")
                    rule["pattern"] = presets[selected_preset]["pattern"]
                    rule["period"] = presets[selected_preset]["period"]
                    rule["alignment"] = presets[selected_preset].get(
                        "alignment", "start_date"
                    )
            else:
                rule["alignment"] = "start_date"
                period = st.number_input(
                    "Zyklus-Länge (Tage)",
                    min_value=1,
                    value=rule.get("period", 7),
                    key=f"period_{idx}",
                )
                rule["period"] = period

                pattern = []
                shift_cols = st.columns(period)
                for day in range(period):
                    with shift_cols[day]:
                        current_shift = (
                            rule["pattern"][day]
                            if day < len(rule["pattern"])
                            else "Tagschicht"
                        )
                        default_idx = (
                            list(shifts.keys()).index(current_shift)
                            if current_shift in shifts
                            else 0
                        )
                        selected = st.selectbox(
                            f"Tag {day + 1}",
                            list(shifts.keys()),
                            index=default_idx,
                            format_func=lambda key: f"{key[:3]}",
                            key=f"shift_{idx}_{day}",
                        )
                        pattern.append(selected)
                rule["pattern"] = pattern

    if st.button("➕ Neue Regel hinzufügen", use_container_width=True):
        new_rule = {
            "start_date": overall_start,
            "end_date": overall_start + timedelta(days=30),
            "pattern": presets["nur_tagschicht_werktags"]["pattern"],
            "period": presets["nur_tagschicht_werktags"]["period"],
        }
        st.session_state.rules.append(new_rule)
        st.rerun()

    return overall_start, overall_end
