"""Command-line interface entry point for Outlook Agenda."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence
from datetime import datetime, timedelta

from rich.console import Console

from .auth import AuthError, get_token
from .config import ConfigError, load_client_id, save_client_id
from .graph import GraphClient, GraphError
from .i18n import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES, message, normalize_language
from .models import Language
from .render import render_events, write_csv


def build_parser(default_language: str) -> argparse.ArgumentParser:
    """Create the CLI parser."""
    parser = argparse.ArgumentParser(description="Read Outlook calendar events from Microsoft Graph.")
    parser.add_argument(
        "--csv",
        action="store_true",
        help="Print events as CSV instead of a Rich table.",
    )
    parser.add_argument(
        "--lang",
        default=default_language,
        metavar="LANG",
        help=f"UI language. Supported values: {', '.join(SUPPORTED_LANGUAGES)}.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Save the Microsoft Entra application client ID.")
    init_parser.add_argument("client_id", help="Public client application ID.")

    subparsers.add_parser("today", help="Show today's events.")

    day_parser = subparsers.add_parser("day", help="Show events for one day.")
    day_parser.add_argument("value", help="Date or datetime in ISO format.")

    week_parser = subparsers.add_parser("week", help="Show events for the current week.")
    week_parser.add_argument("value", nargs="?", help="Optional base date in ISO format.")

    range_parser = subparsers.add_parser("range", help="Show events for an arbitrary date range.")
    range_parser.add_argument("start", help="Inclusive start in ISO date or datetime format.")
    range_parser.add_argument("end", help="Inclusive end date or exclusive end datetime in ISO format.")

    return parser


def parse_cli_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse raw CLI arguments."""
    default_language = os.getenv("AGENDA_LANG", DEFAULT_LANGUAGE)
    parser = build_parser(default_language)
    args = parser.parse_args(argv)
    args.lang = normalize_language(args.lang)
    return args


def parse_iso_datetime(value: str, inclusive_end: bool = False) -> datetime:
    """Parse CLI input as an ISO date or datetime."""
    parsed = datetime.fromisoformat(value)
    if inclusive_end and "T" not in value and len(value) == 10:
        parsed = parsed + timedelta(days=1)
    return ensure_timezone(parsed)


def ensure_timezone(value: datetime) -> datetime:
    """Attach the local timezone to naive datetimes."""
    if value.tzinfo is not None:
        return value
    local_timezone = datetime.now().astimezone().tzinfo
    if local_timezone is None:
        raise ValueError("Unable to determine the local timezone.")
    return value.replace(tzinfo=local_timezone)


def start_of_day(value: datetime) -> datetime:
    """Normalize a datetime to midnight."""
    return value.replace(hour=0, minute=0, second=0, microsecond=0)


def get_range(args: argparse.Namespace, now: datetime | None = None) -> tuple[datetime, datetime]:
    """Resolve the effective date range for the selected subcommand."""
    current_time = ensure_timezone(now or datetime.now().astimezone())

    if args.command == "today":
        start = start_of_day(current_time)
        return start, start + timedelta(days=1)

    if args.command == "day":
        start = start_of_day(parse_iso_datetime(args.value))
        return start, start + timedelta(days=1)

    if args.command == "week":
        base = start_of_day(parse_iso_datetime(args.value)) if args.value else start_of_day(current_time)
        start = base - timedelta(days=base.weekday())
        return start, start + timedelta(days=7)

    if args.command == "range":
        start = parse_iso_datetime(args.start)
        end = parse_iso_datetime(args.end, inclusive_end=True)
        return start, end

    raise ValueError(f"Unsupported command: {args.command}")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the Outlook Agenda CLI."""
    console = Console()
    language: Language = DEFAULT_LANGUAGE

    try:
        args = parse_cli_args(argv)
        language = args.lang

        if args.command == "init":
            config_file = save_client_id(args.client_id)
            console.print(message("saved_client_id", language, path=config_file))
            return 0

        client_id = load_client_id()
        token = get_token(client_id, console, language)
        start, end = get_range(args)
        events = GraphClient(token).fetch_events(start, end)

        if args.csv:
            write_csv(events, sys.stdout)
            return 0

        render_events(console, events, start, end, language)
        return 0
    except ConfigError as exc:
        if str(exc) == "missing_client_id":
            console.print(f"[red]{message('configure_first', language)}[/red]")
        else:
            console.print(f"[red]{exc}[/red]")
        return 1
    except (AuthError, GraphError, ValueError) as exc:
        console.print(f"[red]{exc}[/red]")
        return 1
