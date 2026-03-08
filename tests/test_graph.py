"""Tests for Graph payload normalization and aggregation."""

from __future__ import annotations

import unittest
from datetime import datetime

from outlook_agenda.graph import GraphClient


class _ResponseStub:
    """Minimal response stub for requests.Session.get."""

    def __init__(self, payload: dict[str, object]) -> None:
        self._payload = payload

    def raise_for_status(self) -> None:
        """Simulate a successful HTTP response."""

    def json(self) -> dict[str, object]:
        """Return the configured JSON payload."""
        return self._payload


class _SessionStub:
    """Minimal session stub that serves a fixed sequence of responses."""

    def __init__(self, payloads: list[dict[str, object]]) -> None:
        self._payloads = payloads
        self.calls: list[tuple[str, dict[str, object] | None]] = []

    def get(
        self,
        url: str,
        headers: dict[str, str] | None = None,
        params: dict[str, object] | None = None,
        timeout: float | None = None,
    ) -> _ResponseStub:
        """Return the next response payload in sequence."""
        del headers, timeout
        self.calls.append((url, params))
        return _ResponseStub(self._payloads.pop(0))


class GraphClientTests(unittest.TestCase):
    """Verify Graph payload parsing with a fake session."""

    def test_fetch_events_aggregates_calendars(self) -> None:
        session = _SessionStub(
            [
                {
                    "value": [
                        {"id": "calendar-1", "name": "Primary", "owner": {"name": "Helio"}},
                        {"id": "calendar-2", "name": "Shared", "owner": {"name": "Team"}},
                    ]
                },
                {
                    "value": [
                        {
                            "subject": "Standup",
                            "start": {"dateTime": "2026-03-10T09:00:00-03:00"},
                            "end": {"dateTime": "2026-03-10T09:30:00-03:00"},
                            "location": {"displayName": "Meet"},
                            "organizer": {"emailAddress": {"address": "helio@example.com"}},
                        }
                    ]
                },
                {
                    "value": [
                        {
                            "subject": "Review",
                            "start": {"dateTime": "2026-03-10T10:00:00-03:00"},
                            "end": {"dateTime": "2026-03-10T11:00:00-03:00"},
                            "location": {"displayName": "Zoom"},
                            "organizer": {"emailAddress": {"address": "team@example.com"}},
                        }
                    ]
                },
            ]
        )
        client = GraphClient("token", session=session)

        events = client.fetch_events(
            start=datetime.fromisoformat("2026-03-10T00:00:00-03:00"),
            end=datetime.fromisoformat("2026-03-11T00:00:00-03:00"),
        )

        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].source_label, "Helio • Primary")
        self.assertEqual(events[1].source_label, "Team • Shared")
        self.assertEqual(session.calls[0][0], "https://graph.microsoft.com/v1.0/me/calendars")
