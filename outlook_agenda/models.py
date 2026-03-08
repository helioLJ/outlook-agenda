"""Typed data models for the Outlook Agenda CLI."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, TypeAlias

Language: TypeAlias = Literal["en", "pt-BR"]


@dataclass(frozen=True, slots=True)
class CalendarInfo:
    """Metadata for a calendar returned by Microsoft Graph."""

    id: str
    name: str
    owner: str = ""

    @property
    def label(self) -> str:
        """Return a human-friendly label for the calendar."""
        if self.owner and self.name and self.owner != self.name:
            return f"{self.owner} • {self.name}"
        return self.owner or self.name


@dataclass(frozen=True, slots=True)
class Event:
    """Normalized event data used by renderers and exporters."""

    subject: str
    start: datetime
    end: datetime
    location: str = ""
    organizer: str = ""
    calendar_name: str = ""
    calendar_owner: str = ""

    @property
    def source_label(self) -> str:
        """Return the best label available for the event source calendar."""
        if self.calendar_owner and self.calendar_name and self.calendar_owner != self.calendar_name:
            return f"{self.calendar_owner} • {self.calendar_name}"
        return self.calendar_owner or self.calendar_name
