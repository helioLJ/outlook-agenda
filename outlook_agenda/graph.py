"""Microsoft Graph API client helpers."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Final

import requests

from .models import CalendarInfo, Event

GRAPH_BASE_URL: Final[str] = "https://graph.microsoft.com/v1.0"
GRAPH_TIMEOUT_SECONDS: Final[float] = 30.0
TIMEZONE_PREFERENCE: Final[str] = 'outlook.timezone="E. South America Standard Time"'


class GraphError(RuntimeError):
    """Raised when a Graph request fails."""


class GraphClient:
    """Small Graph client focused on calendars and event retrieval."""

    def __init__(self, token: str, session: requests.Session | None = None) -> None:
        self._token = token
        self._session = session or requests.Session()

    def _headers(self) -> dict[str, str]:
        """Build headers for Graph requests."""
        return {
            "Authorization": f"Bearer {self._token}",
            "Prefer": TIMEZONE_PREFERENCE,
        }

    def _get_json(self, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Run a GET request against Graph and return the decoded JSON body."""
        try:
            response = self._session.get(
                url,
                headers=self._headers(),
                params=params,
                timeout=GRAPH_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise GraphError(f"Graph request failed: {exc}") from exc
        return dict(response.json())

    def _paginate_collection(self, url: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Follow `@odata.nextLink` for collection endpoints and flatten the results."""
        items: list[dict[str, Any]] = []
        next_url = url
        next_params = params

        while next_url:
            payload = self._get_json(next_url, next_params)
            items.extend(payload.get("value", []))
            next_url = str(payload.get("@odata.nextLink", ""))
            next_params = None

        return items

    def list_accessible_calendars(self) -> list[CalendarInfo]:
        """Return all calendars visible to the signed-in user."""
        payloads = self._paginate_collection(
            f"{GRAPH_BASE_URL}/me/calendars",
            params={
                "$select": "id,name,owner",
                "$top": 100,
            },
        )
        calendars: list[CalendarInfo] = []
        for item in payloads:
            calendar_id = str(item.get("id", "")).strip()
            if not calendar_id:
                continue
            owner = ((item.get("owner") or {}).get("name") or "").strip()
            name = str(item.get("name", "")).strip()
            calendars.append(CalendarInfo(id=calendar_id, name=name, owner=owner))
        return calendars

    def fetch_calendar_events(
        self,
        calendar: CalendarInfo,
        start: datetime,
        end: datetime,
    ) -> list[Event]:
        """Fetch events for a single calendar over a datetime range."""
        payloads = self._paginate_collection(
            f"{GRAPH_BASE_URL}/me/calendars/{calendar.id}/calendarView",
            params={
                "startDateTime": start.isoformat(),
                "endDateTime": end.isoformat(),
                "$select": "subject,start,end,location,organizer",
                "$top": 100,
            },
        )
        return [self._event_from_payload(item, calendar) for item in payloads]

    def fetch_events(self, start: datetime, end: datetime) -> list[Event]:
        """Fetch events across every accessible calendar."""
        events: list[Event] = []
        for calendar in self.list_accessible_calendars():
            events.extend(self.fetch_calendar_events(calendar, start, end))
        return sorted(events, key=lambda event: event.start)

    @staticmethod
    def _event_from_payload(payload: dict[str, Any], calendar: CalendarInfo) -> Event:
        """Normalize a raw Graph event payload into an internal event model."""
        organizer = ((payload.get("organizer") or {}).get("emailAddress") or {}).get("address") or ""
        location = ((payload.get("location") or {}).get("displayName") or "").strip()
        return Event(
            subject=str(payload.get("subject", "")).strip() or "(No subject)",
            start=_parse_graph_datetime(str((payload.get("start") or {}).get("dateTime", ""))),
            end=_parse_graph_datetime(str((payload.get("end") or {}).get("dateTime", ""))),
            location=location,
            organizer=str(organizer).strip(),
            calendar_name=calendar.name,
            calendar_owner=calendar.owner,
        )


def _parse_graph_datetime(value: str) -> datetime:
    """Parse Graph datetime strings, including UTC `Z` suffixes."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
