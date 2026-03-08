"""Tests for localization helpers."""

from __future__ import annotations

import unittest

from outlook_agenda.i18n import message, normalize_language, weekday_label


class I18nTests(unittest.TestCase):
    """Verify language normalization and translated labels."""

    def test_normalize_language_defaults_to_english(self) -> None:
        self.assertEqual(normalize_language(None), "en")

    def test_normalize_language_accepts_portuguese_aliases(self) -> None:
        self.assertEqual(normalize_language("pt_br"), "pt-BR")

    def test_weekday_label_is_localized(self) -> None:
        self.assertEqual(weekday_label(0, "en"), "Mon")
        self.assertEqual(weekday_label(0, "pt-BR"), "Seg")

    def test_message_is_localized(self) -> None:
        self.assertEqual(message("no_events", "en"), "No events found for this range.")
        self.assertEqual(message("no_events", "pt-BR"), "Nenhum evento encontrado para este período.")
