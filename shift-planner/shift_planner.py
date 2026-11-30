import json
import pandas as pd
from datetime import datetime, timedelta, timezone, date
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo
import streamlit as st
from icalendar import Calendar, Event, Alarm

with (Path(__file__).parent / "shifts.json").open(encoding="utf-8") as shifts_file:
    shifts = json.load(shifts_file)

with (Path(__file__).parent / "shift_presets.json").open(encoding="utf-8") as presets_file:
    presets_data = json.load(presets_file)
    presets = presets_data["presets"]


def get_shift_for_date(target_date, rules, vacations):
    """Get the shift for a specific date based on rules and vacation days."""
    # Check if date is in vacation
    if target_date in vacations:
        return vacations[target_date]

    # Find matching rule for this date
    for rule in rules:
        if rule["start_date"] <= target_date <= rule["end_date"]:
            pattern = rule["pattern"]
            period = rule["period"]
            alignment = rule.get("alignment", "start_date")
            if alignment == "weekday":
                if period != 7:
                    raise ValueError("Ein Wochentagsmuster muss sieben Tage umfassen.")
                shift_index = target_date.weekday()
            elif alignment == "start_date":
                shift_index = (target_date - rule["start_date"]).days % period
            else:
                raise ValueError(f"Unbekannte Musterausrichtung: {alignment}")
            return pattern[shift_index]

    return "Frei"


def generate_calendar_data(start_date, end_date, rules, vacations):
    """Generate calendar data as a list of dicts for preview."""
    cal_data = []
    current = start_date
    while current <= end_date:
        shift_name = get_shift_for_date(current, rules, vacations)
        cal_data.append(
            {
                "Datum": current,
                "Wochentag": current.strftime("%A"),
                "Schicht": shift_name,
            }
        )
        current += timedelta(days=1)
    return pd.DataFrame(cal_data)


def generate_ical(start_date, end_date, rules, vacations):
    """Generate iCal format calendar."""
    cal = Calendar()
    cal.add("prodid", "-//Schichtkalender//DE")
    cal.add("version", "2.0")

    current = start_date
    while current <= end_date:
        shift_name = get_shift_for_date(current, rules, vacations)
        shift = shifts.get(shift_name)
        # if shift is not None:
        event = Event()
        # event.add("uid", str(uuid4()))
        now = datetime.now(timezone.utc)

        event.add("uid", f"schicht-{current.isoformat()}@schichtplan")
        event.add("dtstamp", now)
        event.add("summary", shift_name)
        event.add("last-modified", now)
        event.add("sequence", int(now.timestamp()))

        if shift is None:
            event.add("dtstart", current)
            event.add("dtend", current + timedelta(days=1))
            alarm = Alarm()
            alarm.add("action", "NONE")
            alarm.add("trigger", datetime(1976, 4, 1, 0, 55, 45, tzinfo=timezone.utc), parameters={"VALUE": "DATE-TIME"})
            alarm.add("X-APPLE-DEFAULT-ALARM", "TRUE")
            event.add_component(alarm)
        else:
            tz = ZoneInfo("Europe/Berlin")

            start_time = datetime.strptime(shift["start"], "%H:%M").time()
            stop_time = datetime.strptime(shift["stop"], "%H:%M").time()

            starts_at = datetime.combine(current, start_time, tzinfo=tz)
            ends_at = datetime.combine(current, stop_time, tzinfo=tz)

            if ends_at <= starts_at:
                ends_at += timedelta(days=1)

            event.add("dtstart", starts_at.astimezone(timezone.utc))
            event.add("dtend", ends_at.astimezone(timezone.utc))

            alarm = Alarm()
            alarm.add("action", "DISPLAY")
            alarm.add("description", f"Schicht: {shift_name}")
            alarm.add("trigger", timedelta(minutes=-90))
            event.add_component(alarm)

        cal.add_component(event)
        current += timedelta(days=1)

    return cal


st.set_page_config(layout="wide")
st.title("🗓️ Schichtkalender erstellen")

# Initialize session state
if "rules" not in st.session_state:
    st.session_state.rules = []
if "vacations" not in st.session_state:
    st.session_state.vacations = {}

tabs = st.tabs(["Regeln & Urlaub", "Vorschau & Export"])

with tabs[0]:
    col1, col2 = st.columns([2, 1])

    with col1:
        st.header("📅 Schicht-Regeln")

        # Overall date range
        st.subheader("Gesamtzeitraum")
        date_cols = st.columns(2)
        with date_cols[0]:
            overall_start = st.date_input("Startdatum", value=date.today())
        with date_cols[1]:
            overall_end = st.date_input("Enddatum", value=date.today() + timedelta(days=90))

        st.divider()

        # Rules section
        st.subheader("Schicht-Muster nach Zeitraum")

        for idx, rule in enumerate(st.session_state.rules):
            with st.expander(f"Regel {idx + 1}: {rule['start_date']} bis {rule['end_date']}", expanded=True):
                col1, col2, col3 = st.columns([2, 2, 1])

                with col1:
                    rule["start_date"] = st.date_input(f"Von (Regel {idx})", value=rule["start_date"], key=f"rule_start_{idx}")
                with col2:
                    rule["end_date"] = st.date_input(f"Bis (Regel {idx})", value=rule["end_date"], key=f"rule_end_{idx}")
                with col3:
                    if st.button("❌ Löschen", key=f"delete_rule_{idx}"):
                        st.session_state.rules.pop(idx)
                        st.rerun()

                # Preset or manual
                preset_choice = st.radio("Muster wählen", ["Vordefiniert", "Manuell"], key=f"preset_choice_{idx}", horizontal=True)

                if preset_choice == "Vordefiniert":
                    selected_preset = st.selectbox("Vordefiniertes Muster", list(presets.keys()), format_func=lambda x: presets[x]["name"], key=f"preset_{idx}")
                    if presets[selected_preset]:
                        st.info(f"📋 {presets[selected_preset]['description']}")
                        rule["pattern"] = presets[selected_preset]["pattern"]
                        rule["period"] = presets[selected_preset]["period"]
                        rule["alignment"] = presets[selected_preset].get("alignment", "start_date")
                else:
                    rule["alignment"] = "start_date"
                    period = st.number_input(f"Zyklus-Länge (Tage)", min_value=1, value=rule.get("period", 7), key=f"period_{idx}")
                    rule["period"] = period

                    pattern = []
                    shift_cols = st.columns(period)
                    for day in range(period):
                        with shift_cols[day]:
                            current_shift = rule["pattern"][day] if day < len(rule["pattern"]) else "Tagschicht"
                            default_idx = list(shifts.keys()).index(current_shift) if current_shift in shifts else 0
                            selected = st.selectbox(f"Tag {day + 1}", list(shifts.keys()), index=default_idx, format_func=lambda x: f"{x[:3]}", key=f"shift_{idx}_{day}")
                            pattern.append(selected)
                    rule["pattern"] = pattern

        # Add new rule button
        if st.button("➕ Neue Regel hinzufügen", use_container_width=True):
            new_rule = {
                "start_date": overall_start,
                "end_date": overall_start + timedelta(days=30),
                "pattern": presets["nur_tagschicht_werktags"]["pattern"],
                "period": presets["nur_tagschicht_werktags"]["period"],
            }
            st.session_state.rules.append(new_rule)
            st.rerun()

    with col2:
        st.header("🏖️ Urlaub & Ausfälle")

        st.subheader("Freie Tage eintragen")

        # Choose single day or date range
        date_mode = st.radio("Modus", ["Einzelner Tag", "Zeitraum"], horizontal=True, key="vacation_mode")

        # Preselect "Urlaub" (find its index)
        urlaub_index = list(shifts.keys()).index("Urlaub") if "Urlaub" in shifts else 0
        vacation_shift = st.selectbox(
            "Grund",
            list(shifts.keys()),
            index=urlaub_index,
            format_func=lambda x: f"{x} ({shifts[x]['start']}-{shifts[x]['stop']})" if shifts[x] else x,
            key="vacation_shift_select",
        )

        if date_mode == "Einzelner Tag":
            vacation_date = st.date_input("Datum", value=date.today(), key="vacation_date_input")
            if st.button("➕ Hinzufügen", use_container_width=True):
                st.session_state.vacations[vacation_date] = vacation_shift
                st.rerun()
        else:
            vac_cols = st.columns(2)
            with vac_cols[0]:
                vac_start = st.date_input("Von", value=date.today(), key="vacation_start_input")
            with vac_cols[1]:
                vac_end = st.date_input("Bis", value=date.today() + timedelta(days=13), key="vacation_end_input")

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
                    st.write(f"**{vac_date.strftime('%d.%m.%Y')}** → {st.session_state.vacations[vac_date]}")
                with col2:
                    if st.button("❌", key=f"delete_vac_{vac_date}"):
                        del st.session_state.vacations[vac_date]
                        st.rerun()
        else:
            st.info("Noch keine freien Tage eingetragen.")

with tabs[1]:
    st.header("📊 Kalender Vorschau")

    if not st.session_state.rules:
        st.warning("⚠️ Bitte fügen Sie mindestens eine Schicht-Regel hinzu.")
    else:
        # Generate preview
        try:
            df = generate_calendar_data(overall_start, overall_end, st.session_state.rules, st.session_state.vacations)

            # Display calendar preview
            st.subheader(f"Schichten von {overall_start} bis {overall_end}")

            # Color-code the shifts
            def color_shift(val):
                colors = {
                    "Tagschicht": "background-color: #FFD700",
                    "Frühschicht": "background-color: #87CEEB",
                    "Spätschicht": "background-color: #FFA500",
                    "Nachtschicht": "background-color: #4B0082",
                    "Frei": "background-color: #90EE90",
                    "Urlaub": "background-color: #FF6347",
                    "Springer": "background-color: #D3D3D3",
                }
                return colors.get(val, "")

            styled_df = df.style.map(lambda val: color_shift(val), subset=["Schicht"])
            st.dataframe(styled_df, use_container_width=True, height=600)

            # Statistics
            st.subheader("📈 Statistik")
            stat_cols = st.columns(len(shifts))
            for idx, shift_name in enumerate(shifts.keys()):
                count = (df["Schicht"] == shift_name).sum()
                stat_cols[idx].metric(shift_name, int(count))

            st.divider()

            # Download button
            if st.button("📥 Kalender herunterladen", use_container_width=True, type="primary"):
                cal = generate_ical(overall_start, overall_end, st.session_state.rules, st.session_state.vacations)
                st.download_button(label="⬇️ Kalender als .ics Datei", data=cal.to_ical(), file_name="schichtkalender.ics", mime="text/calendar", use_container_width=True)
        except Exception as e:
            st.error(f"Fehler beim Generieren der Vorschau: {e}")
