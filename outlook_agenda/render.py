"""Rendering helpers for rich tables and CSV output."""

from __future__ import annotations

import csv
from datetime import date, datetime, time, timedelta
from io import StringIO
from typing import TextIO

from rich.console import Console
from rich.table import Table

from .i18n import message, weekday_label
from .models import Event, Language


def render_events(
    console: Console,
    events: list[Event],
    start: datetime,
    end: datetime,
    language: Language,
) -> None:
    """Render events to the terminal in list or calendar format."""
    if not events:
        console.print(message("no_events", language))
        return

    if (end - start) <= timedelta(days=1):
        console.print(build_list_table(events, language))
        return

    console.print(build_calendar_table(events, start, end, language))


def build_list_table(events: list[Event], language: Language) -> Table:
    """Build the single-day list view table."""
    table = Table(title=message("agenda_title", language))
    table.add_column(message("hour_header", language))
    table.add_column(message("subject_header", language))
    table.add_column(message("location_header", language))
    table.add_column(message("calendar_header", language))

    for event in sorted(events, key=lambda item: item.start):
        table.add_row(
            event.start.strftime("%H:%M"),
            event.subject,
            event.location,
            event.source_label,
        )
    return table


def build_calendar_table(
    events: list[Event],
    start: datetime,
    end: datetime,
    language: Language,
) -> Table:
    """Build the multi-day calendar grid view."""
    days = list(iter_days(start.date(), end.date()))
    slots = build_time_slots(events)
    grouped: dict[tuple[date, time], list[str]] = {(day, slot): [] for day in days for slot in slots}

    for event in sorted(events, key=lambda item: item.start):
        grouped.setdefault((event.start.date(), round_to_slot(event.start.time())), []).append(
            format_event_card(event)
        )

    table = Table(title=message("weekly_agenda_title", language))
    table.add_column(message("hour_header", language), style="cyan", no_wrap=True)

    for day in days:
        table.add_column(f"{weekday_label(day.weekday(), language)}\n{day:%d/%m}", vertical="top", min_width=18)

    for slot in slots:
        row = [slot.strftime("%H:%M")]
        for day in days:
            row.append("\n\n".join(grouped.get((day, slot), [])))
        table.add_row(*row)

    return table


def build_time_slots(events: list[Event]) -> list[time]:
    """Build hour slots from the earliest start to the latest end."""
    if not events:
        return []

    # Favor 30-minute slots when events are not aligned to the hour.
    slot_minutes = 30 if any(point.minute % 60 for event in events for point in (event.start, event.end)) else 60
    earliest_minutes = min(event.start.hour * 60 + event.start.minute for event in events)
    latest_minutes = max(event.end.hour * 60 + event.end.minute for event in events)

    earliest_minutes = (earliest_minutes // slot_minutes) * slot_minutes
    latest_minutes = ((latest_minutes + slot_minutes - 1) // slot_minutes) * slot_minutes

    slots: list[time] = []
    current_minutes = earliest_minutes
    while current_minutes <= latest_minutes:
        hour, minute = divmod(current_minutes, 60)
        slots.append(time(hour % 24, minute))
        current_minutes += slot_minutes
    return slots


def round_to_slot(value: time) -> time:
    """Round arbitrary minutes to the nearest supported display slot."""
    minute = 30 if value.minute >= 30 else 0
    return time(value.hour, minute)


def iter_days(start: date, end: date) -> list[date]:
    """Return every date from `start` up to but excluding `end`."""
    days: list[date] = []
    current = start
    while current < end:
        days.append(current)
        current += timedelta(days=1)
    return days


def format_event_card(event: Event) -> str:
    """Format one event cell for the weekly calendar view."""
    lines = [f"[bold]{event.start:%H:%M}-{event.end:%H:%M}[/bold] {event.subject}"]
    if event.location:
        lines.append(f"[dim]{event.location}[/dim]")
    if event.source_label:
        lines.append(f"[dim]{event.source_label}[/dim]")
    return "\n".join(lines)


def write_csv(events: list[Event], stream: TextIO) -> None:
    """Write events as CSV to the provided text stream."""
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["start", "end", "time", "subject", "location", "calendar", "organizer"])
    for event in sorted(events, key=lambda item: item.start):
        writer.writerow(
            [
                event.start.isoformat(),
                event.end.isoformat(),
                event.start.strftime("%H:%M"),
                event.subject,
                event.location,
                event.source_label,
                event.organizer,
            ]
        )


def events_to_csv(events: list[Event]) -> str:
    """Serialize events to a CSV string."""
    buffer = StringIO()
    write_csv(events, buffer)
    return buffer.getvalue()
