"""Tests for render helpers and CSV output."""

from __future__ import annotations

import unittest
from datetime import datetime

from outlook_agenda.models import Event
from outlook_agenda.render import build_calendar_table, build_time_slots, events_to_csv


class RenderTests(unittest.TestCase):
    """Verify deterministic render helpers."""

    def test_events_to_csv_writes_header_and_rows(self) -> None:
        events = [
            Event(
                subject="Review",
                start=datetime.fromisoformat("2026-03-09T10:00:00-03:00"),
                end=datetime.fromisoformat("2026-03-09T11:00:00-03:00"),
                location="Zoom",
                organizer="team@example.com",
                calendar_name="Shared",
                calendar_owner="Team",
            )
        ]

        csv_output = events_to_csv(events)

        self.assertIn("start,end,time,subject,location,calendar,organizer", csv_output)
        self.assertIn("Team • Shared", csv_output)

    def test_build_time_slots_uses_half_hours_when_needed(self) -> None:
        events = [
            Event(
                subject="Maintenance",
                start=datetime.fromisoformat("2026-03-09T09:30:00-03:00"),
                end=datetime.fromisoformat("2026-03-09T10:00:00-03:00"),
            )
        ]

        slots = build_time_slots(events)

        self.assertEqual(slots[0].strftime("%H:%M"), "09:30")
        self.assertEqual(slots[-1].strftime("%H:%M"), "10:00")

    def test_calendar_headers_follow_selected_language(self) -> None:
        events = [
            Event(
                subject="Maintenance",
                start=datetime.fromisoformat("2026-03-09T09:30:00-03:00"),
                end=datetime.fromisoformat("2026-03-09T10:00:00-03:00"),
            )
        ]

        table = build_calendar_table(
            events,
            start=datetime.fromisoformat("2026-03-09T00:00:00"),
            end=datetime.fromisoformat("2026-03-11T00:00:00"),
            language="pt-BR",
        )

        self.assertEqual(table.columns[0].header, "Hora")
        self.assertEqual(table.columns[1].header, "Seg\n09/03")
