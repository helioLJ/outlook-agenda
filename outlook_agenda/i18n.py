"""Minimal localization helpers for user-facing strings."""

from __future__ import annotations

from typing import Final

from .models import Language

DEFAULT_LANGUAGE: Final[Language] = "en"
SUPPORTED_LANGUAGES: Final[tuple[Language, ...]] = ("en", "pt-BR")

_LANGUAGE_ALIASES: Final[dict[str, Language]] = {
    "en": "en",
    "en-us": "en",
    "en-gb": "en",
    "pt": "pt-BR",
    "pt-br": "pt-BR",
    "pt_br": "pt-BR",
}

_WEEKDAY_LABELS: Final[dict[Language, tuple[str, ...]]] = {
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    "pt-BR": ("Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom"),
}

_MESSAGES: Final[dict[Language, dict[str, str]]] = {
    "en": {
        "agenda_title": "Agenda",
        "weekly_agenda_title": "Weekly Agenda",
        "hour_header": "Time",
        "subject_header": "Subject",
        "location_header": "Location",
        "calendar_header": "Calendar",
        "saved_client_id": "Saved client ID to {path}",
        "configure_first": "Run `agenda init CLIENT_ID` first.",
        "open_browser": "Open this URL in your browser:",
        "verification_code": "Verification code: {code}",
        "no_events": "No events found for this range.",
    },
    "pt-BR": {
        "agenda_title": "Agenda",
        "weekly_agenda_title": "Agenda Semanal",
        "hour_header": "Hora",
        "subject_header": "Título",
        "location_header": "Local",
        "calendar_header": "Calendário",
        "saved_client_id": "Client ID salvo em {path}",
        "configure_first": "Execute `agenda init CLIENT_ID` primeiro.",
        "open_browser": "Abra esta URL no navegador:",
        "verification_code": "Código de verificação: {code}",
        "no_events": "Nenhum evento encontrado para este período.",
    },
}


def normalize_language(value: str | None) -> Language:
    """Normalize raw language input to a supported language code."""
    if not value:
        return DEFAULT_LANGUAGE

    key = value.strip().lower().replace("_", "-")
    try:
        return _LANGUAGE_ALIASES[key]
    except KeyError as exc:
        supported = ", ".join(SUPPORTED_LANGUAGES)
        raise ValueError(f"Unsupported language '{value}'. Use one of: {supported}.") from exc


def message(key: str, language: Language, **kwargs: object) -> str:
    """Return a localized message template formatted with keyword arguments."""
    template = _MESSAGES[language][key]
    return template.format(**kwargs)


def weekday_label(index: int, language: Language) -> str:
    """Return a localized weekday label by zero-based weekday index."""
    return _WEEKDAY_LABELS[language][index]
