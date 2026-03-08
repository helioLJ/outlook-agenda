"""Tests for CLI parsing and range resolution."""

from __future__ import annotations

import unittest
from datetime import datetime

from outlook_agenda.cli import get_range, parse_cli_args, parse_iso_datetime


class ParseCliArgsTests(unittest.TestCase):
    """Verify top-level flag parsing."""

    def test_parses_csv_and_language(self) -> None:
        args = parse_cli_args(["--csv", "--lang", "pt-br", "range", "2026-03-09", "2026-03-13"])

        self.assertTrue(args.csv)
        self.assertEqual(args.lang, "pt-BR")
        self.assertEqual(args.command, "range")


class GetRangeTests(unittest.TestCase):
    """Verify date range calculation rules."""

    def test_range_includes_end_date_for_date_inputs(self) -> None:
        args = parse_cli_args(["range", "2026-03-09", "2026-03-13"])

        start, end = get_range(args)

        self.assertEqual(start, parse_iso_datetime("2026-03-09"))
        self.assertEqual(end, parse_iso_datetime("2026-03-14"))

    def test_week_starts_on_monday(self) -> None:
        args = parse_cli_args(["week", "2026-03-11"])

        start, end = get_range(args)

        self.assertEqual(start, parse_iso_datetime("2026-03-09"))
        self.assertEqual(end, parse_iso_datetime("2026-03-16"))

    def test_parsed_dates_are_timezone_aware(self) -> None:
        parsed = parse_iso_datetime("2026-03-09")

        self.assertIsNotNone(parsed.tzinfo)
