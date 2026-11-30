import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from icalendar import Alarm, Calendar, Event


APP_ROOT = Path(__file__).resolve().parent.parent

with (APP_ROOT / "shifts.json").open(encoding="utf-8") as shifts_file:
    shifts = json.load(shifts_file)

with (APP_ROOT / "shift_presets.json").open(encoding="utf-8") as presets_file:
    presets_data = json.load(presets_file)
    presets = presets_data["presets"]


def get_shift_for_date(target_date, rules, vacations):
    """Get the shift for a specific date based on rules and vacation days."""
    if target_date in vacations:
        return vacations[target_date]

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
        event = Event()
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
            alarm.add(
                "trigger",
                datetime(1976, 4, 1, 0, 55, 45, tzinfo=timezone.utc),
                parameters={"VALUE": "DATE-TIME"},
            )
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
