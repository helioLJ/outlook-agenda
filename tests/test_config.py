"""Tests for local configuration helpers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from outlook_agenda.config import ConfigError, get_app_paths, load_client_id, save_client_id


class ConfigTests(unittest.TestCase):
    """Verify config persistence without touching the real home directory."""

    def test_save_and_load_client_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            paths = get_app_paths(Path(tmp_dir))

            saved_path = save_client_id("client-123", paths)
            loaded_client_id = load_client_id(paths)

            self.assertEqual(saved_path, paths.config_file)
            self.assertEqual(loaded_client_id, "client-123")

    def test_load_client_id_raises_when_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            paths = get_app_paths(Path(tmp_dir))

            with self.assertRaises(ConfigError):
                load_client_id(paths)
